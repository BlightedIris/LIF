"""Build a bitstream from the exported design.

Writes a Quartus project for the network the train step generated, then runs
the full compile through `quartus_sh`. Both halves are separable: the project
generator is tested (designs/networks/test/quartus/tb.py), the compile is not,
because Quartus is not something the test machine has.

Nothing here regenerates the RTL - it synthesises what was already exported and
already checked against the reference model, so the thing on the board is the
thing that was verified.
"""

import re
import subprocess
from pathlib import Path

from lib.logger import Logger
from logging import FAILURE

logger: Logger = Logger.getLogger(__name__)

SCOPE = "project"

DEFAULTS = {
    "cores": 1,
    "checkpoint": "build/model.pth",
    "export-dir": "build/rtl",
    "quartus-dir": "build/quartus",
    "project": "lif",
    # Device and pins. Leaving the pins unset writes them into the .qsf as
    # commented placeholders - see docs/quartus.md.
    "device": None,
    "clock-pin": None,
    "reset-pin": None,
    "clock-mhz": 50.0,
    # Generate the project but stop before compiling. Useful for checking the
    # project on a machine with no Quartus.
    "project-only": False,
    # YAML describing the network's shape. None uses the built-in default;
    # it has to agree with whatever trained the checkpoint.
    "network-config": None,
    "timeout": 7200,
}


def _report_problems(output: str) -> None:
    """Pull the errors out of a Quartus log, which is otherwise enormous."""
    problems = [
        line
        for line in output.splitlines()
        if re.match(r"\s*Error", line) or "Critical Warning" in line
    ]
    if problems:
        logger.section(
            header="Quartus reported",
            message="\n".join(problems[:40]),
            level=FAILURE,
        )


def entry(file, config: dict = DEFAULTS) -> bool:
    config = DEFAULTS | config

    import torch

    from designs.networks.network import build_network
    from designs.networks.quartus import CYCLONE_V_SX, Board, generate_project

    checkpoint = Path(config["checkpoint"])
    if not checkpoint.exists():
        logger.failure(
            f"No trained weights at {checkpoint}. The train step has to run first."
        )
        return False

    model = build_network(config["cores"], config["network-config"])
    model.load_state_dict(torch.load(checkpoint, map_location="cpu"))

    # Absolute, because the weight paths are baked into the generated RTL as
    # $readmemh arguments and Quartus runs from the project directory. A
    # relative export dir resolves against build/quartus rather than the repo
    # root, and Quartus makes that a hard error rather than a warning.
    export_dir = Path(config["export-dir"]).resolve()
    generated = model.to("cpu").generate_network(export_dir, "network")

    board = Board(
        name=config.get("board") or CYCLONE_V_SX.name,
        device=config["device"] or CYCLONE_V_SX.device,
        clock_mhz=config["clock-mhz"],
        clock_pin=config["clock-pin"],
        reset_pin=config["reset-pin"],
    )

    quartus_dir = Path(config["quartus-dir"])
    project = generate_project(generated, quartus_dir, board, config["project"])
    logger.info(f"Wrote {project.settings_file} for {board.device}")

    if config["project-only"]:
        logger.success("Project written; skipping the compile as asked.")
        return True

    if not board.clock_pin or not board.reset_pin:
        logger.failure(
            "The clock and reset pins are still placeholders, so the design "
            "has nothing to attach to. Set clock-pin and reset-pin in the "
            "pipeline config, or fill them into the .qsf by hand - "
            "docs/quartus.md explains where to find them."
        )
        return False

    command = ["quartus_sh", "--flow", "compile", config["project"]]
    logger.info(f"Running: {' '.join(command)} (this takes a while)")

    try:
        proc = subprocess.run(
            command,
            cwd=quartus_dir.as_posix(),
            capture_output=True,
            text=True,
            timeout=config["timeout"],
        )
    except FileNotFoundError:
        logger.failure(
            "quartus_sh not found. Quartus' bin directory has to be on PATH - "
            "see docs/quartus.md."
        )
        return False
    except subprocess.TimeoutExpired:
        logger.failure(f"Synthesis timed out after {config['timeout']}s")
        return False

    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        _report_problems(output)
        logger.failure(f"Synthesis failed ({proc.returncode})")
        return False

    bitstream = quartus_dir / "output_files" / f"{config['project']}.sof"
    if not bitstream.exists():
        logger.failure(f"Synthesis reported success but {bitstream} is not there.")
        return False

    logger.success(f"Built {bitstream}")
    return True
