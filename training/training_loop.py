"""Train the spiking network on MNIST and export it to RTL.

The training side is the source of truth: the hardware is a model of what the
software does, so anything that changes how a neuron behaves changes here
first and the RTL follows. Two consequences run through this file:

- The network is read out by **counting spikes** over the window, which is what
  Network.classify and the host program both do, so that is what the loss
  optimises. Training against something else - first spike time, membrane
  voltage - optimises a readout nobody uses.
- The input is **rate encoded**, because that is the only thing the input layer
  can do. Latency encoding is kept for experiments but weights trained under it
  will not transfer.

    uv run python training/training_loop.py --epochs 3 --cores 2 --save model.pth
    uv run python training/training_loop.py --load model.pth --cores 5 --export-dir build
    uv run python training/training_loop.py --config training/config.yaml

Settings can come from a YAML file instead of the command line. The order of
precedence is command line, then the config file, then the defaults here, so a
config can be kept under version control and one-off runs can still override a
single value without editing it.
"""

from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from designs import Network, build_network
from lib.config import ConfigError, load_config

DATA_ROOT = "./data"

# Settings that name a file or directory. YAML has no path type and argparse
# only applies `type=` to strings it took off the command line, so anything
# arriving from a config file has to be converted explicitly.
PATH_SETTINGS = {"export_dir", "save", "load"}

# Sparsity of the connection masks, and the pruning thresholds that go with
# them. Kept here rather than in the model so an experiment can change them
# without editing the design.
SPARSITY = 0.05
PRUNE_WEIGHT_THRESHOLD = 0.1
PRUNE_BIAS_THRESHOLD = 0.1


def default_device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


