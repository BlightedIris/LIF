from argparse import ArgumentParser, Namespace
from pathlib import Path
import yaml
import importlib

from logging import getLogger
from .utils import check_tooling
from .scripts.lint import linter, lint

logger = getLogger("CI")

def lint_step(files: list[Path], lint_config: dict | None):
    logger.info("Running Lint step")

    logger.info("Checking tooling...")
    try:
        check_tooling("verilator")
    except Exception as e:
        logger.error(f"Error occurred while checking tooling: {e}")
        return
    logger.info("Proceeding...")

    problems = lint(files,
                    config = linter() if lint_config is None else linter(**lint_config))
    return problems

def format_step(files: list[Path], format_config: dict, problems: list = []):
    logger.info("Running Formatting step")

    if format := format_config.get("style", None):
        module = importlib.import_module("format_styles." + format)
        logger.info(f"Running {format} style.")
        if not getattr(module,"TOOL"):
            logger.error("TOOL variable not defined. Can't check tool status...")
            return False
        else:
            logger.debug(f"TOOL: {module.TOOL}")
            check_tooling(module.TOOL)

        logger.debug(f"FLAGS: {module.FORMAT_FLAGS}")
    else:
        logger.error("No style provided. Skipping step...")
        return False


    if not getattr(module,"format"):
        logger.error("Formatting entry point not found. Skipping step...")
        return False

    for file in files:
        module.format(file.absolute(), format_config.get("in-place", False))

    # for file in files:
    # if format_config.get("fix-lint-warnings"):
    #     for file in problems:
    #         logger.info(f"Fixing lint warnings in {file['file']}")
    #         for warning in file['warnings']:
    #             logger.info(f"Fixing warning: {warning}")

    # if format_config.get("fix-lint-errors"):
    #     for file in problems:
    #         for problem in file['errors']:
    #             logger.error(f"{file['file']} {problem}")

def compile_step(files: list[Path], workflow_config: dict):
    logger.info("Running Compilation step")
        # Add compilation logic here

def test_step(files: list[Path], workflow_config: dict):
    if test_config := workflow_config["steps"].get("test", False):
        logger.info("Running Testing step")
        # Add testing logic here

def synthesize_step(files: list[Path], workflow_config: dict):
    if synthesize_config := workflow_config["steps"].get("synthesize", False):
        logger.info("Running Synthesis step")
        # Add synthesis logic here

def run_ci(workflow: str, files: list[Path]):
    p = Path(__file__).parent / Path(f"./pipelines/{workflow}.yaml")
    with open(p, "r") as f:
        workflow_config = yaml.safe_load(f)

    logger.debug(workflow_config)

    problems = []
    if 'lint' in workflow_config["steps"]:
        problems = lint_step(files=files,
                             lint_config=workflow_config['steps'].get("lint"))

    if 'format' in workflow_config["steps"]:
        format_step(files=files,
                    format_config=workflow_config['steps'].get("format"),
                    problems=problems)

        # lint_step(files=files,
        #                      lint_config=workflow_config['steps'].get("lint"))

    # if compiler_config := workflow_config["steps"].get("compile", False):
    #     compile_step(files=files, workflow_config=compiler_config)

    # if workflow_config["steps"].get("test", False):
    #     test_step(files=files, workflow_config=workflow_config)

    # if workflow_config["steps"].get("synthesize", False):
    #     synthesize_step(files=files, workflow_config=workflow_config)

def main(args: Namespace):
    if args.workflow:
        logger.info(f"Running workflow: {args.workflow[0]}")
        run_ci(files=[Path(f) for f in args.file], workflow=args.workflow[0])

    else:
        if args.lint:
            lint_step(files=[Path(f) for f in args.file], lint_config={})

        if args.format:
            format_step(files=[Path(f) for f in args.file], format_config={}, problems=[])

        if args.compile:
            compile_step(files=[Path(f) for f in args.file], workflow_config={})

        if args.test:
            test_step(files=[Path(f) for f in args.file], workflow_config={})

        if args.synthesize:
            synthesize_step(files=[Path(f) for f in args.file], workflow_config={})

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

    print(args.__dict__)

    if args.workflow and len([v for v in args.__dict__.values() if v])>2:  # 2 because -w and -f are always present
        print("Cannot run workflow with individual steps")
        exit(1)

    main(args)