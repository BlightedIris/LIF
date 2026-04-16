import subprocess
from pathlib import Path
from argparse import ArgumentParser

parser = ArgumentParser(
    prog="Compile Your System Verilog (CYSV)",
    description="This file takes in `.sv` files and compiles them into c++ so they can be simulated",
    epilog="Happy compiling!"
    )

parser.add_argument(
    "-m", "--modules",
    type=list[str],
    nargs=*,
    help="The modules you wish to compile",
    default=[]
)

parser.add_argument(
    "-t", "--tests",
    type=list[str],
    nargs=*,
    help="The test benches you want to compile",
    default=[]
)

args = parser.parse_args()

for test in args.tests:
    

MODULES = list(Path("modules").rglob("*.sv"))
TESTS = list(Path("test").rglob("*.sv"))

def compile():
    print(MODULES)
    print(TESTS)
    for f in MODULES:
        print("########", f, "########")
        result = subprocess.run(
            ["verilator", "--sv", "--binary", "--build", "-Wno-fatal", "-j", "0", "--public", "-Mdir", "./bin", str(f.as_posix())],
            capture_output=True, text=True, shell=True
        )
        if result.returncode != 0:
            print(f"ERROR: {f}\n{result.stderr}")
            raise SystemExit(1)
    for f in TESTS:
        print("########", f, "########")
        result = subprocess.run(
            ["verilator", "--sv", "--binary", "--build", "-Wno-fatal", "-j", "0", "--public", "-Mdir", "./bin", str(f.as_posix())],
            capture_output=True, text=True, shell=True
        )
        if result.returncode != 0:
            print(f"ERROR: {f}\n{result.stderr}")
            raise SystemExit(1)
compile()
