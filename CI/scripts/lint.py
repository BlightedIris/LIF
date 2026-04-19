from subprocess import run
from argparse import ArgumentParser
from pathlib import Path
from enum import Enum
from logging import getLogger

logger = getLogger(__name__.upper())

class LintableExtension(Enum):
    SV = 0
    V = 1

def lint_file(file: Path, verbose: bool = False):
    logger.info(f"Linting {file}")

    proc = run(
        [
            "Verilator", "--lint-only", "-Wall", "-Wno-fatal", file.as_posix()
        ],
        capture_output=True, text=True, shell=True)

    problems = []
    if proc.stderr:
        logger.info("STD. ERR:")
        line_type = ""
        for line in proc.stderr.splitlines():
            if line.startswith("%"):
                problems.append(line+"\n")
                if "%Warning" in line:
                    logger.warning(line)
                    line_type = "warning"
                elif r"%Error" in line:
                    logger.error(line)
                    line_type = "error"
            else:
                problems[-1] += line + "\n"
                if verbose:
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

def lint(files: list[Path], verbose: bool = False):
    outcomes = []

    for file in files:
        if not file.exists():
            logger.error(f"Path {file} does not exist.")
            continue

        if file.is_dir():
            outcomes += lint(list(file.iterdir()), verbose)

        elif check_lintable_extension(file):
            outcomes.append(lint_file(file, verbose))

    return outcomes

if __name__ == '__main__':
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
    lint([Path(p) for p in args.paths], verbose=args.verbose)
