import inspect
from argparse import ArgumentParser, Namespace
from pathlib import Path
import yaml
import importlib
import traceback

from logging import getLogger


logger = getLogger("CI")

def run_ci(files: list[Path], workflow: str | list[str]):
    if isinstance(workflow, str):
        p = Path(__file__).parent / Path(f"./pipelines/{workflow}.yaml")
        with open(p, "r") as f:
            workflow_config = yaml.safe_load(f)
    elif isinstance(workflow, list):
        workflow_config = {"steps" : [{"task" : step, "config" : {}} for step in workflow]}

    logger.debug(workflow_config)

    for step in workflow_config["steps"]:
        section = int(50 - len(step['task']) / 2) * "-"
        header = section + f" {step['task'].upper()} " + section
        logger.info(header)
        logger.debug(f"STEP: {step}")

        try:
            module = importlib.import_module(f".tasks.{step["task"]}", "CI")
        except ModuleNotFoundError:
            logger.error(f"Module {step['task']} not found. Skipping...")
            continue

        try:
            function = getattr(module, "entry")
        except AttributeError:
            logger.error(f"{step['task']}: Entry function not found. Skipping...")
            continue

        try:
            function(files=files, config=step.get('config', {}))
        except TypeError:
            logger.error("Bad argument given to function:")
            logger.error("FUNCTION SIGNATURE: %s", inspect.signature(function))
            logger.error("STEP DATA: %s", step)
            continue
        except Exception as e:
            logger.error("")
            logger.error("------- An exception occurred when running this step: -------")
            logger.error(e)
            for line in traceback.format_exc().splitlines():
                logger.error(line)
            logger.error("")
            continue

def main(args: Namespace):
    if args.workflow:
        logger.info(f"Running workflow: {args.workflow[0]}")
        run_ci(files=[Path(f) for f in args.file], workflow=args.workflow[0])
    else:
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
        help="The files to execute the workflow on."
    )

    argparse.add_argument(
        "-t", "--task",
        nargs="+",
        help="Run specified task."
    )

    args = argparse.parse_args()

    print(args.__dict__)

    if args.workflow and args.task:
        print("Cannot run workflow and task at the same time.")
        exit(1)

    main(args)