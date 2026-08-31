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

# Dependencies
[uv](https://github.com/astral-sh/uv)
[verliator](https://github.com/verilator/verilator)
[verible verilog suite](https://github.com/chipsalliance/verible)

CI to be ran using:
`uv run python -m CI -w {workflow} -f {files or directories}`
where workflow is the name of the file to be used. The file needs to exist inside pipelines.
Single tasks can be run with `-t`:
`uv run python -m CI -t {task}`
`-f` defaults to `designs host`, so the bare `-t test` builds and runs every test bench in the tree - the design's, and the host program's.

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