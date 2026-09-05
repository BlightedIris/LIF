"""Put the bitstream on the board.

The last step, and the only one that touches hardware. It programs over the
same USB-Blaster the host program later sends images down, so if this works the
transport works.

This is a volatile load: the design is gone when the board is power cycled.
That is deliberate for a deploy pipeline you run repeatedly.
"""

import re
import subprocess
from pathlib import Path

from lib.logger import Logger

logger: Logger = Logger.getLogger(__name__)

SCOPE = "project"

DEFAULTS = {
    "quartus-dir": "build/quartus",
    "project": "lif",
    # Which device on the JTAG chain. A Cyclone V SoC board shows the FPGA and
    # the HPS as separate devices, so this is not always 1.
    "device-index": 1,
    "cable": None,
    "timeout": 300,
}


def _cables(timeout: int) -> list[str]:
    """Whatever jtagconfig can see, one line per cable."""
    try:
        proc = subprocess.run(
            ["jtagconfig"], capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError:
        logger.failure(
            "jtagconfig not found. Quartus' bin directory has to be on PATH - "
            "see docs/quartus.md."
        )
        return []
    except subprocess.TimeoutExpired:
        logger.failure(
            "jtagconfig hung. A stale daemon usually causes this; try "
            "`killall jtagd`."
        )
        return []

    if proc.returncode != 0:
        logger.failure((proc.stderr or proc.stdout).strip())
        return []

    # Lines look like "1) DE-SoC [1-3]" with the chain indented beneath.
    return [
        line.strip()
        for line in proc.stdout.splitlines()
        if re.match(r"^\d+\)", line.strip())
    ]


def entry(file, config: dict = DEFAULTS) -> bool:
    config = DEFAULTS | config

    bitstream = (
        Path(config["quartus-dir"]) / "output_files" / f"{config['project']}.sof"
    )
    if not bitstream.exists():
        logger.failure(
            f"No bitstream at {bitstream}. The synthesize step has to run first."
        )
        return False

    cables = _cables(config["timeout"])
    if not cables:
        logger.failure(
            "No JTAG cable found. Check the board is powered, the USB-Blaster "
            "is plugged in, and the udev rule is installed - see "
            "docs/quartus.md."
        )
        return False

    logger.info(f"Cables: {'; '.join(cables)}")

    command = ["quartus_pgm", "-m", "jtag"]
    if config["cable"]:
        command += ["-c", config["cable"]]
    command += ["-o", f"p;{bitstream.as_posix()}@{config['device-index']}"]

    logger.info(f"Running: {' '.join(command)}")

    try:
        proc = subprocess.run(
            command, capture_output=True, text=True, timeout=config["timeout"]
        )
    except FileNotFoundError:
        logger.failure("quartus_pgm not found; Quartus' bin directory is not on PATH.")
        return False
    except subprocess.TimeoutExpired:
        logger.failure(f"Programming timed out after {config['timeout']}s")
        return False

    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        logger.failure(output.strip() or f"quartus_pgm failed ({proc.returncode})")
        return False

    logger.success(f"Flashed {bitstream}")
    logger.info(
        "Send it an image with: uv run python -m host --mnist 0 --cores <n>"
    )
    return True
