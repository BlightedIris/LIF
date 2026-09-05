from shutil import which
from pathlib import Path
import yaml
from lib.logger import Logger

logger = Logger.getLogger(__name__.upper())

TEST_DIR = "test"
TEST_CONFIG = "tb.yaml"

def find_test_config(file: Path) -> Path:
    # module_dir/test/<module>/tb.yaml, next to the module's test bench
    return file.parent / TEST_DIR / file.stem / TEST_CONFIG

def load_test_config(config_file: Path, warn: bool = False) -> dict:
    if not config_file.exists():
        if warn:
            logger.warning(f"No {config_file.name} found next to the test bench. Using defaults...")
        return {}
    with open(config_file, "r") as f:
        return yaml.safe_load(f) or {}

def format_parameter(value):
    # Verilator -G values: bools become 1/0, strings need to keep their
    # quotes all the way into verilator so SV sees a string literal.
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, str):
        return f'"{value}"'
    return str(value)

def parameter_args(test_config: dict) -> list[str]:
    parameters = test_config.get("parameters") or {}
    args = [f"-G{name}={format_parameter(value)}" for name, value in parameters.items()]
    for directory in test_config.get("include-dirs") or []:
        args += ["-y", Path(directory).as_posix()]
    return args

class FailedStep(Exception):
    def __init__(self, step, errors):
        super().__init__(f"Failed Step: {step}.")
        self.errors = errors

def check_tooling(tool: str):
    # Check if tool is installed
    if which(tool) is None:
        logger.warning("Tool not installed! Please install it and add it to the PATH")
        raise Exception(tool.capitalize() + " not installed")

def check_valid_file_type(file: Path, valid_extensions):
    if file.suffix in valid_extensions:
        return True
    else:
        logger.error(f"File {file} is not valid.")
    return False