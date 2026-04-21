from argparse import ArgumentParser
from subprocess import run
# This file should only impact aesthetics of the file and correct non functional warnings
def eofnewline(file):
    with open(file, 'a') as f:
        content = f.read()
        if not content.endswith('\n'):
            f.write('\n')

def get_formatting_params(tool) -> list[str]:
    match tool:
        case "verible-verilog-format":
            return get_verible_format_flags()
        case _:
            return []

def get_verible_format_flags():
    return [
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

def main():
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

    cmd = [args.tool, "--inplace"] + get_formatting_params(args.tool) + [args.file[0]]

    p = run(
        cmd,
        capture_output=True, shell=True, text=True
    )

    print(p.stdout)
    print(p.stderr)

    main()