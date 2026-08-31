import inspect
from argparse import ArgumentParser, Namespace
from pathlib import Path
import yaml
import importlib
import traceback
from lib.logger import Logger
from logging import ERROR

logger = Logger.getLogger("CI")

VALID_FILE_TYPES = [".sv", ".v", ".py"]
# "test" is skipped so test benches aren't picked up as modules themselves.
SKIP_DIRS = ["cpp", "obj_dir", "__pycache__", "modules", "test"]

def run_ci(files: list[Path], workflow: str | list[str]):
    for file in files:
        if file.is_dir() and file.name in SKIP_DIRS:
            continue

        if not file.is_dir() and (file.suffix not in VALID_FILE_TYPES or file.name.startswith("__")):
            logger.debug(f"Invalid file type: {file}... skipping")
            continue

        if Path(file).is_dir():
            run_ci(list(Path(file).iterdir()), workflow=workflow)
        else:
            if isinstance(workflow, str):
                p = Path(__file__).parent / Path(f"./pipelines/{workflow}.yaml")
                with open(p, "r") as f:
                    workflow_config = yaml.safe_load(f)
            elif isinstance(workflow, list):
                workflow_config = {"steps" : [{"task" : step, "config" : {}} for step in workflow]}

            logger.debug(workflow_config)

            for step in workflow_config["steps"]:
                logger.title(title=step['task'].upper() , separator="#")

                try:
                    module = importlib.import_module(f"CI.tasks.{step['task']}")
                except ModuleNotFoundError:
                    logger.error(f"Module {step['task']} not found. Skipping...")
                    continue

                try:
                    function = getattr(module, "entry")
                except AttributeError:
                    logger.error(f"{step['task']}: Entry function not found. Skipping...")
                    continue

                try:
                    result = function(file=file, config=step.get('config', {}))
                    if not result:
                        break

                except TypeError:
                    logger.error("Bad argument given to function:")
                    logger.error(f"FUNCTION SIGNATURE: {inspect.signature(function)}")
                    logger.error(f"STEP DATA: {step}")
                    continue

                except Exception as e:
                    logger.section(header="Unhandled exception",
                                message=traceback.format_exc(),
                                level=ERROR)
                    continue

def main(args: Namespace):
    if args.workflow:
        logger.info(f"Running workflow: {args.workflow[0]}")
        run_ci(files=[Path(f) for f in args.file], workflow=args.workflow[0])
    else:
        logger.info(f"Running task: {args.task}", )
        run_ci(files=[Path(f) for f in args.file], workflow=args.task)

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
        default=["designs", "host"],
        nargs="+",
        help="The files to execute the workflow on. Can be a directory and it will be processed recursively. Defaults to designs and host."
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

    main(args)