# What was built, and where everything lives

A record of the work done on `design` between `d27a1d9` and `daf2b92`, written
so you can pick any file up and know what it is for, what changed, and why.

The short version: the network now generates itself from PyTorch into
synthesisable SystemVerilog, the software and the hardware compute the same
thing and are tested against each other, and there is a single pipeline that
goes from source to a bitstream on the board.

---

## Contents

- [Run it](#run-it)
- [How the pieces fit](#how-the-pieces-fit)
- [Four rules the design follows](#four-rules-the-design-follows)
- [File by file](#file-by-file)
- [Bugs found and fixed](#bugs-found-and-fixed)
- [Verified vs unverified](#verified-vs-unverified)
- [Outstanding](#outstanding)

---

## Run it

```bash
# every test bench: 176 python tests + 10 verilator benches
uv run python -m CI -t test

# train, quantise, export the RTL
uv run python training/training_loop.py --epochs 3 --cores 2 --save model.pth

# re-export an already trained model at a different core count
uv run python training/training_loop.py --load model.pth --cores 5 --export-dir build/rtl

# source to board: lint, test, train, check the trained network, synthesise, flash
uv run python -m CI -w deploy

# send images to a flashed board (or --dry-run without one)
uv run python -m host --mnist 0 1 2 --cores 2 --show
```

`python -m CI` exits non-zero when anything fails, so it can gate a commit.
`-f` defaults to `designs host training`.

---

## How the pieces fit

```
  training/training_loop.py      trains a torch model on MNIST
            |
            v  quantise() rounds floats into the hardware's integer fields
  designs/networks/network.py    asks each layer to describe and write itself
            |
            +--> layers/input_layer.py   -> input_layer.sv   (accumulator cores)
            +--> layers/hidden_layer.py  -> layer_N.sv       (neuron_calc cores)
            |                             + weights/layer_N/core_C.hex
            v
  network.sv    sequencer: one `start` = one timestep through every layer
            |
            v
  designs/networks/quartus.py    .qpf / .qsf / .sdc / fpga_top.sv
            |
            v
  fpga_top.sv   sld_virtual_jtag -> jtag_image_source -> network
            |
            v  USB-Blaster
  host/         packs an image, shifts it down the cable, reads spikes back
```

The thing that holds it together is the **integer reference model**. Every
layer has a `reference_step` that mirrors its RTL arithmetic exactly, and
`Network.reference_run` chains them the way `network.sv` chains the layers. The
test bench simulates the generated design and requires it to equal that
reference *exactly*, at several core counts, on a real MNIST digit. Nothing is
synthesised that has not passed it.

---

## Four rules the design follows

These are the constraints everything else is shaped by. Breaking one of them
tends to fail quietly rather than loudly.

**1. The training side is the source of truth.** The hardware is a model of
what the software does. When they disagreed about the neuron's reset rule, the
fix went into `neuron.py`, not the RTL.

**2. No `generate` / `genvar` anywhere.** Quartus will not elaborate it, so
anything repeated per core is unrolled by the Python generator. This is why
there is no hand-written `input_layer.sv` any more — the module has a variable
number of instances in it, so the whole thing is emitted from Python. A test
asserts the word appears in neither the generated files nor the hand-written
RTL.

**3. Layers describe how they are instantiated.** `instantiate_layer()` returns
a `LayerHookup` carrying the declarations, the instantiation and any ports that
need bringing out to the top. The network only decides the order layers run in
and the connection to the outside world. Adding a layer type means teaching it
to describe itself, not teaching the network about it.

**4. Core count is a packaging decision only.** Splitting a layer over more
cores must not change what the network computes. The tests build the same
network at 1, 2, 5 and an uneven split and require identical spikes.

---

## File by file

Provenance note: commit `4cae199` is a snapshot of *your* uncommitted work
carried over so the rest had something to build on — nothing in it was written
in this work. `f2404d5` and `daf2b92` are yours too. Everything below is the
rest.

### The generator

| File | | What it is |
| --- | --- | --- |
| `designs/networks/network.py` | changed | Writes the whole design. `generate_network()` emits `network.sv`, one module per layer and the weight memories they read, and returns a `GeneratedNetwork` telling a host what it needs (image word count and width, output neurons, source files). Also holds `reference_run` (the golden model), `classify` (the readout rule), and `set_core_counts`. The top level it emits is a small sequencer: one `start` pulse runs one timestep through every layer, `done` rises with the answer. |
| `designs/layers/hidden_layer.py` | changed | One `neuron_calc` per core, neurons shared out as evenly as they go (10 over 3 is 4/3/3). `split_weights` cuts the weight file so each core's memory holds only its own neurons; `core_address_counts` gives each core's `ADDR_COUNT`. `_records()` is the single source of truth behind the whole-layer file, the per-core files and the reference model. `reference_step` is the integer twin of `decay_calc.sv`. |
| `designs/layers/input_layer.py` | changed | Emits the entire `input_layer` module, cores unrolled. Its cores share one pixel buffer so they must divide evenly; rather than refusing an awkward count it pads up — 784 pixels over 5 cores becomes 785 neurons of 157 — and the network slices the padding back off. Widens the memory word when 36 bits cannot hold one pixel per core. Also does the host-side packing (`encode_image`). |
| `designs/layers/input_layer.sv` | **removed** | Replaced by the generator above. It used a `genvar` loop, which Quartus will not take. |
| `ptsv/classes/primitives/layer.py` | changed | Adds `LayerHookup`, the record a layer hands back to say how it should be wired in. |

### Synthesis and the board

| File | | What it is |
| --- | --- | --- |
| `designs/networks/quartus.py` | **new** | Turns a generated network into a Quartus project: `.qpf`, `.qsf` (device, explicit source list), `.sdc` (clock, and JTAG declared asynchronous), and `fpga_top.sv`. The design has exactly two pins — a clock and a reset — because everything else rides the USB-Blaster. Pin numbers are deliberately *not* invented: an unknown pin is written as a commented placeholder. |
| `designs/io/jtag_image_source.sv` | **new** | Turns Altera's Virtual JTAG instrument into the plain valid/ready word stream `image_loader` expects. Three registers (data, control, status) and a toggle handshake across the tck→clk domain crossing. The vendor primitive is instantiated in the generated top level, not here, so this module stays ordinary RTL a simulator can elaborate. |
| `CI/tasks/synthesize.py` | changed | Writes the Quartus project and runs `quartus_sh --flow compile`. Stops with an explanation if Quartus is missing or the pins are still placeholders. `project-only: True` writes the project without compiling. |
| `CI/tasks/flash.py` | **new** | Programs the board with `quartus_pgm` over the USB-Blaster, after checking `jtagconfig` can see a cable. |

### The host program

| File | | What it is |
| --- | --- | --- |
| `host/transport.py` | **new** | The one thing a transport must do: shift a value into a named virtual JTAG register and give back what shifted out. `VirtualJtagTransport` drives `quartus_stp` over the cable; `LoopbackTransport` is an in-memory stand-in so the protocol can be tested without a board. Swapping to a UART or the HPS bridge later means writing one class. |
| `host/network.py` | **new** | Load an image, run timesteps, read spikes back, pick a winner — by the same rule `Network.classify` uses, so the board and the reference cannot disagree over the tie-break alone. |
| `host/__main__.py` | **new** | `python -m host`: cycles MNIST digits or image files through the board, with `--show` to draw what was sent and `--dry-run` to check the packing without hardware. |

### Training

| File | | What it is |
| --- | --- | --- |
| `training/training_loop.py` | rewritten | Three losses (`rate` — cross entropy over spike counts, the default and the one that matches the readout; `ce-rate`; a corrected `first-spike` for latency experiments). `encode()` runs the input layer itself rather than reimplementing it. `predict()` matches `Network.classify`. `quantise()` rounds each field the way the hardware reads it — and does *not* scale `decay`/`refractory_power`, because those are shift amounts. Plus a shared `evaluate()`, per-batch reset of the recurrent state, and `--seed` / `--max-batches` / `--save` / `--load`. |
| `designs/neurons/neuron/neuron.py` | changed | `forward` now implements the LIF the RTL builds: leak towards the gate, integrate, floor at rest, reset by subtraction one step later. `decay`/`refractory_power` are rounded through a straight-through estimator so training sees the integer shift the export will use. |
| `ptsv/classes/primitives/masked_linear.py` | changed | No longer forces its parameters onto cuda while its mask buffer stays on the CPU. A fresh model is on one device and `.to(...)` is the single place that choice is made. |
| `CI/tasks/train.py` | **new** | The CI face of the training loop, so the pipeline and a person at a terminal run the same code. |
| `CI/tasks/test_trained.py` | **new** | Simulates the *exported* design against the reference model (hard failure — a mismatch means the export is wrong), then measures accuracy with a floor that catches training collapse rather than grading it. |

### The pipeline

| File | | What it is |
| --- | --- | --- |
| `CI/__main__.py` | changed | Adds task **scopes**. A task runs once per module by default; one that acts on the whole design sets `SCOPE = "project"` and runs once, after every per-module step passed, stopping at the first failure. `main()` now returns an exit code. |
| `CI/pipelines/deploy.yaml` | **new** | lint/format → test → train → test_trained → synthesize → flash. The ordering is the point: nothing is synthesised that failed its tests, nothing is flashed that was not built. |
| `CI/tasks/test.py` | changed | Python benches can now ask for a longer `timeout` in their `tb.yaml`, which the network bench needs because it builds the design it generates. |
| `ptsv/classes/utils/interface.py` | changed | The Python↔SV interface cross-check ignores whitespace. The lint step reformats the RTL, and comparing raw strings meant the very next step could not construct a `Neuron` against it. |

### RTL that changed behaviour

| File | | What changed |
| --- | --- | --- |
| `designs/neurons/neuron/decay_calc.sv` | changed | Reads the weight sum and bias as signed, floors the membrane at rest, and casts `gate`/`threshold` to signed once at the top — see the bias bug below. |
| `designs/neurons/neuron/decay_proto.sv` | changed | Sign-extends the weight field before accumulating, so a stored `0xFF` means −1 rather than +255. The packing is unchanged. |
| `designs/neurons/neuron/neuron_calc.sv` | changed | Record arrays resized to `2**WRITE_FIFO_DEPTH`, matching what `fifo_ptr` actually holds. Its `TODO` header is left alone, deliberately. |

`bram.sv`, `fifo_ptr.sv`, `i_decay_proto.sv`, `input_neuron_calc.sv`,
`pixel_accumulator.sv` and `image_loader.sv` also show as changed, but that is
the pipeline's formatter restyling `end else` — no logic was touched.

### Tests

| File | | Covers |
| --- | --- | --- |
| `designs/networks/test/network/tb.py` | **new** (32) | Generation, core counts, the no-genvar rule, signed weights and biases, MNIST packing, and — the important half — builds the generated design with verilator and requires it to equal the reference model exactly at 1, 2, 5 and uneven core counts. |
| `designs/networks/test/network/simulate.py` | **new** | Build/run helper for the above. |
| `designs/networks/test/network/harness.cpp` | **new** | Drives a generated network the way a host would. Prints spikes as arbitrary-width hex so a hidden layer can be simulated too, not just a 10-neuron output layer. |
| `designs/networks/test/network/mnist.py` | **new** | Loads a real MNIST digit, skipping cleanly if the dataset is absent and cannot be fetched. |
| `designs/networks/test/quartus/tb.py` | **new** (17) | The project generator: every source listed, nothing listed twice, widths in the top level, constraints, and that unknown pins stay placeholders. |
| `designs/io/test/jtag_image_source/` | **new** | Drives the tck side the way the vendor primitive would; checks a word arrives exactly once, control bits are one-shots, and status reads back. |
| `host/test/network/tb.py` | **new** (17) | The host protocol against a loopback: what is shifted, in what order, into which register. |
| `training/test/training_loop/tb.py` | **new** (22) | That the readout agrees with `Network.classify` over 200 random trials, that every loss carries a gradient and prefers the right answer, that the encoder is the input layer itself, and that quantisation rounds each field correctly. |
| `designs/layers/test/hidden_layer/tb.py` | changed (40) | Core splitting, weight splitting, the signed fields, and `reference_step` pinned against the same record `neuron_calc/tb.cpp` checks the RTL with. |
| `designs/layers/test/input_layer/tb.py` | changed (34) | Padding, address widening, and a test that generates the module and runs the existing `tb.cpp` against it — the RTL bench lost its `.sv`, so it is driven from here now. |

### Docs

`docs/network.md` — how generation works, the layer↔network contract, core
counts, weight splitting, the image refresh path, the reference model, and the
known limits. `docs/quartus.md` — installing the toolchain on Arch, the udev
rule, filling in the two pins, building, flashing, and sending images, with the
unverified steps called out. `docs/ci.md` — pipelines, task scopes and deploy.

---

## Bugs found and fixed

Each of these was silent — the design ran and produced plausible numbers.

**`neuron_calc` indexed off the end of its own arrays.** `fifo_ptr` counts in
`DEPTH`-bit pointers, so it holds `2**DEPTH` records, but `neuron_calc` sized
its record arrays to `DEPTH` entries. Any core with more than 4 neurons
corrupted the fifth onward and then deadlocked the next timestep.

**The weight files ignored the connection mask.** `forward()` applies
`MaskedLinear.mask` every call; the export used the raw weights. The generated
hardware was fully connected while the software model was sparse.

**A trained bias of −5 was read as +4091.** In SystemVerilog a single unsigned
operand makes the *whole* expression unsigned, and every other operand is then
zero-extended rather than sign-extended. `gate` and `threshold` arrive
unsigned, so mixing them in directly destroyed the sign of the bias and the
hardware fired far more than it should. Found by the deploy pipeline on its
first real run with trained weights, then isolated by bisecting layer by layer
and sweeping one parameter at a time. **If you edit `decay_calc.sv`, keep new
arithmetic on the signed side of the casts at the top of the module.**

**The software and hardware were different neurons.** `Neuron.forward` ended
every timestep with `v_integrated * (1 - threshold)` — a multiplicative decay
applied whether or not the neuron fired. The RTL carries the value forward and
subtracts the threshold only after it was crossed. Training optimised one
system and synthesis built the other; it cost about 30 points of accuracy.

**`Neuron.forward` divided by a learnable `decay`** initialised uniform on
`[0, 1)`, so it could reach zero and take the whole model to NaN.

**`DecayProto` set `THRESHOLD_DEPTH` to 28** where the packing gives it 18, so
a generated core would have read ten bits of gate as part of its threshold.

**A phantom word after reset.** `jtag_image_source`'s clk-domain synchronisers
cleared to zero while the tck-side toggles kept their values, so the first edge
out of any reset was an event that never happened.

---

## Verified vs unverified

**Verified here.** 176 python tests and 10 verilator benches, zero failures.
The generated design simulated against the reference model on a real MNIST
digit at four core configurations, with trained weights as well as seeded ones.
Both ends of the JTAG protocol tested against each other. The deploy pipeline
run end to end, reaching `synthesize` and stopping cleanly on the unfilled
pins.

**Not verified — no Quartus and no board on this machine.** Nothing in the
synthesis or cable path has been compiled or run. Specifically: the
`sld_virtual_jtag` instantiation against your Quartus version's port list;
timing closure at 50 MHz (never analysed — a PLL divide is the fallback);
whether the design fits, since each hidden-layer core carries its own weight
memory; and the USB-Blaster path end to end.

---

## Outstanding

0. **`CI/styles/encephelopod.py` is missing and the formatter needs it.**
   `daf2b92` deleted it, but `CI/tasks/lint.py:108` still does
   `from CI.styles import encephelopod` whenever `format: True`. That is every
   pipeline except `test` — `verify`, `main`, `verify_compile` and `deploy` all
   die on the first file with `ModuleNotFoundError: No module named
   'CI.styles'`. `-t lint` on its own is fine, because it defaults `format` to
   False. Either restore the file (`git show f2404d5:CI/styles/encephelopod.py`)
   or point `lint.py` at wherever the formatter now lives.

1. **Quartus**: install it, add the udev rule, and fill in the two pin numbers
   (`clk`, `rst_n`) from your board's pin-out. `synthesize` stops with exactly
   that message until you do. `docs/quartus.md` walks it.
2. **Training is unstable.** Post-quantisation accuracy came out 33.4% for a
   3-epoch checkpoint and 50.6% for an earlier 2-epoch one — more epochs did
   not monotonically help. The export gap is closed, so this is a training
   problem: likely the surrogate's `alpha`, the learning rate, or the fact that
   thresholds and gates are learnable and drift. This is the highest-value
   thing left.
3. **Four modules have no bench**: `input_neuron` and `neuron` (thin Python
   wrappers), `host/transport` (covered indirectly), `training/plot`.
4. **10-bit synapse indices** cap a layer at 1024 sources including its own
   recurrent inhibition. Fine at 784 today; it will bite the moment you put
   inhibition on a wide layer. It raises `TooManySources` rather than
   corrupting silently.
5. `hidden_layer.py` still carries a `# TODO typecheck` on its kwargs.

The `TODO` at the top of `neuron_calc.sv` is deliberate and is not on this
list.
