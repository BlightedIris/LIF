# Learning Verilator C++ Testbenches

A hands-on path through Verilator, using this repo's own designs as the material.
Work through the sections in order — each one builds on files produced by the last.

**How `verilator` runs here:** there's no native install; `C:\Users\Ricardo\bin\verilator.cmd`
wraps the official Docker image:

```
docker run --rm -v "%CD%:/work" -w /work verilator/verilator %*
```

That means every `verilator ...` command below must be run **from the repo root**
(so the bind-mount lines up with the relative paths you pass in), and **Docker Desktop
must be running** first. Anything Verilator writes to disk (generated C++, `.vcd`
waveforms, binaries) lands back on your Windows filesystem through that mount — the
container itself is stateless.

`CI/tasks/compile.py` already drives Verilator this way for linting/`--cc` generation.
`CI/tasks/test.py` is currently an empty stub (`def entry(**kwargs): pass`) — this guide
is the manual version of what that task should eventually automate.

We'll use two existing designs as running examples, smallest first:

- `designs/neurons/neuron/fifo_ptr.sv` — a tiny read/write pointer with wraparound
  (`full`/`empty`), one parameter (`DEPTH`), no internal state worth hiding. Ideal first target.
- `designs/neurons/neuron/decay_calc.sv` — has a clocked decay curve
  (`membrane_v`) that's actually satisfying to watch in a waveform viewer, for step 4.

---

## 1. Explore the CLI

Start with the basics — confirm the wrapper works and see what Verilator can do:

```powershell
verilator --version
verilator --help
```

`--help` is long. The flags that matter for this guide, grouped by purpose:

