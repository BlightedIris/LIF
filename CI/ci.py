from argparse import ArgumentParser
from pathlib import Path
import yaml
argparse = ArgumentParser()

argparse.add_argument(
    "-w", "--workflow",
    type=str,
    required=True,
    nargs=1,
    help="The name of the workflow to execute, will always look at files inside pipelines.",
)

def run_ci(workflow: str):
    with open(Path(f"pipelines/{workflow}.yaml"), "r") as f:
        workflow_config = yaml.safe_load(f)

    