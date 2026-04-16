from subprocess import run
from argparse import ArgumentParser
from pathlib import Path

# Check if verilator is installed
process = run(
    ["verilator", "--version"],
    capture_output=True,
    shell=True,
    text=True
)

if process.returncode != 0:
    print("Verilator not installed! Please install verilator and add it to the PATH")
    raise "VerilatorNotInstalled"

argparse = ArgumentParser()
argparse.add_argument(
    "-p", "--paths",
    help="Path to what needs to be linted. If a directory is given as an argument, all files inside it will be linted",
    nargs="+",
    type=str
)

args = argparse.parse_args()

for item in args.paths:
    if Path(item).exists() and Path(item).is_dir():
        for file in Path(item).iterdir():
            proc = run(
                [
                    "Verilator", "--lint-only", "-Wall", Path(file).as_posix()
                ],
                capture_output=True, text=True, shell=True)

            if proc.stderr:
                print("ERR:", proc.stderr)
            print(proc.stdout)
