from argparse import ArgumentParser
from subprocess import run
from pathlib import Path
from lib.logger import Logger
from CI.utils import check_tooling

logger = Logger.getLogger("ENCEPHELOPOD")

# VARIABLES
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
    ]

# ENTRY POINT
def format(files: list[Path], inplace: bool = True):
    check_tooling(TOOL)

    for file in files:
        logger.info("Formating %s", file)

        if inplace:
            FORMAT_FLAGS.extend(["--inplace", "true"])

        cmd = [TOOL] + FORMAT_FLAGS + [file.as_posix()]

        p = run(
            cmd,
            capture_output=True, shell=True, text=True
        )
        for line in p.stdout.splitlines():
            logger.info(p.stdout)
        for line in p.stderr.splitlines():
            if line == "true: No such file or directory":
                continue
            logger.error(line)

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
        "-i", "--inplace",
        help="Format in place",
        action="store_true"
    )

    args = argparse.parse_args()

    for file in args.files:
        format(file, args.inplace)