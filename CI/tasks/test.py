import os
import sys
from pathlib import Path
from subprocess import run, TimeoutExpired
from lib.logger import Logger
from logging import SUCCESS, FAILURE
from CI.utils import check_tooling, load_test_config, format_parameter, parameter_args

logger: Logger = Logger.getLogger(__name__)

TOOL = "verilator"
ARGS = ["--cc", "--exe", "--build", "-j", "0", "-Wall", "-Wno-fatal"]
TEST_DIR = "test"
TEST_BENCH = "tb.cpp"
PY_TEST_BENCH = "tb.py"
TEST_CONFIG = "tb.yaml"
BUILD_DIR = "cpp"
TIMEOUT = 120

DEFAULTS = {
    "tool": TOOL,
    "args": ARGS,
    "test-dir": TEST_DIR,
    "test-bench": TEST_BENCH,
    "py-test-bench": PY_TEST_BENCH,
    "test-config": TEST_CONFIG,
    "build-dir": BUILD_DIR,
    "timeout": TIMEOUT,
}


def build(file: Path, test_bench: Path, build_dir: Path, test_config: dict, config: dict) -> bool:
    cmd = [config["tool"]] + config["args"]
    cmd += test_config.get("verilator-args") or []
    cmd += parameter_args(test_config)

    cmd += ["-Mdir", build_dir.as_posix(), file.as_posix()]
    cmd += [Path(source).as_posix() for source in test_config.get("sources") or []]
    cmd += [test_bench.as_posix()]

    logger.debug(f"Running command: {' '.join(cmd)}")

    proc = run(cmd, capture_output=True, text=True)

    if proc.returncode != 0:
        logger.section(header="Build Failed!",
                       message=proc.stderr or proc.stdout,
                       level=FAILURE)
        return False

    logger.success("Build Passed!")
    return True


def run_test(file: Path, build_dir: Path, test_config: dict, config: dict) -> bool:
    exe = build_dir / f"V{file.stem}"
    parameters = test_config.get("parameters") or {}

    # Hand the parameters to the test bench as plusargs (+NAME=value) so
    # the cpp side can stay in sync with what the module was built with.
    plusargs = [f"+{name}={int(value) if isinstance(value, bool) else value}"
                for name, value in parameters.items()]

    logger.debug(f"Running command: {' '.join([exe.as_posix()] + plusargs)}")

    try:
        proc = run([exe.as_posix()] + plusargs,
                   capture_output=True, text=True,
                   timeout=config["timeout"])
    except TimeoutExpired:
        logger.failure(f"Test timed out after {config['timeout']}s")
        return False

    output = (proc.stdout or "") + (proc.stderr or "")

    if proc.returncode == 0:
        logger.section(header="Test Passed!", message=output, level=SUCCESS)
        return True

    if proc.returncode < 0:
        logger.section(header=f"Test crashed! (signal {-proc.returncode})",
                       message=output, level=FAILURE)
    else:
        logger.section(header=f"Test Failed! ({proc.returncode} failing check(s))",
                       message=output, level=FAILURE)
    return False


def run_python_test(file: Path, test_bench: Path, config: dict) -> bool:
    # Python test benches are plain unittest files, run with the current
    # interpreter. PYTHONPATH is set to the repo root so they can import
    # the designs/ptsv packages.
    env = os.environ | {"PYTHONPATH": Path.cwd().as_posix()}
    cmd = [sys.executable, test_bench.as_posix(), "-v"]

    logger.debug(f"Running command: {' '.join(cmd)}")

    try:
        proc = run(cmd, capture_output=True, text=True,
                   timeout=config["timeout"], env=env)
    except TimeoutExpired:
        logger.failure(f"Test timed out after {config['timeout']}s")
        return False

    output = (proc.stdout or "") + (proc.stderr or "")

    if proc.returncode == 0:
        logger.section(header="Test Passed!", message=output, level=SUCCESS)
        return True

    logger.section(header="Test Failed!", message=output, level=FAILURE)
    return False


def entry(file: Path, config: dict = DEFAULTS):
    config = DEFAULTS | config

    test_dir = file.parent / config["test-dir"] / file.stem

    if file.suffix == ".py":
        test_bench = test_dir / config["py-test-bench"]
        if not test_bench.exists():
            # Flag missing tests, but don't fail the pipeline over them.
            logger.warning(f"No test bench for {file.stem} (expected {test_bench}). Skipping...")
            return True

        logger.title(title=f"Testing {file.stem}", width=80)

        # A python bench has no verilator parameters, but it can still ask for
        # more time in its tb.yaml - the network bench builds the design it
        # generates, which takes a good deal longer than a plain unit test.
        test_config = load_test_config(test_dir / config["test-config"])
        if test_config.get("timeout"):
            config = config | {"timeout": test_config["timeout"]}

        return run_python_test(file, test_bench, config)

    logger.info("Checking tooling...")
    check_tooling(config["tool"])
    logger.info("Proceeding...")

    test_bench = test_dir / config["test-bench"]

    if not test_bench.exists():
        # Flag missing tests, but don't fail the pipeline over them.
        logger.warning(f"No test bench for {file.stem} (expected {test_bench}). Skipping...")
        return True

    logger.title(title=f"Testing {file.stem}", width=80)

    test_config = load_test_config(test_dir / config["test-config"], warn=True)
    build_dir = test_dir / config["build-dir"]

    if not build(file, test_bench, build_dir, test_config, config):
        return False

    return run_test(file, build_dir, test_config, config)
