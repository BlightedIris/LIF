from subprocess import run
from pathlib import Path
from lib.logger import Logger

logger = Logger.getLogger(__name__.upper())

class FailedStep(Exception):
    def __init__(self, step, errors):
        super().__init__(f"Failed Step: {step}.")
        self.errors = errors

def check_tooling(tool: str):
    # Check if tool is installed
    process = run(
        [tool, "--version"],
        capture_output=True,
        shell=True,
        text=True
    )

    if process.returncode != 0:
        logger.warning("Tool not installed! Please install it and add it to the PATH")
        logger.debug(f"Return code: {process.returncode}")
        raise Exception(tool.capitalize() + " not installed")

def check_valid_file_type(file: Path, valid_extensions):
    if file.suffix in valid_extensions:
        return True
    else:
        logger.error(f"File {file} is not valid.")
    return False
