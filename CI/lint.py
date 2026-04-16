from subprocess import run
from argparse import ArgumentParser
from pathlib import Path
from enum import Enum
from format import format

class HandableErrors(Enum):
    EOFNEWLINE = 0
    UNUSEDPARAM = 1
    UNUSEDSIGNAL = 2

class LintableExtension(Enum):
    SV = 0
    V = 1

def handle_error(error: HandableErrors, file: Path):
    match error:
        case HandableErrors.EOFNEWLINE:
            print(f"EOF newline error in {file}, adding newline.")
            with open(file, "a") as f:
                f.write("\n")

def print_stderr(proc, verbose: bool = False):
    print("ERR:")
    if not verbose:
        for line in proc.stderr.splitlines():
            if line.startswith("%"):
                print(line)
    else:
        print(proc.stderr)

def lint_file(file: Path, verbose: bool = False):
    print(f"Linting {file}")
    proc = run(
        [
            "Verilator", "--lint-only", "-Wall", "-Wno-fatal", file.as_posix()
        ],
        capture_output=True, text=True, shell=True)

    if proc.stderr:
        print_stderr(proc, verbose)

    return proc

def check_lintable_extension(file: Path):
    if file.suffix[1:].upper() in LintableExtension._member_names_:
        return True
    else:
        print(f"File {file} is not lintable.")
    return False

def walk_dir(directory: Path, verbose: bool = False):
    outcomes = []
    for item in directory.iterdir():
        if item.is_file() and check_lintable_extension(item):
            outcomes.append(lint_file(item, verbose))
        elif item.is_dir():
            outcomes += walk_dir(item, verbose)
    return outcomes

# Check if verilator is installed
process = run(
    ["verilator", "--version"],
    capture_output=True,
    shell=True,
    text=True
)

if process.returncode != 0:
    print("Verilator not installed! Please install verilator and add it to the PATH")
    raise Exception("VerilatorNotInstalled")

argparse = ArgumentParser()
argparse.add_argument(
    "-p", "--paths",
    help="Path to what needs to be linted. If a directory is given as an argument, all files inside it will be linted",
    nargs="+",
    type=str
)

argparse.add_argument(
    "-f", "--format",
    help="Format files based on linting warnings",
    action="store_true"
)

argparse.add_argument(
    "-v", "--verbose",
    help="Enable verbose output",
    action="store_true"
)

args = argparse.parse_args()

outcomes = []

for item in args.paths:
    p_item = Path(item)

    if not p_item.exists():
        print(f"Path {item} does not exist.")
        continue

    if p_item.is_dir():
        outcomes += walk_dir(p_item, args.verbose)

    elif check_lintable_extension(p_item):
        outcomes.append(lint_file(p_item, args.verbose))

if args.format:
    format(outcomes)