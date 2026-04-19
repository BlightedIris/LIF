import inspect
from argparse import ArgumentParser, Namespace
from pathlib import Path
import yaml
import importlib
import traceback
from lib.logger import Logger
from logging import ERROR

logger = Logger.getLogger("CI")

VALID_FILE_TYPES = [".sv", ".v"]

def run_ci(files: list[Path], workflow: str | list[str]):
    for file in files:
        if not file.is_dir() and (file.suffix not in VALID_FILE_TYPES):
            logger.warning("Invalid file type... skipping")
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
        required=True,
        nargs="+",
        help="The files to execute the workflow on. Can be a directory and it will be processed recursively."
    )

    argparse.add_argument(
        "-t", "--task",
        nargs="+",
        help="Run specified task."
    )

    argparse.add_argument(
        "-l", "--lint",
        action="store_true",
        help="Run linting step."
    )

    argparse.add_argument(
        "-fx", "--fix-lint",
        action="store_true",
        help="Fix linting errors."
    )

    argparse.add_argument(
        "-fm", "--format",
        action="store_true",
        help="Run formatting step."
    )

    argparse.add_argument(
        "-c", "--compile",
        action="store_true",
        help="Run compilation step."
    )

    argparse.add_argument(
        "-t", "--test",
        action="store_true",
        help="Run testing step."
    )

    argparse.add_argument(
        "-s", "--synthesize",
        action="store_true",
        help="Run synthesis step."
    )

    argparse.add_argument(
        "-ts", "--tasks",
        type=str,
        nargs="+",
        help="Custom tasks to run."
    )

    args = argparse.parse_args()

    logger.debug(args.__dict__)

    if args.workflow and args.task:
        logger.error("Cannot run workflow and task at the same time.")
        exit(1)

    main(args)