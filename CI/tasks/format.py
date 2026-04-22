from lib.logger import Logger
import importlib
from pathlib import Path

logger = Logger.getLogger(__name__)

# CONSTANTS
STYLE    = "encephelopod"
INPLACE  = True

DEFAULTS = {
    "style": STYLE,
    "inplace": INPLACE
}

# ENTRY POINT
def entry(files: list[Path], config: dict = DEFAULTS):
    config = DEFAULTS | config
    try:
        module = importlib.import_module("CI.styles." + config['style'])
    except Exception as e:
        logger.error("Formatting module not found. Skipping step...")
        logger.error(e)
        return False

    logger.info(f"Running {config['style']} style.")

    if not getattr(module, "format"):
        logger.error("Formatting entry point not found. Skipping step...")
        return False

    module.format(files, config.get("inplace", False))

    logger.success("Formated Successfully!")

    return True