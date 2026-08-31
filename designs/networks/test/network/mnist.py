"""Get a real MNIST digit for the network tests.

The dataset lives in `data/` (gitignored) and is fetched on demand the same way
training/training_loop.py fetches it. Tests call `load()` and skip themselves
if it is not there and cannot be downloaded, so a machine with no dataset and
no network still runs everything else.
"""

from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "data"

# One MNIST image, flattened.
PIXELS = 28 * 28


class Unavailable(Exception):
    """No MNIST to test against, and none to be had."""


@lru_cache(maxsize=2)
def _dataset(train: bool):
    try:
        from torchvision import datasets
    except ImportError as error:  # pragma: no cover - depends on the machine
        raise Unavailable(f"torchvision is not installed: {error}") from error

    try:
        # Only reaches the network when the files are not already in data/.
        return datasets.MNIST(root=ROOT.as_posix(), train=train, download=True)
    except Exception as error:  # pragma: no cover - depends on the machine
        raise Unavailable(
            f"MNIST is not in {ROOT} and could not be downloaded: {error}"
        ) from error


def load(index: int = 0, train: bool = False) -> tuple[list[int], int]:
    """One digit as a flat list of 784 pixels, plus its label."""
    image, label = _dataset(train)[index]
    pixels = [int(value) for value in image.convert("L").tobytes()]
    if len(pixels) != PIXELS:
        raise Unavailable(f"expected {PIXELS} pixels, got {len(pixels)}")
    return pixels, int(label)


def digits(count: int, train: bool = False) -> list[tuple[list[int], int]]:
    """The first `count` digits of the test set."""
    return [load(index, train) for index in range(count)]
