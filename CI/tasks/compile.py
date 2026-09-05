from pathlib import Path
from lib.logger import Logger
from subprocess import run
from CI.utils import find_test_config, load_test_config, parameter_args

logger: Logger = Logger.getLogger(__name__)

TOOL = "verilator"
DESTINATION = "modules"
DESTINATION_ARG = "-Mdir"
TO_BINARY = False
TO_BINARY_ARG = "--binary"
TO_CPP = True
TO_CPP_ARG = "--cc"
TO_EXE = False
TO_EXE_ARG = "--exe"
ARGS = ["-Wno-fatal", "-Wall", "--build", "-j", "0"]

DEFAULTS = {
    "tool" : TOOL,
    "args" : ARGS,
    "destination" : DESTINATION,
    "destination-arg": DESTINATION_ARG,
    "to-binary": TO_BINARY,
    "to-binary-arg" : TO_BINARY_ARG,
    "to-cpp" : TO_CPP,
    "to-cpp-arg" : TO_CPP_ARG,
    "to-exe" : TO_EXE,
    "to-exe-arg" : TO_EXE_ARG
}

COMPILABLE_FILES = [".sv", ".v"]

def entry(file: Path, config: dict):
    config = DEFAULTS | config

    if file.suffix not in COMPILABLE_FILES:
        # Not compilable (e.g. python modules) - let the rest of the pipeline run.
        logger.info(f"{file} is not compilable. Skipping...")
        return True

    header = f"Compiling {file}"
    logger.title(title=header, width=80)

    bin_dir = Path(config['destination']) / Path(file.stem) / Path("bin")
    bin_dir.mkdir(parents=True, exist_ok=True)

    cmd = [config['tool']] + config['args']

    # Modules with defaultless parameters can't elaborate on their own, so
    # reuse the parameter values (and -y dirs) from the module's tb.yaml.
    cmd += parameter_args(load_test_config(find_test_config(file)))

    if config['to-exe']:
        cmd += [config['to-binary-arg'] , config["to-exe-arg"]]

    elif config['to-binary']:
        cmd += [config["to-binary-arg"]]

    if config['to-cpp']:
        cmd += [config["to-cpp-arg"]]

    cmd += ["-Mdir", bin_dir.as_posix(), file.as_posix()]

    logger.debug(f"Running command: {' '.join(cmd)}")

    p = run(cmd, text=True, capture_output=True)

    for line in p.stdout.splitlines():
        logger.info(line)

    if p.returncode != 0:
        for line in p.stderr.splitlines():
            logger.error(line)
        logger.failure(f"Failed compiling {file}")
        return False

    logger.success(f"Compiled {file}")
    return True
