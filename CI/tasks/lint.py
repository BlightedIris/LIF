from subprocess import run
from pathlib import Path
from lib.logger import Logger
from CI.utils import check_tooling, check_valid_file_type, FailedStep
from logging import FAILURE, SUCCESS

logger: Logger = Logger.getLogger(__name__)

TOOL = "verilator"
VERBOSE = True
FAIL_ON_WARNING = False
LINTABLE_FILES = [".sv", ".v"]
FIX_WARNINGS = False
FIX_ERRORS = False
REFORMAT = True

DEFAULTS = {
    "tool" : TOOL,
    "verbose" : VERBOSE,
    "fail-on-warning" : FAIL_ON_WARNING,
    "lintable_files" : LINTABLE_FILES,
    "fix-warnings": FIX_WARNINGS,
    "fix-errors" : FIX_ERRORS,
    "reformat" : REFORMAT
}

def get_stats(problems):
    warnings = "Warnings:\n" + "\n".join(problems['warnings'])
    errors  = "Errors:\n" + "\n".join(problems['errors']) if problems['errors'] else ""
    return warnings + errors

def lint_file(file: Path, config: dict):
    header = f"Linting {file}"
    logger.title(title=header, width=80)

    cmd = [config['tool'], "--lint-only", "-Wall"]

    if not config['fail-on-warning']:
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
        line_type = ""
        for line in proc.stderr.splitlines():
            if line.startswith("%"):
                if "%Warning" in line:
                    line_type = "warning"
                    problems["warnings"] += [line]
                elif r"%Error" in line:
                    line_type = "error"
                    problems["errors"] += [line]

            elif config['verbose']:
                if line_type == "warning":
                    problems["warnings"] += [line]
                elif line_type == "error":
                    problems["warnings"] += [line]

        if problems['errors']:
            raise FailedStep("lint", get_stats(problems=problems))
        else:
            logger.section(header="Linting Passed!", message="Details:\n" + get_stats(problems=problems), level=SUCCESS)
    else:
        logger.success("Linting Passed!")

    logger.separator()


    return True


def entry(file: Path, config: dict = DEFAULTS):
    logger.info("Running Lint step")
    config = DEFAULTS | config

    logger.info("Checking tooling...")
    check_tooling(TOOL)
    logger.info("Proceeding...")

    outcomes = []
    if not file.exists():
        logger.error(f"Path {file} does not exist.")
        return False

    elif check_valid_file_type(file, LINTABLE_FILES):
        try:
            outcome = lint_file(file, config=config)
            outcomes.append(outcome)
        except FailedStep as e:
            logger.section(header="Failed Linting!", message=f"Failed linting due to:\n{e.errors}", level=FAILURE)

    if config['fix-warnings']:
        pass

    if config['fix-errors']:
        pass

    return outcomes
