"""Train the network and export it to RTL.

A project scope task: it acts on the design as a whole rather than on one
module, so the runner calls it once after every per-module step has passed.

Everything it does lives in training/training_loop.py - this is only the CI
face of it, so the pipeline and a person at a terminal run the same code.
"""

from pathlib import Path

from lib.logger import Logger

logger: Logger = Logger.getLogger(__name__)

SCOPE = "project"

DEFAULTS = {
    "epochs": 5,
    "timesteps": 15,
    "batch-size": 64,
    "learning-rate": 1e-3,
    "cores": 1,
    "loss": "rate",
    "encoding": "rate",
    "scaling-factor": 24,
    "seed": 1,
    # Where the generated design and the trained weights land. The later
    # deploy steps read both back out of here.
    "export-dir": "build/rtl",
    "checkpoint": "build/model.pth",
    # Cut each epoch short. Useful for proving the pipeline runs end to end
    # without waiting for a real training run.
    "max-batches": None,
}


def entry(file, config: dict = DEFAULTS) -> bool:
    config = DEFAULTS | config

    import torch

    from training.training_loop import export, train

    export_dir = Path(config["export-dir"])
    checkpoint = Path(config["checkpoint"]) if config["checkpoint"] else None

    logger.info(
        f"Training {config['epochs']} epoch(s) over {config['timesteps']} timestep(s), "
        f"{config['cores']} core(s) per layer"
    )

    model = train(
        n_epochs=config["epochs"],
        T=config["timesteps"],
        batch_size=config["batch-size"],
        learning_rate=config["learning-rate"],
        scaling_factor=config["scaling-factor"],
        core_counts=config["cores"],
        encoding=config["encoding"],
        loss=config["loss"],
        max_batches=config["max-batches"],
        seed=config["seed"],
    ).to("cpu")

    if checkpoint:
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), checkpoint)
        logger.info(f"Saved {checkpoint}")

    generated = export(model, export_dir=export_dir, network_name="network")
    logger.success(f"Exported {generated.network}")
    return True