# ----------------------------------------------------------------------
# losses
# ----------------------------------------------------------------------
def rate_loss(spikes: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Cross entropy over spike counts. This is the one to use.

    `spikes` is [T, batch, classes]. Summing over time gives each class a
    count, and those counts are used directly as logits. It is the standard
    way to train a rate coded SNN, and it optimises exactly the quantity the
    readout looks at: the class that fires most wins.

    Gradients reach the weights through the surrogate in Neuron.forward - the
    sum itself is differentiable, so every spike in the window contributes,
    not just the first.
    """
    counts = spikes.sum(dim=0)
    return F.cross_entropy(counts, targets)


def ce_rate_loss(spikes: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Cross entropy applied at every timestep and averaged.

    The other common convention. It pushes the correct class to fire at every
    step rather than merely more often over the window, which trains faster but
    encourages a network that spikes constantly. Offered as an alternative
    because which is better depends on how sparse you want the result.
    """
    steps = spikes.shape[0]
    return sum(F.cross_entropy(spikes[t], targets) for t in range(steps)) / steps


def first_spike_loss(spikes: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Cross entropy over how early each class fired.

    Only meaningful with latency encoding, where the answer is meant to be in
    the timing rather than the count. The hardware reads counts, so this is
    kept for comparison and not for anything that will be exported.
    """
    steps = spikes.shape[0]

    # Score each class by how early its first spike was: a spike at t=0 scores
    # `steps`, one at the end scores 1, silence scores 0. cumsum - spikes is
    # the number of spikes strictly before t, so == 0 marks the first one.
    cumulative = spikes.cumsum(dim=0)
    first_only = spikes * ((cumulative - spikes) < 0.5).float().detach()
    time = torch.arange(steps, device=spikes.device).float().view(steps, 1, 1)
    scores = (first_only * (steps - time)).sum(dim=0)

    return F.cross_entropy(scores, targets)


LOSSES = {
    "rate": rate_loss,
    "ce-rate": ce_rate_loss,
    "first-spike": first_spike_loss,
}


# ----------------------------------------------------------------------
# encoding and readout
# ----------------------------------------------------------------------
def encode(model: Network, images: torch.Tensor, steps: int, encoding: str = "rate"):
    """Turn a batch of images into per-timestep input spikes.

    "rate" is what the hardware does: the input layer accumulates each pixel
    until it crosses the brightest value the format can hold, so a bright pixel
    fires every step and a dim one rarely. It is run through the input layer
    itself rather than reimplemented, so the two cannot drift.
    """
    input_layer = model.layers[0]

    if encoding == "latency":
        return input_layer.latency_encode(images, steps)

    pixels = images * input_layer.threshold
    state = torch.zeros_like(pixels)
    frames = []
    for _ in range(steps):
        spikes, state = input_layer(pixels, state)
        frames.append(spikes)
    return torch.stack(frames)


def predict(spikes: torch.Tensor) -> torch.Tensor:
    """Most spikes wins, ties broken towards whichever fired first.

    The same rule as Network.classify and host/network.py, so the number this
    reports is the number the board will agree with.
    """
    steps = spikes.shape[0]
    counts = spikes.sum(dim=0)

    # Rank ties by first spike time: earlier is better, silence is worst.
    fired = spikes > 0
    first = torch.where(
        fired.any(dim=0),
        fired.float().argmax(dim=0).float(),
        torch.full_like(counts, float(steps)),
    )
    return (counts - first / (steps + 1)).argmax(dim=1)


def run_batch(model: Network, images: torch.Tensor, steps: int, encoding: str):
    """One forward pass over the whole window, returning [T, batch, classes]."""
    # prev_spikes is per-batch recurrent state; carrying it across batches
    # would leak one batch's activity into the next.
    model.clear_spikes()

    input_spikes = encode(model, images, steps, encoding)
    sizes = [layer.interface.neuron_count for layer in model.layers[1:]]
    states = [
        torch.zeros(images.shape[0], size, device=images.device) for size in sizes
    ]

    outputs = []
    for step in range(steps):
        spikes, states = model(input_spikes[step], states)
        outputs.append(spikes)
    return torch.stack(outputs)


# ----------------------------------------------------------------------
# quantisation
# ----------------------------------------------------------------------
def quantise(model: Network, scaling_factor: int) -> Network:
    """Round the trained floats into the integer fields the hardware holds.

    Weights, biases, gates and thresholds all live on the same scale as the
    membrane potential, so they take the scaling factor. decay and
    refractory_power do not: they are shift amounts, and decay_calc.sv computes
    `seed - ((seed - gate) >> decay)`. Multiplying a shift by 24 would ask the
    hardware to shift a 24 bit potential clean off the end, which is the same
    as no decay at all.

    Weights and biases are signed on the way out (two's complement in the same
    field), so nothing is lost by being negative - see HiddenLayer.clamp_signed.
    """
    with torch.no_grad():
        for layer in model.layers:
            # The input layer has none of these: it accumulates its own pixel
            # and has no weights, leak or gate to round.
            if layer.linear is None:
                continue

            layer.linear.weights.data = (layer.linear.weights * scaling_factor).round()
            layer.linear.biases.data = (layer.linear.biases * scaling_factor).round()
            layer.neuron.gate.data = (layer.neuron.gate * scaling_factor).round()
            layer.neuron.threshold.data = (
                layer.neuron.threshold * scaling_factor
            ).round()
            layer.neuron.decay.data = layer.neuron.decay.round().clamp(min=0)
            layer.neuron.refractory_power.data = (
                layer.neuron.refractory_power.round().clamp(min=0)
            )
            if hasattr(layer, "inhib"):
                layer.inhib.data = (layer.inhib * scaling_factor).round()
    return model


# ----------------------------------------------------------------------
# training
# ----------------------------------------------------------------------
@dataclass
class Metrics:
    loss: float
    accuracy: float
    batches: int

    def __str__(self) -> str:
        return f"loss {self.loss:.4f} | acc {self.accuracy * 100:.1f}%"


def dataset(train: bool):
    return datasets.MNIST(
        root=DATA_ROOT,
        train=train,
        download=True,
        transform=transforms.Compose(
            [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
        ),
    )


def evaluate(
    model: Network,
    steps: int = 8,
    device: str | None = None,
    encoding: str = "rate",
    batch_size: int = 256,
    max_batches: int | None = None,
    loss_fn=rate_loss,
) -> Metrics:
    """Accuracy and loss on the test set, using the same readout as the board."""
    device = device or default_device()
    loader = DataLoader(dataset(train=False), batch_size=batch_size)
    model = model.to(device).eval()

    total_loss = 0.0
    correct = 0
    seen = 0
    batches = 0

    with torch.no_grad():
        for index, (images, targets) in enumerate(loader):
            images, targets = images.to(device), targets.to(device)
            spikes = run_batch(model, images, steps, encoding)

            total_loss += loss_fn(spikes, targets).item()
            correct += (predict(spikes) == targets).sum().item()
            seen += targets.size(0)
            batches += 1

            if max_batches is not None and batches >= max_batches:
                break

    return Metrics(total_loss / max(batches, 1), correct / max(seen, 1), batches)


def train(
    n_epochs: int = 1,
    T: int = 8,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    device: str | None = None,
    scaling_factor: int = 24,
    core_counts=1,
    encoding: str = "rate",
    loss: str = "rate",
    max_batches: int | None = None,
    seed: int | None = None,
    log_every: int = 100,
    network_config: Path | None = None,
) -> Network:
    device = device or default_device()
    if seed is not None:
        torch.manual_seed(seed)

    loader = DataLoader(dataset(train=True), batch_size=batch_size, shuffle=True)
    loss_fn = LOSSES[loss]

    # core_counts is handed straight to the layers: it decides how many
    # computation cores each is generated with and nothing about the maths, so
    # a model can be retrained or re-exported at any width.
    model: Network = build_network(core_counts, network_config).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)

    print(f"device {device} | loss {loss} | encoding {encoding} | T {T}")

    for epoch in range(n_epochs):
        model.train()
        total_loss = 0.0
        correct = 0
        seen = 0
        batches = 0

        for index, (images, targets) in enumerate(loader):
            images, targets = images.to(device), targets.to(device)

            spikes = run_batch(model, images, T, encoding)
            batch_loss = loss_fn(spikes, targets)

            optimizer.zero_grad()
            batch_loss.backward()
            optimizer.step()

            total_loss += batch_loss.item()
            correct += (predict(spikes) == targets).sum().item()
            seen += targets.size(0)
            batches += 1

            if index % log_every == 0:
                print(
                    f"Epoch {epoch + 1} | batch {index}/{len(loader)} "
                    f"| loss {batch_loss.item():.4f} "
                    f"| acc {100 * correct / seen:.1f}%"
                )

            if max_batches is not None and batches >= max_batches:
                break

        # Averaged over what actually ran, which is not len(loader) when the
        # epoch was cut short.
        print(
            f"Epoch {epoch + 1} complete | "
            f"{Metrics(total_loss / max(batches, 1), correct / max(seen, 1), batches)}"
        )

    return quantise(model, scaling_factor)


# ----------------------------------------------------------------------
# export
# ----------------------------------------------------------------------
def export(model: Network, export_dir: Path, network_name: str = "network", core_counts=None):
    """Generate the design and report what a host needs to drive it."""
    if core_counts is not None:
        model.set_core_counts(core_counts)

    generated = model.generate_network(export_dir=export_dir, network_name=network_name)

    print(f"Wrote {generated.network}")
    print(f"  cores per layer : {generated.core_counts}")
    print(f"  layer modules   : {len(generated.layers)}")
    print(f"  weight files    : {[len(files) for files in generated.weights]}")
    print(
        "  image refresh   : "
        f"{generated.image_words} words of {generated.address_width} bits"
    )
    return generated


def main(argv=None) -> int:
    from argparse import ArgumentParser

    # --config has to be read before anything else, because its values become
    # the defaults the rest of the arguments are parsed against. That is what
    # makes the command line win over the file without having to know which
    # flags were actually typed.
    pre = ArgumentParser(add_help=False)
    pre.add_argument("--config", type=Path, default=None,
                     help="YAML file of settings. The command line overrides it; "
                          "see training/config.yaml.")
    pre_args, _ = pre.parse_known_args(argv)

    parser = ArgumentParser(
        parents=[pre],
        description="Train an SNN on MNIST and export it to RTL.",
    )
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--timesteps", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--device", type=str, default=None,
                        help="Defaults to cuda when there is one.")
    parser.add_argument("--loss", choices=sorted(LOSSES), default="rate",
                        help="rate counts spikes, which is how the network is "
                             "read out; the others are for comparison.")
    parser.add_argument("--encoding", choices=["rate", "latency"], default="rate",
                        help="rate matches the generated hardware; latency does not.")
    parser.add_argument("--scaling-factor", type=int, default=24,
                        help="What the trained floats are multiplied by before "
                             "rounding into the hardware's integer fields.")
    parser.add_argument("--cores", type=int, nargs="+", default=[1],
                        help="Computation cores per layer. One value applies to "
                             "every layer; give one per layer to vary them.")
    parser.add_argument("--export-dir", type=Path,
                        default=Path(__file__).parent / "generated")
    parser.add_argument("--skip-test", action="store_true")
    parser.add_argument("--max-batches", type=int, default=None,
                        help="Stop each epoch early, for smoke testing the "
                             "train -> quantise -> export path.")
    parser.add_argument("--save", type=Path, default=None,
                        help="Write the trained weights here, so the design can "
                             "be re-exported at another core count without "
                             "training again.")
    parser.add_argument("--load", type=Path, default=None,
                        help="Skip training and export these weights instead.")
    parser.add_argument("--network-config", type=Path, default=None,
                        help="YAML describing the network's shape. Defaults to "
                             "the built-in one; see designs/networks/config.yaml.")

    if pre_args.config:
        # Parsing an empty command line gives every setting and its default,
        # which is exactly the set a config file is allowed to name.
        known = vars(parser.parse_args([]))
        known.pop("config", None)
        try:
            parser.set_defaults(
                **load_config(pre_args.config, known=known, paths=PATH_SETTINGS)
            )
        except ConfigError as error:
            parser.error(str(error))

    args = parser.parse_args(argv)

    # --cores takes a list, but a config file naturally writes `cores: 2`.
    cores = args.cores
    if isinstance(cores, (list, tuple)):
        cores = cores[0] if len(cores) == 1 else list(cores)
    device = args.device or default_device()

    if args.load:
        model = build_network(cores, args.network_config)
        model.load_state_dict(torch.load(args.load, map_location="cpu"))
        print(f"Loaded {args.load}")
    else:
        model = train(
            n_epochs=args.epochs,
            T=args.timesteps,
            batch_size=args.batch_size,
            learning_rate=args.learning_rate,
            device=device,
            scaling_factor=args.scaling_factor,
            core_counts=cores,
            encoding=args.encoding,
            loss=args.loss,
            max_batches=args.max_batches,
            seed=args.seed,
            network_config=args.network_config,
        )

    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), args.save)
        print(f"Saved {args.save}")

    if not args.skip_test:
        # Measured after quantisation, because that is the model that gets
        # built. The number before rounding is not the number you will see.
        metrics = evaluate(
            model,
            steps=args.timesteps,
            device=device,
            encoding=args.encoding,
            max_batches=args.max_batches,
        )
        print(f"Test (quantised) | {metrics}")

    model = model.to("cpu")
    export(model, export_dir=args.export_dir, network_name="network")

    # End to end check on the exported weights: run one real digit through the
    # integer reference the RTL is held to. A mismatch against the label is a
    # training problem; an exception here is an export problem.
    digit, label = datasets.MNIST(root=DATA_ROOT, train=False, download=True)[0]
    pixels = [int(value) for value in digit.convert("L").tobytes()]
    history = model.reference_run(pixels, args.timesteps)
    print(f"  reference run   : predicted {Network.classify(history)}, label {label}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