| Purpose | Flags |
|---|---|
| Just check syntax/elaboration, no output | `--lint-only` |
| Generate C++ from the design | `--cc` |
| Where to put generated files | `--Mdir <dir>` |
| Set a `parameter` from the CLI | `-G<PARAM>=<value>` |
| Compile the generated C++ for you | `--build` |
| Attach your own `sim_main.cpp` and link an executable | `--exe <file.cpp>` |
| Expose internal (non-port) signals to C++ | `--public` |
| Enable waveform dumping support | `--trace` (VCD) or `--trace-fst` (FST) |
| Warning behavior | `-Wall`, `-Wno-fatal` (warn but don't abort) |

Try a lint pass on the simplest module. `fifo_ptr` has one parameter with no default
(`DEPTH`), so it must be supplied or elaboration fails — a good first lesson in itself:

```powershell
verilator --lint-only -Wall designs/neurons/neuron/fifo_ptr.sv
```

```
%Error: designs/neurons/neuron/fifo_ptr.sv:2:19: Parameter without default value is never given value: 'DEPTH'
%Error: Exiting due to 1 error(s)
```

Fix it with `-G`:

```powershell
verilator --lint-only -Wall -GDEPTH=4 designs/neurons/neuron/fifo_ptr.sv
```

That gets further, but now fails on a *warning* instead — `-Wall` is strict by default
and turns any warning into a fatal exit:

```
%Warning-PROCASSINIT: designs/neurons/neuron/fifo_ptr.sv:14:21: Procedural assignment
  to declaration with initial value: 'last_read'
%Error: Exiting due to 1 warning(s)
```

(This one's real, by the way: `last_read` is given an initial value in its declaration
*and* driven in the reset branch of an `always_ff` — harmless here, but worth noticing.)
Add `-Wno-fatal`, exactly as `compile.py` does, to keep the warning visible without it
aborting the run:

```powershell
verilator --lint-only -Wall -Wno-fatal -GDEPTH=4 designs/neurons/neuron/fifo_ptr.sv
```

This exits 0 and prints a normal verilation report with the warning still shown below
it. That's the pattern used for every command in the rest of this guide: `-Wall` to see
problems, `-Wno-fatal` so a style nit doesn't block you while you're learning the tool.

---

## 2. Understand the generated files

Now actually generate C++ instead of just linting. One gotcha: the container won't
create nested output directories for you — `--Mdir` must already exist, or you get
`%Error: Can't write file: ...`:

```powershell
New-Item -ItemType Directory -Force -Path modules/fifo_ptr/bin, modules/fifo_ptr/cpp
verilator --cc -Wall -Wno-fatal -GDEPTH=4 --Mdir modules/fifo_ptr/bin designs/neurons/neuron/fifo_ptr.sv
```

Look inside `modules/fifo_ptr/bin/` (already `.gitignore`d — this is scratch output,
matching the pattern `modules/*/bin/*` already in the repo's `.gitignore`):

- **`Vfifo_ptr.h` / `Vfifo_ptr.cpp`** — the class you actually instantiate from C++.
  Named `V<module>` by convention. Its public members are your module's **top-level
  ports**: `clk`, `rst`, `push`, `pop`, `write_ptr`, `read_ptr`, `full`, `empty`. You
  read/write these directly as plain fields (`top->push = 1;`).
- **`Vfifo_ptr__Syms.h`** — the symbol table wiring the top module to any submodules
  it instantiates. You won't touch this directly, but it's why deeply nested designs
  (like `neuron_calc`, which instantiates `fifo_ptr`, `ram`, `decay_proto`, and
  `decay_calc`) still produce a single flat `V<Top>` class.
- **`Vfifo_ptr___024root.h`** — the "root" class holding *every* internal signal
  (the `$` in `__024root` is an escaped `$`). Signals here that aren't top-level ports —
  like `fifo_ptr`'s internal `last_read` — are normally optimized away entirely. They
  only survive, and only become reachable (as `top->rootp->fifo_ptr__DOT__last_read`),
  if you compile with `--public` (or mark the signal `/* verilator public */` in the
  source). For most testbenches you only need the ports, not this file.
- **`Vfifo_ptr.mk`** (and friends) — a generated Makefile that knows how to build the
  model (and link it with your testbench, once you give it one) using Verilator's
  runtime sources. You normally never invoke this by hand — `--build` does it for you.

Try generating C++ for something with more going on, to see the same pattern at a
larger scale:

```powershell
New-Item -ItemType Directory -Force -Path modules/decay_calc/bin, modules/decay_calc/cpp
verilator --cc -Wall -Wno-fatal --Mdir modules/decay_calc/bin `
  -GTHRESHOLD_DEPTH=8 -GGATE_DEPTH=8 -GDECAY_DEPTH=4 -GREFRACTORY_POWER_DEPTH=4 `
  -GPOTENTIAL_DEPTH=8 -GBIAS_DEPTH=8 `
  designs/neurons/neuron/decay_calc.sv
```

Same file shapes appear (`Vdecay_calc.h`, `Vdecay_calc___024root.h`, etc.) — once you've
read one module's generated output, you can read any of them. (You'll also see several
`%Warning-WIDTHEXPAND`/`WIDTHTRUNC` warnings here — `decay_calc.sv` compares signed
`membrane_v` against unsigned `threshold`/`gate` of a narrower width. Real width
mismatches in the RTL, harmless for this exercise, and exactly the kind of thing
`-Wall` is for catching.)

---

## 3. Build a C++ testbench

A Verilator model has **no clock of its own** — nothing happens until your C++ code
toggles `clk` and calls `eval()`. That's the core mental model shift from Verilog
simulators: you are the clock generator.

Conventionally the C++ source lives at `modules/<name>/cpp/` — that path is already
anticipated in `.gitignore` (`modules/*/cpp/*`).

Create `modules/fifo_ptr/cpp/sim_main.cpp`:

```cpp
#include "Vfifo_ptr.h"
#include "verilated.h"

static vluint64_t sim_time = 0;

void tick(Vfifo_ptr* dut) {
    dut->clk = 0; dut->eval();
    sim_time++;
    dut->clk = 1; dut->eval();
    sim_time++;
}

int main(int argc, char** argv) {
    VerilatedContext context;
    context.commandArgs(argc, argv);

    Vfifo_ptr* dut = new Vfifo_ptr(&context);

    // reset
    dut->rst = 1;
    dut->push = 0;
    dut->pop = 0;
    tick(dut);

    dut->rst = 0;
    tick(dut);

    // try to push twice, then pop once
    dut->push = 1;
    tick(dut);
    tick(dut);
    dut->push = 0;

    dut->pop = 1;
    tick(dut);
    dut->pop = 0;

    printf("write_ptr=%d read_ptr=%d full=%d empty=%d\n",
           dut->write_ptr, dut->read_ptr, dut->full, dut->empty);

    dut->final();
    delete dut;
    return 0;
}
```

Now let Verilator generate, compile, *and* link in one shot with `--exe --build`:

```powershell
verilator --cc --exe --build -Wall -Wno-fatal -GDEPTH=4 `
  --Mdir modules/fifo_ptr/bin `
  designs/neurons/neuron/fifo_ptr.sv `
  modules/fifo_ptr/cpp/sim_main.cpp
```

This produces an executable — `modules/fifo_ptr/bin/Vfifo_ptr`, with no extension.
It's a **Linux ELF binary**, compiled by `g++` running inside the Docker container, so
Windows can't execute it directly (`.\modules\fifo_ptr\bin\Vfifo_ptr` will silently do
nothing). Run it the same way it was built — inside the container, with the same bind
mount, just overriding the image's default entrypoint (which is normally `verilator`
itself) to point at your binary instead:

```powershell
docker run --rm --entrypoint ./modules/fifo_ptr/bin/Vfifo_ptr -v "${PWD}:/work" -w /work verilator/verilator
```

```
write_ptr=1 read_ptr=1 full=0 empty=1
```

That result is worth pausing on: `write_ptr` is `1`, not `2`, even though the
testbench pushed twice. Look at `fifo_ptr.sv`'s `full` calculation:
`(write_ptr - 1 == read_ptr) && !last_read`. With `write_ptr=1, read_ptr=0` after the
*first* push, that's already `(1-1==0) && !0` → true — so `full` asserts after a
single entry, and the second push in this testbench is silently dropped. This isn't
a bug in your C++, it's a real property of the RTL that a waveform (step 4) makes
far more obvious than reading the assign statement does. Then popping once drains it
back to `empty=1`.

From here, a "testbench" is just this C++ file growing self-checks — replace the
final `printf` with `assert()` calls (or hand-rolled pass/fail counters) that compare
`dut->full`, `dut->empty`, etc. against what you expect at each step. That's the whole
loop: drive inputs, `tick()`, inspect outputs, assert.

---

## 4. Generate values and view them in GTKWave

Two extra pieces turn the same testbench into a waveform trace: telling Verilator to
build tracing support (`--trace`), and telling your C++ to actually dump a signal
snapshot on every clock edge.

**Note on GTKWave itself:** it wasn't found on this machine's `PATH`. Since GTKWave is a
GUI app, don't try to run it *inside* the headless Docker container — instead, have the
container just write the `.vcd` file to the mounted repo folder (it already does, via
the same bind mount used for everything else), then open GTKWave natively on Windows to
view that file. Install it once via `choco install gtkwave`, or grab a Windows build from
the GTKWave project — either way, viewing is a separate, ordinary desktop step.

Use `decay_calc` for this one — its `membrane_v` decay is visually the whole point of
the design. Create `modules/decay_calc/cpp/sim_main.cpp`:

```cpp
#include "Vdecay_calc.h"
#include "verilated.h"
#include "verilated_vcd_c.h"

static vluint64_t sim_time = 0;

void tick(Vdecay_calc* dut, VerilatedVcdC* tfp) {
    dut->clk = 0; dut->eval(); tfp->dump(sim_time++);
    dut->clk = 1; dut->eval(); tfp->dump(sim_time++);
}

int main(int argc, char** argv) {
    VerilatedContext context;
    context.commandArgs(argc, argv);
    context.traceEverOn(true);

    Vdecay_calc* dut = new Vdecay_calc(&context);

    VerilatedVcdC* tfp = new VerilatedVcdC;
    dut->trace(tfp, 99);   // 99 = trace depth into submodules
    tfp->open("modules/decay_calc/bin/waveform.vcd");

    dut->rst = 1;
    dut->en = 0;
    dut->weight_in = 0;
    dut->bias = 0;
    dut->threshold = 100;
    dut->gate = 0;
    dut->decay = 2;
    dut->refractory_power = 2;
    tick(dut, tfp);

    dut->rst = 0;
    dut->en = 1;
    dut->weight_in = 40;   // one big "spike" of input

    for (int cycle = 0; cycle < 40; cycle++) {
        if (cycle == 1) dut->weight_in = 0;  // spike only on the first active cycle
        tick(dut, tfp);
    }

    tfp->close();
    dut->final();
    delete dut;
    return 0;
}
```

Build with `--trace` added:

```powershell
verilator --cc --exe --build --trace -Wall -Wno-fatal `
  -GTHRESHOLD_DEPTH=8 -GGATE_DEPTH=8 -GDECAY_DEPTH=4 -GREFRACTORY_POWER_DEPTH=4 `
  -GPOTENTIAL_DEPTH=8 -GBIAS_DEPTH=8 `
  --Mdir modules/decay_calc/bin `
  designs/neurons/neuron/decay_calc.sv `
  modules/decay_calc/cpp/sim_main.cpp
```

Run it the same way as before — inside the container, with the entrypoint pointed at
the new binary (this is the step that actually writes the `.vcd`; `--build` only
produces the binary):

```powershell
docker run --rm --entrypoint ./modules/decay_calc/bin/Vdecay_calc -v "${PWD}:/work" -w /work verilator/verilator
```

This prints nothing (the testbench only dumps a trace, no `printf`) but leaves
`modules/decay_calc/bin/waveform.vcd` on disk. Then open the result natively in GTKWave:

```powershell
gtkwave modules\decay_calc\bin\waveform.vcd
```

In GTKWave: drag `clk`, `membrane_v`, `final_potential`, `weight_in`, and `sOUT` from
the SST panel on the left into the signal list, then right-click `membrane_v` →
**Data Format → Signed Decimal** (it's declared `signed` in the RTL, and GTKWave
defaults to treating vectors as unsigned). You should see the potential jump up on the
injected spike, then decay geometrically back down each cycle — the same curve
`decay_calc.sv` is computing, now visible instead of inferred from the code.

---

## Where this connects back to the repo

Once this workflow feels natural, the reusable pieces are:
- the `--Mdir modules/<name>/bin` / `modules/<name>/cpp` convention (already fits `.gitignore`),
- a `tick()` helper + assertions pattern for pure C++ testbenches,
- `--trace` + `VerilatedVcdC` for any module you want to debug visually.

That's enough to eventually fill in `CI/tasks/test.py`, which today does nothing —
but that wiring is a separate step once you're comfortable writing the testbenches by hand.
