# LIF

A spiking neural network that runs on an FPGA. The network is trained in
PyTorch, exported to SystemVerilog by the same Python objects that trained it,
synthesised for a Cyclone V, and fed images from the host over the board's own
USB-Blaster.

The neurons are leaky integrate-and-fire, in integer arithmetic throughout —
there is no floating point anywhere in the hardware, and the software model is
written to match it exactly rather than the other way round.

## Status

Working end to end on an **Arrow SoCKit** (Cyclone V SX, `5CSXFC6D6F31C8ES`).
The most recent build:

| | |
| --- | --- |
| Compile | 0 errors, ~2 minutes |
| Logic | 10,892 / 41,910 ALMs (26%) |
| Memory | 119 / 553 M10K blocks (22%) |
| Fmax | 59.74 MHz against a 50 MHz constraint — no PLL needed |

The board reproduces the integer reference model **exactly**, spike for spike,
on the first image after a load.

Accuracy is a separate matter and is limited by training rather than by the
export — see [docs/network.md](docs/network.md). The `deploy` pipeline's
defaults train for 3 epochs, which proves the flow rather than the model.

## Quick start

Requires [uv](https://docs.astral.sh/uv/), Verilator, and — for anything that
touches hardware — Quartus Prime Lite. Python 3.12.

```bash
uv sync
uv run python -m CI -t test          # every test bench
```

To go all the way to a programmed board:

```bash
uv run python -m CI -w deploy        # lint → test → train → verify → synthesise → flash
```

Then send it something to classify:

```bash
uv run python -m host --mnist 0 1 2 3 --cores 2 --checkpoint build/model.pth --show
```

```
mnist:0: board says 7, label 7  spikes [1, 0, 1, 2, 2, 3, 0, 8, 1, 1]
```

`--mnist 0` is an *index* into the MNIST test set, not a digit. `label` is the
ground truth; `board says` is the prediction; `spikes` is how often each output
neuron fired over the run.

Two flags worth knowing:

- **`--cores` must match the bitstream.** It decides how the image is
  interleaved across cores before it is sent. Get it wrong and the board sees a
  scrambled picture rather than an error.
- **`--checkpoint` defaults to nothing**, which builds a *randomly initialised*
  network. Pass `build/model.pth` or the reference answers are noise.

No board to hand? `--dry-run` packs the image and runs the reference model
without touching the cable.

## How it fits together

```
training/          PyTorch training loop, quantisation, MNIST
    ↓  the trained model IS the generator
designs/           layers that emit their own SystemVerilog
    ↓  generate_network()
build/rtl/         network.sv, one module per layer, weight memories
    ↓  generate_project()
build/quartus/     Quartus project → lif.sof
    ↓  quartus_pgm
board              image arrives over Virtual JTAG, spikes come back
    ↑
host/              packs images, drives quartus_stp, reads the result
```

Four rules hold this together, and breaking any of them fails quietly:

- **The software is the source of truth.** Hardware models what the software
  does, so a change to neuron behaviour goes into the Python first and the RTL
  follows.
- **No `generate`/`genvar`.** Quartus will not elaborate it, so anything
  repeated per core is unrolled by the Python generator.
- **Layers describe how they are instantiated.** A layer hands back its own
  declarations and instantiation; the network only decides the order layers run
  in and the connection to the outside world.
- **The integer reference model is the gate.** Every layer has a
  `reference_step`, and the generated RTL is simulated and required to equal it
  exactly. Nothing is synthesised that has not passed that.

## Layout

| | |
| --- | --- |
| `designs/` | the hardware: neurons, layers, networks, and the IO that feeds them |
| `training/` | training loop, losses, encodings, quantisation |
| `host/` | the program that sends images to a live board |
| `ptsv/` | the PyTorch↔SystemVerilog primitives layers are built from |
| `CI/` | task runner and pipelines |
| `lib/` | logging and shared helpers |
| `docs/` | the longer explanations |

## CI

Every module has its own bench under `<module_dir>/test/<module>/` — `tb.cpp`
for SystemVerilog (Verilator) or `tb.py` for Python — with a `tb.yaml` giving
parameters, sources and include paths.

```bash
uv run python -m CI -t test          # one task
uv run python -m CI -w deploy        # a whole pipeline
```

Steps come in two scopes. Most run **per module**, and a module whose step
fails is dropped rather than carried forward. Steps that act on **the whole
design** — training, synthesising, flashing — run once, after every per-module
step has passed, and stop at the first failure. `python -m CI` exits non-zero
if anything failed. See [docs/ci.md](docs/ci.md).

## Getting onto hardware

[docs/quartus.md](docs/quartus.md) is the full walkthrough. The parts that
catch people out:

- **The USB-Blaster is on the board.** There is no dongle to buy — a USB cable
  into the board's blaster port is the JTAG path.
- **A udev rule is required**, or `jtagd` reports "no hardware" when the real
  problem is permissions:
  ```
  SUBSYSTEM=="usb", ATTR{idVendor}=="09fb", MODE="0666"
  ```
- **Two pins have to be filled in**, in `CI/pipelines/deploy.yaml`, because two
  boards with the same chip put the clock on different balls. On the SoCKit
  they are `clock-pin: PIN_K14` and `reset-pin: PIN_AE9`.
- **The load is volatile.** Power-cycle the board and the design is gone.

### Quartus is not Verilator

The bench suite passing says nothing about whether Quartus will accept the
design. Several constructs Verilator takes are rejected outright, and each one
only surfaces after a full compile:

- no `localparam` in an ANSI parameter port list (that is SystemVerilog-2009;
  Quartus stops at 2005) — put derived widths in the module body, or inline the
  expression where it sizes a port
- no `parameter string` — Quartus calls it an aggregate value
- the attribute is `ramstyle`, not `ram_style`; the wrong spelling is only a
  warning and the memory silently becomes registers
- RAM inference is shape-sensitive: a read nested in the `else` of a write
  under an enable, or a reset on the read-output register, each stop it
- `$readmemh` paths must be absolute, because Quartus runs from the project
  directory

## Known gaps

- **Neuron state is not cleared between images.** The board only runs its clear
  pass on reset, and `load_start` does not trigger one, while the reference
  model starts fresh every call. So only the first image after a load is
  directly comparable to the reference.
- Accuracy is held back by the training run, not the export.

## The algorithm

Decay is a shift, so it costs nothing in hardware:

$f(n) = f(n-1) - f(n-1)/2^D$

`D` is the decay time. Larger `D` gives a higher-resolution curve but takes
much longer to return to baseline. In an integer-only system the value it
stabilises to is $2^D - 1$.

The algorithm itself offers only the one parameter, so the trainable
behaviour comes from around it: propagation delays, scaling factors on `D` —
so that two neurons decaying to zero over the same period accumulate different
amounts of charge on the way — thresholds, and biases.
