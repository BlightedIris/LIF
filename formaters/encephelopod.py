from argparse import ArgumentParser
from subprocess import run
from pathlib import Path
from typing import NamedTuple
from logging import getLogger

logger = getLogger("ENCEPHELOPOD")
# This file should only impact aesthetics of the file and correct non functional warnings
# Should formatting files require a single tool? Makes it a lot easier to maintain, and if a new tool comes by, we can
# Just emulate the standards with its own CLI. Not sure if it makes a lot of sense to make this super generic.

TOOL = "verible-verilog-format"

FORMAT_FLAGS = [
        "--column_limit", "120",
        "--indentation_spaces", "4",
        "--assignment_statement_alignment", "align",
        "--case_items_alignment", "align",
        "--class_member_variable_alignment", "align",
        "--distribution_items_alignment", "align",
        "--enum_assignment_statement_alignment", "align",
        "--formal_parameters_alignment", "align",
        "--module_net_variable_alignment", "align",
        "--named_port_alignment", "align",
        "--port_declarations_alignment", "align",
        "--port_declarations_right_align_packed_dimensions", "true",
        "--port_declarations_right_align_unpacked_dimensions", "true",
        "--struct_union_members_alignment", "align",
        "--wrap_end_else_clauses", "true",
        "--inplace", "true"
    ]

def eofnewline(file: Path):
    with open(file, 'a') as f:
        content = f.read()
        if not content.endswith('\n'):
            f.write('\n')

def format(file: Path, inplace: bool):
    logger.info("Formating %s", file)

    cmd = [TOOL] +  FORMAT_FLAGS + [file]

    p = run(
        cmd,
        capture_output=True, shell=True, text=True
    )

    logger.info(p.stdout)
    logger.warning(p.stderr)

    return True

if __name__ == '__main__':

    argparse = ArgumentParser(
        prog = "Encephelopod formatting standard"
    )

    argparse.add_argument(
        "-f", "--file",
        help="File to format",
        required=True,
        nargs="+"
    )

    argparse.add_argument(
        "-t", "--tool",
        help="tool to do the linting with.",
        default="verible-verilog-format"
    )

    args = argparse.parse_args()