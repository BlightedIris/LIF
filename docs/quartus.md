# Getting onto the board

Target: **Cyclone V SX SoC, 5CSXFC6D6F31C8** (engineering sample, so the part
may show up as `...C8ES`). The only thing plugged into it is the USB-Blaster,
so that is how everything travels: the bitstream goes down it, and so does
every image.

Nothing in this document has been run here - there is no Quartus and no board
on the machine that generated this design - so treat it as a checklist to work
through rather than a transcript. The parts that *are* tested are called out
as they come up.

---

## 1. Install Quartus

Quartus Prime is a big, awkward download and Intel moves the links around, so
the steps matter more than any URL.

1. Go to Intel's **FPGA Software Download Center** and pick **Quartus Prime
   Lite** (free, no licence) for Linux.
2. Check Cyclone V is in the device list before downloading. Lite covers
   Cyclone V, but the device *support files* are a separate download from the
   installer itself - grab the **Cyclone V device support** package at the same
   time or the installer will finish and leave you unable to pick your part.
   - If Lite turns out not to offer `5CSXFC6D6F31C8`, you need **Quartus Prime
     Standard**, which does, and which needs a free licence tied to your NIC's
     MAC address. Check this first; it is the single most likely thing to
     block you.
3. You want the "Individual Files" tab, not the giant combined installer:
   - `QuartusLiteSetup-<version>-linux.run`
   - `cyclonev-<version>.qdz` (put it in the same directory)

Then:

```bash
chmod +x QuartusLiteSetup-*-linux.run
./QuartusLiteSetup-*-linux.run
```

Install somewhere you own, e.g. `~/intelFPGA_lite/23.1`, to avoid needing root.

### Arch specifics

Quartus is built against old glibc-era assumptions and ships 32-bit binaries
for some tools. You will likely need:

```bash
sudo pacman -S --needed lib32-glibc lib32-gcc-libs lib32-zlib lib32-ncurses \
                        lib32-libxml2 libpng12 ncurses5-compat-libs
```

`ncurses5-compat-libs` and `libpng12` are AUR packages. If the installer or
`quartus_pgm` dies with a missing `libpng12.so.0` or `libncurses.so.5`, that is
what it wants.

There is also `quartus-free` in the AUR, which automates all of the above. It
is the easier route if you are willing to wait for it to build.

### Put the tools on PATH

```bash
# ~/.bashrc
export QUARTUS_ROOTDIR=~/intelFPGA_lite/23.1/quartus
export PATH="$QUARTUS_ROOTDIR/bin:$QUARTUS_ROOTDIR/sopc_builder/bin:$PATH"
```

Check:

```bash
quartus_sh --version
quartus_stp --version     # the host program needs this one
```

`quartus_stp` is what `host/transport.py` drives. If it is missing you have a
Quartus install without the "programmer and tools" component.

### Let your user talk to the USB-Blaster

Out of the box the cable is root-only, which shows up as "no hardware found".

```bash
sudo tee /etc/udev/rules.d/51-usbblaster.rules > /dev/null <<'EOF'
# Altera USB-Blaster
SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", ATTR{idProduct}=="6001", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", ATTR{idProduct}=="6002", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", ATTR{idProduct}=="6003", MODE="0666"
# USB-Blaster II
SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", ATTR{idProduct}=="6010", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", ATTR{idProduct}=="6810", MODE="0666"
EOF

sudo udevadm control --reload-rules && sudo udevadm trigger
```

Unplug and replug the board, then:

```bash
jtagconfig
```

You should see your cable and a device on the chain. If `jtagconfig` hangs,
`killall jtagd` and try again - the daemon caches a stale chain.

---

## 2. Generate the project

```bash
uv run python - <<'PY'
from pathlib import Path
from designs.networks.network import Network
from designs.networks.quartus import generate_project

network = Network(core_counts=[2, 2, 2, 2])
generated = network.generate_network(Path("build/rtl"), "network")
project = generate_project(generated, Path("build/quartus"))
print(project.settings_file)
PY
```

That writes `build/quartus/` containing `lif.qpf`, `lif.qsf`, `lif.sdc` and
`fpga_top.sv`, with every source the design needs listed explicitly. The
generator is tested (`designs/networks/test/quartus/tb.py`): the file list,
the widths in the top level, and the constraints are all checked.

With trained weights instead:

```bash
uv run python training/training_loop.py --epochs 1 --cores 2 --save model.pth
uv run python training/training_loop.py --load model.pth --cores 2 --export-dir build/rtl
```

