import torch
import torch.nn as nn
from torchvision import datasets, transforms
from torch.utils.data import DataLoader 
from designs import Network
from pathlib import Path
import ptsv
from ptsv import CompilerConfig

# Parameter ranges for the model. The training loop will randomly sample from these ranges for each layer.
MAX_THRESHOLD = 1
MIN_THRESHOLD = 0.5
MIN_GATE = 0.1
MAX_GATE = 0.5
MIN_DECAY = 8
MAX_DECAY = 16
MIN_REFRACTORY_POWER = 2
MAX_REFRACTORY_POWER = 4
    
# Network layers
SPARSITY = 0.05
# Pruning thresholds for weights and biases
PRUNE_WEIGHT_THRESHOLD = 0.1
PRUNE_BIAS_THRESHOLD = 0.1

PRUNE_THRESHOLD_REDUCTION = 0.001

def first_spike_loss(spikes: torch.Tensor, targets: torch.Tensor, T: int) -> torch.Tensor:
    # Build a mask that is 1 only at the first spike for each neuron.
    # cumsum[t] - spikes[t] = total spikes BEFORE time t.
    # If that is 0, this is the first (or only) spike. The mask is detached
    # because the comparison has no meaningful gradient — gradients flow
    # through spikes directly via the surrogate.
    cum = spikes.cumsum(dim=0)
    first_spike_mask = ((cum - spikes) < 0.5).float().detach()  # [T, batch, neurons]
    first_spikes = spikes * first_spike_mask

    # Timing score: earlier first spike → higher score, range (0, 1].
    t = torch.arange(T, device=spikes.device).float().view(T, 1, 1)
    timing_score = (first_spikes * (T - t)).sum(dim=0) # [batch, neurons]

    # Silence penalty: neurons that never fired get -1 (worst possible).
    # total_activity routes gradients via the surrogate even when no spike occurred,
    # pushing silent neurons toward threshold. Clamped so multi-firing gives no bonus.
    total_activity = spikes.sum(dim=0).clamp(max=1)  # [batch, neurons]
    silence_penalty = total_activity - 1  # 0 if fired, -1 if silent

    scores = timing_score + silence_penalty  # range: [-1 silent, 1/T late spike, 1 early spike]
    return nn.functional.cross_entropy(scores, targets)

def encode(model, x, T: int, encoding: str = "rate"):
    """Turn a batch of images into per-timestep input spikes.

    "rate" is what the hardware does: the input layer accumulates each pixel
    until it crosses the brightest value the format can hold, so a bright pixel
    fires every step and a dim one rarely. Training with anything else produces
    weights that will not transfer, because the generated design has no way to
    latency encode - see designs/layers/input_layer.py.

    "latency" (time-to-first-spike) is kept for experiments that want to
    compare the two, but weights trained under it should not be exported.
    """
    if encoding == "latency":
        return model.layers[0].latency_encode(x, T)

    input_layer = model.layers[0]
    pixels = x * input_layer.threshold
    state = torch.zeros_like(pixels)
    steps = []
    for _ in range(T):
        spikes, state = input_layer(pixels, state)
        steps.append(spikes)
    return torch.stack(steps)


