# This python file will serve to format files according to linting rules of verilator
from pathlib import Path
from enum import Enum

class HandableErrors(Enum):
    EOFNEWLINE = 0
    UNUSEDPARAM = 1
    UNUSEDSIGNAL = 2

def handle_error(error: HandableErrors, file: Path):
    match error:
        case HandableErrors.EOFNEWLINE:
            print(f"EOF newline error in {file}, adding newline.")
            with open(file, "a") as f:
                f.write("\n")

def format(outcomes):
    for proc in outcomes:
        if proc.stderr:
            print(proc.stderr)