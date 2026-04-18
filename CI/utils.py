from subprocess import run
import logging

logger = logging.getLogger(__name__.upper())

def check_tooling(tool):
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