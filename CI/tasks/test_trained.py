"""Check the trained network before anything is built from it.

Two questions, in the order that matters:

1. Does the exported design still compute what the software says it should?
   The generated RTL is simulated on a real MNIST digit and held to the integer
   reference model, exactly as designs/networks/test/network/tb.py does. This
   is a hard failure: a mismatch means the export is wrong, not that training
   went badly.

2. Is it any good? Accuracy on the MNIST test set, measured after quantisation
   because that is the model that gets synthesised. This one has a threshold
   you can set, and defaults to only failing if the network is at chance -
   catching "training collapsed" rather than grading it.
"""

import sys
from pathlib import Path

from lib.logger import Logger

logger: Logger = Logger.getLogger(__name__)

SCOPE = "project"

DEFAULTS = {
    "timesteps": 8,
    "cores": 1,
    "export-dir": "build/rtl",
    "checkpoint": "build/model.pth",
    # Fail below this. 0.15 is a little above the 10% you get from guessing,
    # so it catches a collapse without pretending to be a quality bar.
    "min-accuracy": 0.15,
    # How much of the test set to measure. None means all of it.
    "max-batches": 8,
    # Simulating the generated design needs verilator; without it the
    # equivalence check cannot run.
    "require-simulation": True,
    "digit": 0,
}

REPO = Path(__file__).resolve().parents[2]


def _check_accuracy(model, config: dict) -> bool:
    from training.training_loop import evaluate

    metrics = evaluate(
        model,
        steps=config["timesteps"],
        max_batches=config["max-batches"],
    )
    logger.info(f"Trained network on the test set: {metrics}")

    if metrics.accuracy < config["min-accuracy"]:
        logger.failure(
            f"Accuracy {metrics.accuracy * 100:.1f}% is below the "
            f"{config['min-accuracy'] * 100:.1f}% floor - training collapsed "
            "rather than merely doing badly."
        )
        return False
    return True


def _check_matches_hardware(model, config: dict) -> bool:
    """Simulate the generated design and hold it to the reference model."""
    bench = REPO / "designs" / "networks" / "test" / "network"
    sys.path.insert(0, bench.as_posix())

    import mnist
    import simulate

    if not simulate.available():
        message = "verilator is not installed, so the design cannot be simulated"
        if config["require-simulation"]:
            logger.failure(message)
            return False
        logger.warning(f"{message}. Skipping the equivalence check...")
        return True

    try:
        pixels, label = mnist.load(config["digit"])
    except mnist.Unavailable as error:
        logger.failure(f"No MNIST to check against: {error}")
        return False

    export_dir = Path(config["export-dir"])
    generated = model.generate_network(export_dir, "network")

    logger.info("Building the generated design...")
    executable = simulate.build(generated, export_dir / "build")

    words = model.input_layer.encode_image(pixels)
    spikes = simulate.run(
        executable,
        words,
        config["timesteps"],
        generated.address_width,
        export_dir / "run",
    )

    hardware = [
        simulate.to_bits(word, generated.output_neurons) for word in spikes
    ]
    reference = model.reference_run(pixels, config["timesteps"])

    if hardware != reference:
        logger.failure(
            "The generated design does not agree with the reference model.\n"
            f"hardware : {hardware}\nreference: {reference}"
        )
        return False

    from designs.networks.network import Network

    logger.success(
        f"Hardware matches the reference model; both say "
        f"{Network.classify(hardware)} for a digit labelled {label}."
    )
    return True


def entry(file, config: dict = DEFAULTS) -> bool:
    config = DEFAULTS | config

    import torch

    from designs.networks.network import Network

    checkpoint = Path(config["checkpoint"])
    if not checkpoint.exists():
        logger.failure(
            f"No trained weights at {checkpoint}. The train step has to run first."
        )
        return False

    model = Network(core_counts=config["cores"])
    model.load_state_dict(torch.load(checkpoint, map_location="cpu"))
    model = model.to("cpu").eval()

    # Equivalence first: if the export is wrong, the accuracy number is
    # measuring something that will not be what gets built.
    if not _check_matches_hardware(model, config):
        return False

    return _check_accuracy(model, config)
