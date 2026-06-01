The CI pipeline follows this flow:

- get all the relevant files to be put through the pipeline
  - How does a user pass this stuff in an ergonomic way?
- get the right workflow to be applied
  - Simple arg
- breakdown files into their dependencies
  - This is where the trickyness is
- start from the bottom of the dependency tree, upwards
  - If dependencies fail steps, stop that chain, but continue the others
  - else continue to the next module in the chain
  - Things should be done in parallel as much as possible to speed up compilation
- Testing should be a dedicated step in the CI pipeline
  - If a test for a module doesn't exist, then flag that but don't mark as a failure

# Dependencies
[uv](https://github.com/astral-sh/uv)
[verliator](https://github.com/verilator/verilator)
[verible verilog suite](https://github.com/chipsalliance/verible)

CI to be ran using:
`uv run -m ci -w {workflow}`
where workflow is the name of the file to be used. The file needs to exist inside pipelines.
example:
`uv run -m ci -w main`