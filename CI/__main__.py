import importlib
import inspect
import traceback
from argparse import ArgumentParser, Namespace
from logging import ERROR
from pathlib import Path

import yaml
from lib.logger import Logger

logger = Logger.getLogger("CI")

VALID_FILE_TYPES = [".sv", ".v", ".py"]
# "test" is skipped so test benches aren't picked up as modules themselves.
SKIP_DIRS = ["cpp", "obj_dir", "__pycache__", "modules", "test"]

# A task runs once per module by default. Tasks that act on the design as a
# whole - training it, synthesising it, flashing it - set SCOPE = "project"
# and are run once, after every per-file step has passed.
FILE_SCOPE = "file"
PROJECT_SCOPE = "project"


def load_workflow(workflow: str | list[str]) -> dict:
    if isinstance(workflow, list):
        return {"steps": [{"task": step, "config": {}} for step in workflow]}

    path = Path(__file__).parent / "pipelines" / f"{workflow}.yaml"
    with open(path, "r") as f:
        return yaml.safe_load(f)


def load_task(name: str):
    """Import a task module, or None if it cannot be used."""
    try:
        module = importlib.import_module(f"CI.tasks.{name}")
    except ModuleNotFoundError:
        logger.error(f"Module {name} not found. Skipping...")
        return None

    if not hasattr(module, "entry"):
        logger.error(f"{name}: Entry function not found. Skipping...")
        return None

    return module


def call_task(module, name: str, file, config: dict) -> bool:
    try:
        return bool(module.entry(file=file, config=config))
    except TypeError:
        logger.error("Bad argument given to function:")
        logger.error(f"FUNCTION SIGNATURE: {inspect.signature(module.entry)}")
        logger.error(f"TASK: {name}")
        return False
    except Exception:
        logger.section(
            header=f"Unhandled exception in {name}",
            message=traceback.format_exc(),
            level=ERROR,
        )
        return False


def run_file_steps(files: list[Path], steps: list[dict]) -> bool:
    """Walk the tree, running the per-module steps on every module found."""
    passed = True

    for file in files:
        if file.is_dir():
            if file.name in SKIP_DIRS:
                continue
            passed &= run_file_steps(sorted(Path(file).iterdir()), steps)
            continue

        if file.suffix not in VALID_FILE_TYPES or file.name.startswith("__"):
            logger.debug(f"Invalid file type: {file}... skipping")
            continue

        for step in steps:
            logger.title(title=step["task"].upper(), separator="#")

            module = load_task(step["task"])
            if module is None:
                continue

            if not call_task(module, step["task"], file, step.get("config", {})):
                # Later steps on this module would be working from something
                # already known to be broken.
                passed = False
                break

    return passed


def run_project_steps(files: list[Path], steps: list[dict]) -> bool:
    """Run the steps that act on the whole design, in order, stopping early.

    Order matters here in a way it does not for the per-file steps: there is no
    point synthesising a network that failed its own tests, and no point
    flashing a build that never happened.
    """
    for step in steps:
        logger.title(title=step["task"].upper(), separator="#")

        module = load_task(step["task"])
        if module is None:
            continue

        if not call_task(module, step["task"], files, step.get("config", {})):
            logger.failure(f"{step['task']} failed; stopping before the rest.")
            return False

    return True


def run_ci(files: list[Path], workflow: str | list[str]) -> bool:
    workflow_config = load_workflow(workflow)
    logger.debug(workflow_config)

    steps = workflow_config["steps"]
    file_steps = []
    project_steps = []
    for step in steps:
        module = load_task(step["task"])
        scope = getattr(module, "SCOPE", FILE_SCOPE) if module else FILE_SCOPE
        (project_steps if scope == PROJECT_SCOPE else file_steps).append(step)

    passed = run_file_steps(files, file_steps)

    if project_steps:
        if not passed:
            logger.failure(
                "Per-module steps failed; not running "
                f"{', '.join(step['task'] for step in project_steps)}."
            )
            return False
        passed = run_project_steps(files, project_steps)

    return passed


def main(args: Namespace) -> int:
    if args.workflow:
        logger.info(f"Running workflow: {args.workflow[0]}")
        passed = run_ci(files=[Path(f) for f in args.file], workflow=args.workflow[0])
    else:
        logger.info(f"Running task: {args.task}")
        passed = run_ci(files=[Path(f) for f in args.file], workflow=args.task)

    return 0 if passed else 1


if __name__ == '__main__':
    argparse = ArgumentParser()

    argparse.add_argument(
        "-w", "--workflow",
        type=str,
        required=False,
        nargs=1,
        help="The name of the workflow to execute, will always look at files inside pipelines.",
    )

    argparse.add_argument(
        "-f", "--file",
        type=str,
        required=False,
        default=["designs", "host", "training"],
        nargs="+",
        help="The files to execute the workflow on. Can be a directory and it will be processed recursively. Defaults to designs, host and training."
    )

    argparse.add_argument(
        "-t", "--task",
        nargs="+",
        help="Run specified task."
    )

    args = argparse.parse_args()

    logger.debug(args.__dict__)

    if args.workflow and args.task:
        logger.error("Cannot run workflow and task at the same time.")
        exit(1)

    raise SystemExit(main(args))
