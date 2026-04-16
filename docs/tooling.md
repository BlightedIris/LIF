#Verilator

Verilator is the default tool for all System Verilog in this repo.
If using the docker container for Verilator it is recommended that a Verilator.cmd file is added to the path with the following code:

```
@echo off
docker run --rm -v "%CD%:/work" -w /work verilator/verilator %*
```
