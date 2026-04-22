from subprocess import run
from pathlib import Path
from lib.logger import Logger
from CI.utils import check_tooling, check_valid_file_type

logger = Logger.getLogger(__name__)

TOOL = "verilator"
VERBOSE = True
FAIL_ON_WARNING = False
LINTABLE_FILES = [".sv", ".v"]

DEFAULTS = {
    "tool" : TOOL,
    "verbose" : VERBOSE,
    "fail_on_warning" : FAIL_ON_WARNING,
    "lintable_files" : LINTABLE_FILES
}

def lint_file(file: Path, config: dict):
    logger.info(f"Linting {file} -----------------------")

    cmd = [config['tool'], "--lint-only", "-Wall"]

    if not config['fail_on_warning']:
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
                if config['verbose']:
                    if line_type == "warning":
                        logger.warning(line)
                    elif line_type == "error":
                        logger.error(line)
    else:
        logger.success("Linting Passed!")

    logger.info("--------------------------------------")
    return problems


def entry(files: list[Path], config: dict = DEFAULTS):
    logger.info("Running Lint step")
    config = DEFAULTS | config

    logger.info("Checking tooling...")
    check_tooling(TOOL)
    logger.info("Proceeding...")

    outcomes = []
    for file in files:
        if not file.exists():
            logger.error(f"Path {file} does not exist.")
            continue

        if file.is_dir():
            outcomes += entry(list(file.iterdir()), config)

        elif check_valid_file_type(file, LINTABLE_FILES):
            outcomes.append(lint_file(file, config=config))

    if config['fix-warnings']:
        pass

    if config['fix-errors']:
        pass

    return outcomes
