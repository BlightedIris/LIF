The CI pipeline follows this flow:

- get all the relevant files to be put through the pipeline # Done
  - How does a user pass this stuff in an ergonomic way? # Done
- get the right workflow to be applied # Done
  - Simple arg # Done
- breakdown files into their dependencies # TODO
  - This is where the trickyness is
- start from the bottom of the dependency tree, upwards # TODO
  - If dependencies fail steps, stop that chain, but continue the others
  - else continue to the next module in the chain
  - Things should be done in parallel as much as possible to speed up compilation
- Testing should be a dedicated step in the CI pipeline # Done
  - If a test for a module doesn't exist, then flag that but don't mark as a failure

- Schemas:
  - Figure out a way of adding a schema that we can in theory check everything against.

# Pipelines

A pipeline is a list of steps in `CI/pipelines/<name>.yaml`, run with
`-w <name>`. A single task can be run without a pipeline with `-t <task>`.

Steps come in two scopes. Most act on **one module at a time**: the runner
walks the tree and applies them to every `.sv`/`.py` it finds, and a module
whose step fails is dropped rather than carried into the next step. A task
that acts on **the whole design** - training it, synthesising it, flashing it -
sets `SCOPE = "project"` in its module and is run once, after every per-module
step has passed. Project steps run in order and stop at the first failure.

`python -m CI` exits non-zero if anything failed, so a pipeline can gate a
commit or a deploy.

## deploy

`-w deploy` is the whole thing, source to board:

| step | scope | what it does |
| --- | --- | --- |
| `lint` | module | formats, then lints every RTL file |
| `test` | module | builds and runs every test bench |
| `train` | project | trains on MNIST, quantises, exports the RTL |
| `test_trained` | project | simulates the export against the reference model, then measures accuracy |
| `synthesize` | project | writes the Quartus project and compiles it |
| `flash` | project | programs the board over the USB-Blaster |

The ordering is the point: `test_trained` proves the exported design still
computes what the software says before anything is synthesised, and nothing is
flashed that was not built.

Two steps need things this repository cannot provide. `synthesize` needs
Quartus on `PATH` and the board's clock and reset pins filled into its config;
it stops with an explanation if either is missing, and `project-only: True`
writes the project without compiling. `flash` needs the board plugged in.
`docs/quartus.md` covers both.

# Dependencies
[uv](https://github.com/astral-sh/uv)
[verliator](https://github.com/verilator/verilator)
[verible verilog suite](https://github.com/chipsalliance/verible)

CI to be ran using:
`uv run python -m CI -w {workflow} -f {files or directories}`
where workflow is the name of the file to be used. The file needs to exist inside pipelines.
Single tasks can be run with `-t`:
`uv run python -m CI -t {task}`
`-f` defaults to `designs host training`, so the bare `-t test` builds and runs every test bench in the tree - the design's, the host program's and the training loop's.

# Testing
Each module keeps its tests in `module_dir/test/<module_name>/`:
- `tb.cpp` — the verilator test bench (for .sv modules). It should return the number of failing checks from `main` (0 = pass). Parameters arrive as plusargs (`+NAME=value`).
- `tb.py` — the test bench for python modules (e.g. the layers). Plain `unittest` files run with the project interpreter; `PYTHONPATH` is set to the repo root so they can import `designs`/`ptsv`.
- `tb.yaml` — the test configuration:
  - `parameters:` map of module parameters, passed to verilator as `-G<NAME>=<value>` (strings are quoted for SV, e.g. INIT_DATA paths) and to the test executable as `+<NAME>=<value>`.
  - `include-dirs:` verilator library dirs (`-y`) for resolving submodules.
  - `sources:` extra .sv files to compile in explicitly.
  - `verilator-args:` extra flags for the build.
  All paths are relative to the repo root.
The `lint` and `compile` tasks also read `tb.yaml` so modules with defaultless parameters can elaborate. Modules without a test bench are flagged but don't fail the pipeline. The `lint` task takes a `format: bool` config which applies verible formatting (the encephelopod style) to the files it inspects before linting.

# Look into simulation and testing with Verilator:
https://github.com/fadialzammar/verilator-tutorials/blob/main/Introduction/README.md