### Fill in the two pins

This is the one thing the generator will not do for you, because two boards
with the same chip put the clock on different balls and a guessed pin number
builds cleanly and then does nothing.

Open `build/quartus/lif.qsf` and find:

```tcl
# 50 MHz board clock
# set_location_assignment PIN_??  -to clk
# set_instance_assignment -name IO_STANDARD "3.3-V LVTTL" -to clk
```

Get the real pins from your board's documentation - Terasic and Arrow both ship
a reference `.qsf` in their system CD / board files, and the clock and one push
button are all you need out of it. Uncomment and fill in both lines for `clk`
and `rst_n`.

Alternatively, set them once in python and never edit the file again:

```python
from designs.networks.quartus import Board, CYCLONE_V_SX, generate_project

board = Board(
    name="my board",
    device=CYCLONE_V_SX.device,
    clock_pin="PIN_...",
    reset_pin="PIN_...",
    clock_mhz=50.0,
)
generate_project(generated, Path("build/quartus"), board)
```

---

## 3. Build it

```bash
cd build/quartus
quartus_sh --flow compile lif
```

The first compile of a 784-neuron network will not be quick. Things to expect:

- **`sld_virtual_jtag` not found.** It is a Quartus primitive, so this means
  the device support files did not install. It is also the one instantiation
  in the design that has never been compiled here, so if the port list has
  drifted in your Quartus version, open the IP Catalog, find "Virtual JTAG",
  and compare. Only `tck`, `tdi`, `tdo`, `ir_in` and the three
  `virtual_state_*` signals are used; the rest can stay unconnected.
- **Timing not met at 50 MHz.** Entirely possible - nothing here has been
  through static timing analysis. The fix is a PLL to divide the clock down;
  the design has no throughput requirement, so a slower clock costs nothing but
  latency.
- **Out of memory blocks.** Each hidden layer core holds its own weight memory.
  Fewer, larger cores use fewer blocks; that is what `--cores 1` is for.

Then program it (this is volatile - it is gone when the board is power-cycled):

```bash
quartus_pgm -m jtag -o "p;output_files/lif.sof"
```

---

## 4. Send it an image

```bash
uv run python -m host --mnist 0 1 2 3 --cores 2 --show
```

`--cores` has to match what the bitstream was generated with: it decides how
the image is interleaved across the cores before it is sent. Get it wrong and
the board sees a scrambled picture rather than an error.

To cycle images continuously:

```bash
uv run python -m host --mnist 0 1 2 3 --cores 2 --loop --interval 2
```

To check the packing and the reference answer without a board attached:

```bash
uv run python -m host --mnist 0 --cores 2 --dry-run --show
```

`--dry-run` is tested; the cable path is not, for lack of a cable.

### How it actually gets there

`host/transport.py` drives `quartus_stp`, which is Quartus' own TCL shell with
the JTAG chain exposed to it. That means no extra drivers and nothing on the
board but the design.

The register map is in `designs/io/jtag_image_source.sv`:

| IR | register | direction | meaning |
| --- | --- | --- | --- |
| 1 | data | write | one packed image word per update-DR |
| 2 | control | write | bit 0 pulses `load_start`, bit 1 runs a timestep |
| 3 | status | read | `{spikes, done, image_valid}` |

Every register is shifted at the full data width so a value always lands in the
low bits. Both ends of this are tested - `designs/io/test/jtag_image_source/`
for the FPGA side, `host/test/network/` for the host side - so if the map moves,
one of the two benches will fail.

---

## When it does not work

**`jtagconfig` finds nothing.** udev rule, or the board is not powered, or
`jtagd` is stale (`killall jtagd`).

**The host says "No JTAG cable found".** Same causes. `jtagconfig` first; if
that works and the host does not, `quartus_stp` is not the one on PATH.

**The host says the image did not take.** `image_valid` stayed low after all
the words were sent, which means the loader is still waiting - so fewer words
arrived than it expects. Almost always `--cores` disagreeing with the
bitstream.

**The board answers, but always with the same digit.** Check the design is
being clocked at all: if `clk` is unassigned or on the wrong pin, the JTAG side
still works - it runs on `tck` - and the network never advances. `done` will be
stuck low, and the host will time out waiting for idle.

**The answers are wrong but plausible.** That is the model, not the hardware.
`designs/networks/test/network/tb.py` holds the RTL to the reference model
exactly; if that passes, the board is computing what the software says it
should. See the accuracy note in `docs/network.md`.
