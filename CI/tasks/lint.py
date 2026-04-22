from subprocess import run
from argparse import ArgumentParser
from pathlib import Path
from enum import Enum
from logging import getLogger
from dataclasses import dataclass

logger = getLogger(__name__.upper())

@dataclass
class linter:
    verbose: bool = False
    fail_on_warning: bool = False
    tooling: str = "Verilator"

class LintableExtension(Enum):
    SV = 0
    V = 1

def lint_file(file: Path, linter: linter):
    logger.info(f"Linting {file}")

    cmd = [linter.tooling, "--lint-only", "--quiet","-Wall"]

    if not linter.fail_on_warning:
        cmd.append("-Wno-fatal")


    logger.debug(f"Running command: {' '.join(cmd + [file.as_posix()])}")

    proc = run(
        cmd + [file.as_posix()],
        capture_output=True, text=True, shell=True)

    problems = {
        "file": str(file),
        "warnings": [],
        "errors": []
    }

    if proc.stderr:
        logger.info("STD. ERR:")
        line_type = ""
        for line in proc.stderr.splitlines():
            if line.startswith("%"):
                if "%Warning" in line:
                    logger.warning(line)
                    line_type = "warning"
                    problems["warnings"] = problems.get("warnings", []) + [line]
                elif r"%Error" in line:
                    logger.error(line)
                    line_type = "error"
                    problems["errors"] = problems.get("errors", []) + [line]
            else:
                if linter.verbose:
                    if line_type == "warning":
                        logger.warning(line)
                    elif line_type == "error":
                        logger.error(line)

    return problems

def check_lintable_extension(file: Path):
    if file.suffix[1:].upper() in LintableExtension._member_names_:
        return True
    else:
        logger.error(f"File {file} is not lintable.")
    return False

def entry(files: list[Path], config: linter):
    outcomes = []

    for file in files:
        if not file.exists():
            logger.error(f"Path {file} does not exist.")
            continue

        if file.is_dir():
            outcomes += entry(list(file.iterdir()), config)

        elif check_lintable_extension(file):
            outcomes.append(lint_file(file, linter=config))

    return outcomes

if __name__ == '__main__':
    argparse = ArgumentParser()
    argparse.add_argument(
        "-f", "--files",
        help="Path to what needs to be linted. If a directory is given as an argument, all files inside it will be linted",
        nargs="+",
        type=str
    )

    argparse.add_argument(
        "-v", "--verbose",
        help="Enable verbose output",
        action="store_true"
    )

    argparse.add_argument(
        "-t", "--tooling",
        help="Specify the linting tool to use",
        default="Verilator"
    )

    argparse.add_argument(
        "-fow", "--fail-on-warning",
        help="Fail on linting warnings",
        action="store_true"
    )

    args = argparse.parse_args()

    li = linter(args.verbose, tooling=args.tooling, fail_on_warning=args.fail_on_warning)

    lint([Path(f) for f in args.files], config=li)