def train(
    n_epochs: int = 1,
    T: int = 5,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
    scaling_factor = 1,
    core_counts = 1,
    encoding: str = "rate",
    max_batches: int | None = None,
):
    # --- Data ---
    train_data = datasets.MNIST(root="./data", train=True, download=True, 
                                transform=transforms.Compose(
                                    [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
                                    )
                                )
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True)

    # --- Model ---
    # core_counts is handed straight to the layers: it decides how many
    # computation cores each one is generated with, and nothing about the
    # maths, so a model can be retrained or re-exported at any width.
    model: Network = Network(core_counts=core_counts).to(device)

    # --- Optimiser ---
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    optimizer.zero_grad()

    # --- Training ---
    for epoch in range(n_epochs):
        total_loss = 0.0
        correct = 0
        total = 0
        
        # prune_weight = max(PRUNE_WEIGHT_THRESHOLD - epoch * PRUNE_THRESHOLD_REDUCTION, 0)
        # prune_bias = max(PRUNE_BIAS_THRESHOLD - epoch * PRUNE_THRESHOLD_REDUCTION, 0)

        for i, (x, targets) in enumerate(train_loader):
            # moving to the device (GPU or CPU)... must be done for every batch, every tensor.
            x = x.to(device)
            targets = targets.to(device)

            # Get the initial input spikes for the data
            x_spikes = encode(model, x, T, encoding)

            layer_sizes = [layer.interface.neuron_count for layer in model.layers[1:]]
            states = [torch.zeros((x.shape[0], n), device=device) for n in layer_sizes]

            prev_out = None
            output_spikes = []

            for t in range(T):
                inp = x_spikes[t] # grab the spikes existing at this point in time.

                # calling the forward function of the model
                spikes, new_states = model(inp, states)

                output_spikes.append(spikes)
                states = new_states # update state for next timestep

            output_spikes = torch.stack(output_spikes)

            loss = first_spike_loss(output_spikes, targets, T)

            # Zero gradients from previous batch
            optimizer.zero_grad()

            # loss.backward() computes d(loss)/d(param) for every learnable parameter.
            loss.backward()

            # optimizer.step() updates each parameter based on its gradient and the learning rate.
            optimizer.step()

            # --- Logging ---
            total_loss += loss.item()

            never_spiked = (output_spikes.sum(dim=0) == 0)
            times = torch.argmax(output_spikes, dim=0).float()
            times[never_spiked] = float(T)
            predicted = torch.argmin(times, dim=1)  # earliest firing = most confident
            correct += (predicted == targets).sum().item()
            total += targets.size(0)

            if i % 100 == 0:
                print(
                    f"Epoch {epoch+1} | Batch {i}/{len(train_loader)} "
                    f"| Loss: {loss.item():.4f} "
                    f"| Acc: {100 * correct / total:.1f}%"
                )

            # Enough to prove the pipeline end to end without waiting for a
            # full epoch; the export path is the same either way.
            if max_batches is not None and i + 1 >= max_batches:
                break
        
        print(f"Epoch {epoch+1} complete | Avg loss: {total_loss / len(train_loader):.4f}")

    quantise(model, scaling_factor)
    return model


def quantise(model, scaling_factor: int):
    """Round the trained floats into the integer fields the hardware holds.

    Weights, biases, gates and thresholds all live on the same scale as the
    membrane potential, so they take the scaling factor. decay and
    refractory_power do not: they are shift amounts, and decay_calc.sv
    computes `seed - ((seed - gate) >> decay)`. Multiplying a shift by 24
    would ask the hardware to shift a 24 bit potential clean off the end,
    which is the same as no decay at all.

    Anything negative saturates to zero when it is written out - the weight
    fields are unsigned - so this is where a network with inhibitory synapses
    loses them. See HiddenLayer.clamp.
    """
    with torch.no_grad():
        for layer in model.layers:
            layer.linear.weights.data = (layer.linear.weights * scaling_factor).round()
            layer.linear.biases.data = (layer.linear.biases * scaling_factor).round()
            layer.neuron.gate.data = (layer.neuron.gate * scaling_factor).round()
            layer.neuron.threshold.data = (layer.neuron.threshold * scaling_factor).round()
            layer.neuron.decay.data = layer.neuron.decay.round().clamp(min=0)
            layer.neuron.refractory_power.data = (
                layer.neuron.refractory_power.round().clamp(min=0)
            )
            if hasattr(layer, "inhib"):
                layer.inhib.data = (layer.inhib * scaling_factor).round()
    return model

