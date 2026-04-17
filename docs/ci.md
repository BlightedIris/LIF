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
`uv run -m ci -w {workflow} -f {files or directories}`
where workflow is the name of the file to be used. The file needs to exist inside pipelines.
example:
`uv run -m ci -w main -f .\modules\neuron`

# Look into simulation and testing with Verilator:
https://github.com/fadialzammar/verilator-tutorials/blob/main/Introduction/README.md
