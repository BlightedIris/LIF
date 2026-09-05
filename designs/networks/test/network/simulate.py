"""Build and run a generated network under verilator.

Lives next to the test bench rather than in designs/ because it is test
scaffolding, not part of the design: it takes what Network.generate_network
handed back, verilates it together with harness.cpp, and gives the spikes back
as plain integers.
"""

import shutil
import subprocess
from pathlib import Path

HARNESS = Path(__file__).parent / "harness.cpp"

VERILATOR_ARGS = [
    "--cc",
    "--exe",
    "--build",
    "-j",
    "0",
    "-Wno-fatal",
    # The hand written submodules are linted on their own; a network build
    # would otherwise drown in their width warnings repeated per instance.
    "-Wno-WIDTHEXPAND",
    "-Wno-WIDTHTRUNC",
    "-Wno-PINCONNECTEMPTY",
]


class SimulationFailed(Exception):
    def __init__(self, stage: str, output: str) -> None:
        super().__init__(f"{stage} failed:\n{output}")
        self.stage = stage
        self.output = output


def available() -> bool:
    return shutil.which("verilator") is not None


def build(generated, build_dir: Path, timeout: int = 900) -> Path:
    """Verilate the generated network into a runnable executable."""
    build_dir = Path(build_dir)
    cmd = ["verilator", *VERILATOR_ARGS]
    for directory in generated.include_dirs:
        cmd += ["-y", Path(directory).as_posix()]
    cmd += ["--top-module", generated.network.stem]
    cmd += ["-Mdir", build_dir.as_posix()]
    # harness.cpp includes the generated header by bare name, so the build
    # directory has to be on the compiler's include path.
    cmd += ["-CFLAGS", f"-I{build_dir.as_posix()}"]
    cmd += [generated.network.as_posix()]
    # The generated layer modules are passed explicitly rather than left to the
    # library search, so their file names never have to match their module
    # names for the build to work.
    cmd += [Path(path).as_posix() for path in generated.layers]
    cmd += [HARNESS.as_posix()]

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise SimulationFailed("build", proc.stderr or proc.stdout)

    return build_dir / f"V{generated.network.stem}"


def run(
    executable: Path,
    image_words: list[int],
    timesteps: int,
    address_width: int,
    workdir: Path,
    timeout: int = 900,
) -> list[list[int]]:
    """Run one image for `timesteps` steps, returning spikes per timestep."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    image_file = workdir / "image.hex"
    digits = -(-address_width // 4)
    image_file.write_text(
        "".join(format(word, f"0{digits}x") + "\n" for word in image_words)
    )

    proc = subprocess.run(
        [
            Path(executable).as_posix(),
            f"+image={image_file.as_posix()}",
            f"+timesteps={timesteps}",
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise SimulationFailed("run", output)

    history = []
    for line in proc.stdout.splitlines():
        if line.startswith("SPIKES "):
            # Arbitrary length hex, because a hidden layer's output is far
            # wider than the 64 bits an output layer needs.
            history.append(int(line.split()[2], 16))
    return history


def to_bits(value: int, width: int) -> list[int]:
    """Spread a spike word into one entry per neuron, neuron 0 first."""
    return [(value >> bit) & 1 for bit in range(width)]
