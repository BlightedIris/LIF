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

def train(
    n_epochs: int = 1,
    T: int = 5,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
    scaling_factor = 1
):
    # --- Data ---
    train_data = datasets.MNIST(root="./data", train=True, download=True, 
                                transform=transforms.Compose(
                                    [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
                                    )
                                )
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True)

    # --- Model ---
    model: Network = Network().to(device)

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
            x_spikes = model.layers[0].latency_encode(x, T)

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
        
        print(f"Epoch {epoch+1} complete | Avg loss: {total_loss / len(train_loader):.4f}")

    with torch.no_grad():
        for layer in model.layers:
            layer.linear.weights.data = (layer.linear.weights * scaling_factor).round()
            layer.linear.biases.data = (layer.linear.biases * scaling_factor).round()
            layer.neuron.gate.data = (layer.neuron.gate * scaling_factor).round()
            layer.neuron.threshold.data = (layer.neuron.threshold * scaling_factor).round()
            layer.neuron.decay.data = (layer.neuron.decay * scaling_factor).round()
            layer.neuron.refractory_power.data = (layer.neuron.refractory_power * scaling_factor).round()

    return model

def test(model, T: int = 15, device: str = "cuda" if torch.cuda.is_available() else "cpu"):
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
            x_spikes = model.layers[0].latency_encode(x, T)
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

if __name__ == "__main__":
    training_samples = 10
    scaling_factor = 1
    for i in range(32):
        test_results = []
        print(f"------------- Scaling factor {2**i} -------------")
        for j in range(training_samples):
            print(f"Sample {j+1}")
            model = train(scaling_factor=scaling_factor)
            test_results.append(test(model))
        
        with open(Path(__file__).parent/"results.log", "a+") as f:
            f.write(f"2**{i} => {sum(test_results)/len(test_results)}\n")
        
        scaling_factor *= 2
        
        
        # ptsv.export_model(model, Path(__file__).parent / "mnist_snn.pth")

        # ptsv.compile(model_path=Path(__file__).parent / "mnist_snn.pth", 
        #              config=CompilerConfig(
        #                 config_yaml=Path(__file__).parent / "demo.yaml",
        #                 export_dir=Path(__file__).parent
        #             )
        # )
