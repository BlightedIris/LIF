from pathlib import Path
from lib.logger import Logger
from subprocess import run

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

def run_compile_command(cmd):
    p = run(
            cmd, shell=True, text=True, capture_output=True
        )

    print(p.stdout)
    print(p.stderr)


def entry(file: Path, config: dict):
    config = DEFAULTS | config
    header = f"Compiling {file}"
    logger.title(title=header, width=80)

    bin_dir = Path(config['destination']) / Path(file.stem) / Path("bin")
    bin_dir.mkdir(exist_ok=True)

    cmd = [config['tool']] + config['args']

    if config['to-exe']:
        cmd += [config['to-binary-arg'] , config["to-exe-arg"]]

    elif config['to-binary']:
        cmd += [config["to-binary-arg"]]

    if config['to-cpp']:
        cmd += [config["to-cpp-arg"]]

    cmd += ["-Mdir", bin_dir.as_posix()[1:], file.as_posix()]
    run_compile_command(cmd)

    