def test(model, T: int = 15, device: str = "cuda" if torch.cuda.is_available() else "cpu",
         encoding: str = "rate"):
    # --- Data ---
    test_data = datasets.MNIST(root="./data", train=False, download=True, 
                                transform=transforms.Compose(
                                    [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
                                    )
                                )
    test_loader = DataLoader(test_data, batch_size=64, shuffle=True)
    model.eval()  # set model to evaluation mode (disables dropout, etc.)
    correct = 0
    total = 0

    with torch.no_grad():  # disable gradient computation for testing
        for x, targets in test_loader:
            x = x.to(device)
            targets = targets.to(device)
            x_spikes = encode(model, x, T, encoding)
            layer_sizes = [layer.interface.neuron_count for layer in model.layers[1:]]
            states = [torch.zeros(x.shape[0], n, device=device) for n in layer_sizes]
            prev_out = None
            output_spikes = []
            for t in range(T):
                inp = x_spikes[t]
                spikes, new_states = model(inp, states)
                output_spikes.append(spikes)
                states = new_states
            output_spikes = torch.stack(output_spikes)
            never_spiked = (output_spikes.sum(dim=0) == 0)
            times = torch.argmax(output_spikes, dim=0).float()
            times[never_spiked] = float(T)
            predicted = torch.argmin(times, dim=1)
            correct += (predicted == targets).sum().item()
            total += targets.size(0)
    print(f"Test Accuracy: {100 * correct / total:.1f}%")
    return 100 * correct / total

def export(model, export_dir: Path, network_name: str = "network", core_counts=None):
    """Generate the design and report what a host needs to drive it.

    Re-exporting at a different core count is just a matter of passing one in:
    the layers rewrite their own weight files and modules to match, and nothing
    about the trained parameters changes.
    """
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


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Train an SNN on MNIST and export it to RTL.")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--timesteps", type=int, default=8)
    parser.add_argument("--scaling-factor", type=int, default=24,
                        help="What the trained floats are multiplied by before "
                             "rounding into the hardware's integer fields.")
    parser.add_argument("--cores", type=int, nargs="+", default=[1],
                        help="Computation cores per layer. One value applies to "
                             "every layer; give one per layer to vary them.")
    parser.add_argument("--encoding", choices=["rate", "latency"], default="rate",
                        help="rate matches the generated hardware; latency does not.")
    parser.add_argument("--export-dir", type=Path, default=Path(__file__).parent / "generated")
    parser.add_argument("--skip-test", action="store_true")
    parser.add_argument("--max-batches", type=int, default=None,
                        help="Stop each epoch early. For smoke testing the "
                             "train -> quantise -> export path.")
    parser.add_argument("--save", type=Path, default=None,
                        help="Write the trained weights here, so the design can "
                             "be re-exported at another core count without "
                             "training again.")
    parser.add_argument("--load", type=Path, default=None,
                        help="Skip training and export these weights instead.")
    args = parser.parse_args()

    cores = args.cores[0] if len(args.cores) == 1 else args.cores

    if args.load:
        model = Network(core_counts=cores)
        model.load_state_dict(torch.load(args.load, map_location="cpu"))
        print(f"Loaded {args.load}")
    else:
        model = train(
            n_epochs=args.epochs,
            T=args.timesteps,
            scaling_factor=args.scaling_factor,
            core_counts=cores,
            encoding=args.encoding,
            max_batches=args.max_batches,
        )

    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), args.save)
        print(f"Saved {args.save}")

    if not args.skip_test:
        test(model, T=args.timesteps, encoding=args.encoding)

    model = model.to("cpu")
    export(model, export_dir=args.export_dir, network_name="network")

    # A quick end to end sanity check on the exported weights: run one real
    # digit through the integer reference the RTL is held to, and say what it
    # came out as. A mismatch against the label is a training problem; a crash
    # here is an export problem.
    from torchvision import datasets

    digit, label = datasets.MNIST(root="./data", train=False, download=True)[0]
    pixels = [int(value) for value in digit.convert("L").tobytes()]
    history = model.reference_run(pixels, args.timesteps)
    print(f"  reference run   : predicted {Network.classify(history)}, label {label}")

    # ptsv.export_model(model, Path(__file__).parent / "mnist_snn.pth")

    # ptsv.compile(model_path=Path(__file__).parent / "mnist_snn.pth",
    #              config=CompilerConfig(
    #                 config_yaml=Path(__file__).parent / "demo.yaml",
    #                 export_dir=Path(__file__).parent
    #             )
    # )
