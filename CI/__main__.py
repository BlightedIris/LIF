from argparse import ArgumentParser, Namespace
from operator import add
from pathlib import Path
import yaml
from logging import getLogger
from .utils import check_tooling
from .scripts import lint

logger = getLogger("CI")

ci_set = set(["Lint", "Compile", "Test", "Synthesize"])

def run_ci(workflow: str, files: list[Path]):
    p = Path(__file__).parent / Path(f"./pipelines/{workflow}.yaml")
    with open(p, "r") as f:
        workflow_config = yaml.safe_load(f)

    logger.debug(workflow_config)

    if lint_config := workflow_config["steps"].get("lint", False):
        logger.info("Running Lint step")
        logger.info("Checking tooling:")
        try:
            check_tooling("verilator")
        except Exception as e:
            logger.error(f"Error occurred while checking tooling: {e}")
            return
        logger.info("Proceeding...")
        problems = lint.lint(files, verbose=lint_config.get("verbose", False))

        # for file in problems:
        #     for problem in file:
        #         for line in problem.splitlines():
        #             logger.warning(line)

    if format_config := workflow_config["steps"].get("format", False):
        logger.info("Running Formatting step")
        # Add formatting logic here

    if compile_config := workflow_config["steps"].get("compile", False):
        logger.info("Running Compilation step")
        # Add compilation logic here

    if test_config := workflow_config["steps"].get("test", False):
        logger.info("Running Testing step")
        # Add testing logic here

    if synthesize_config := workflow_config["steps"].get("synthesize", False):
        logger.info("Running Synthesis step")
        # Add synthesis logic here


def main(args: Namespace):
    logger.info(f"Running workflow: {args.workflow[0]}")
    run_ci(files=[Path(f) for f in args.file], workflow=args.workflow[0])

if __name__ == '__main__':
    argparse = ArgumentParser()

    argparse.add_argument(
        "-w", "--workflow",
        type=str,
        required=True,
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
        "-l", "--lint",
        action="store_true",
        help="Run linting step."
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

    args = argparse.parse_args()

    if (args.workflow and (args.lint or args.format or args.compile or args.test or args.synthesize)):
        print("Cannot run workflow with individual steps")
        exit(1)

    main(args)