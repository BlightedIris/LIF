# TODO

The work queued up after getting the design onto the board.

## 1. Send images without reflashing

A way to push a new image to a running board and read the answer back, without
rebuilding or reprogramming anything.

The transport already does this — `host/transport.py` shifts words over Virtual
JTAG and `load_start` swaps the image — so what is missing is the layer above:
something that stays connected, takes images as they arrive, and reports
results, rather than a one-shot CLI invocation.

Blocked on the same thing as the known gap below: **neuron state is not cleared
between images**, so the second image a running board sees is not comparable to
the first. Repeated sends are not meaningful until that is fixed, which makes
this and item 4 the same piece of work in practice.

## 2. Update the README — done

Rewritten 2026-09-05 (`e17a4b3`) around what the project actually does: status
and verified numbers, quick start, how the pieces hand off, the hardware notes,
and the list of constructs Quartus rejects that Verilator accepts.

## 3. Setup script

One script that takes a fresh machine to a working checkout: `uv sync`, the
udev rule for the USB-Blaster, a check that Quartus and Verilator are on PATH,
and a sanity run of the bench suite.

Most of what it needs to do is already written down in `docs/quartus.md` and
the README — this is turning that checklist into something executable.

Note that the udev rule needs root, so the script has to either ask for it
explicitly or print the command rather than silently failing.

## 4. Remaining issues

- **Neuron state is not cleared between images.** `input_layer.sv` only walks
  its `StClear` pass on reset, and `load_start` does not trigger one, while
  `reference_run` starts fresh every call. Only the first image after a load is
  comparable to the reference. Per the project's own contract the fix goes into
  the software model first, then the RTL follows.
- **`bram.sv` no longer resets `entry`.** Removing that reset was required to
  get the memory to infer as M10K. The benches accept it and the read semantics
  are preserved exactly, but it is a hardware-only behaviour change and has not
  had a second pair of eyes.
- **No guard against the Quartus/Verilator divergences.** Three of the four
  found on 2026-09-05 are pure grep — `localparam` in a parameter port list,
  `parameter string`, `ram_style` instead of `ramstyle` — and each cost a full
  compile to find. They belong in the lint task, in the same spirit as the
  existing no-`genvar` rule.
- **Dependabot reports 10 vulnerabilities on `main`** (1 critical, 1 high).
  Untriaged.
- **`docs/ci.md` lists schema validation as a TODO** and `yamale` is already a
  dependency. The two config files added on 2026-09-05 validate by hand
  (unknown keys are an error); a schema would replace that.

## 5. Refactor for legibility

Make what exists easier to read. Candidates noticed while working, not a plan:

- `Network.__init__` takes `**kwargs` and pulls named values out of it, so the
  accepted arguments are invisible from the signature. Same in `InputLayer` and
  `HiddenLayer`, where `BAD_KWARG` is *constructed* as a default rather than
  raised — a missing `neuron_count` yields an exception object as a value
  instead of an error.
- `training_loop.py` is losses, encoding, quantisation, the loop and a CLI in
  one file.
- `AddrCountDepht` in `neuron_calc.sv` is a typo, left alone because it touches
  call sites.
- `training/demo.yaml` is unused and predates the config work.
- `designs/networks/quartus` is a combination of things that should probably live somewhere else. Something like a "quartz" folder containing all of the things related to creating and managing quartus projects. In addition to that we should create a folder inside designs called "top" that holds all of our top designs. This shouldn't be mixed in with the rest of the file. All other board/hardware stuff should live in a folder called "boards". To be able to customise board access/control with OOP would be useful.

## 6. Add tests

There are currently no tests for the hardware of:
- hidden layer


## 7. Tie the cleanup step to the test step

Cleanup step is tied to the test step. Any path provided should check for an
existing `cpp` dir (and any other generated artifacts) and delete them prior to
starting any compilation step.

Found the hard way on 2026-09-20: a stale `designs/layers/test/input_layer/cpp`
made `test_generated_module_passes_the_rtl_bench` fail with WIDTHTRUNC warnings
against `input_layer.sv`, reproducibly, while a clean checkout of the same
commit passed. It reads as a source regression and costs a bisect to find.
