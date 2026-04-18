from argparse import ArgumentParser, Namespace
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
        lint.lint(files, verbose=lint_config.get("verbose", False))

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

    args = argparse.parse_args()

    main(args)