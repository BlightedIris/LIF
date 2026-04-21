# This python file will serve to format files according to linting rules of verilator
from pathlib import Path
from enum import Enum
from dataclasses import dataclass

class HandableWarning(Enum):
    EOFNEWLINE = 0
    UNUSEDPARAM = 1
    UNUSEDSIGNAL = 2

@dataclass
class formater:
    style: str = "verible-verilog-format"

def extract_warnings(log: str):
    return []

def handle_warning(log: str, file: Path):
    warnings = extract_warnings(log)
    for warning in warnings:
        match warning:
            case HandableWarning.EOFNEWLINE:
                print(f"EOF newline warning in {file}, adding newline.")
                with open(file, "a") as f:
                    f.write("\n")

def format(outcomes):
    for proc in outcomes:
        if proc.stderr:
            print(proc.stderr)