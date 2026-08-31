from subprocess import run
from pathlib import Path
from lib.logger import Logger
from CI.utils import check_tooling, check_valid_file_type, FailedStep
from CI.utils import find_test_config, load_test_config, parameter_args
from logging import FAILURE, SUCCESS

logger: Logger = Logger.getLogger(__name__)

TOOL = "verilator"
VERBOSE = True
FAIL_ON_WARNING = False
LINTABLE_FILES = [".sv", ".v"]
FIX_WARNINGS = False
FIX_ERRORS = False
FORMAT = False

DEFAULTS = {
    "tool" : TOOL,
    "verbose" : VERBOSE,
    "fail-on-warning" : FAIL_ON_WARNING,
    "lintable_files" : LINTABLE_FILES,
    "fix-warnings": FIX_WARNINGS,
    "fix-errors" : FIX_ERRORS,
    "format" : FORMAT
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

    # Modules with defaultless parameters can't elaborate on their own, so
    # reuse the parameter values (and -y dirs) from the module's tb.yaml.
    cmd += parameter_args(load_test_config(find_test_config(file)))

    logger.debug(f"Running command: {' '.join(cmd + [file.as_posix()])}")

    proc = run(
        cmd + [file.as_posix()],
        capture_output=True, text=True)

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

    elif file.suffix not in config['lintable_files']:
        # Not lintable (e.g. python modules) - let the rest of the pipeline run.
        logger.info(f"{file} is not lintable. Skipping...")
        return True

    elif check_valid_file_type(file, LINTABLE_FILES):
        if config['format']:
            from CI.styles import encephelopod
            encephelopod.format(file, inplace=True)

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
