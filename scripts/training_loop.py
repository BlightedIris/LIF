import torch
import torch.nn as nn
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from network import Network, ConnectionTypes
from neuron import NeuronState
from utils import latency_encode
from pathlib import Path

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
LAYERS = [784, 200, 200, 10]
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
    n_epochs: int = 30,
    T: int = 15,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
):
    # --- Data ---
    train_data = datasets.MNIST(root="./data", train=True, download=True, 
                                transform=transforms.Compose(
                                    [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
                                    )
                                )
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True)

    # --- Model ---
    model = Network(layers=LAYERS, 
                    gate=[MIN_GATE, MAX_GATE], 
                    threshold=[MIN_THRESHOLD, MAX_THRESHOLD], 
                    decay=[MIN_DECAY, MAX_DECAY], 
                    refractory_power=[MIN_REFRACTORY_POWER, MAX_REFRACTORY_POWER],
                    sparsity=SPARSITY, connection_type=ConnectionTypes.sprse_r).to(device)

    # --- Optimiser ---
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    optimizer.zero_grad()

    # --- Training ---
    for epoch in range(n_epochs):
        total_loss = 0.0
        correct = 0
        total = 0
        
        prune_weight = max(PRUNE_WEIGHT_THRESHOLD - epoch * PRUNE_THRESHOLD_REDUCTION, 0)
        prune_bias = max(PRUNE_BIAS_THRESHOLD - epoch * PRUNE_THRESHOLD_REDUCTION, 0)

        for i, (x, targets) in enumerate(train_loader):
            # moving to the device (GPU or CPU)... must be done for every batch, every tensor.
            x = x.to(device)
            targets = targets.to(device)

            # Get the initial input spikes for the data
            x_spikes = latency_encode(x, T)

            layer_sizes = [fc.out_features for fc in model.fc_layers]
            states = [NeuronState(v=torch.zeros(x.shape[0], n, device=device)) for n in layer_sizes]
            prev_out = None
            output_spikes = []

            for t in range(T):
                inp = x_spikes[t] # grab the spikes existing at this point in time.

                # calling the forward function of the model
                spikes, new_states = model(inp, states, prev_out)

                output_spikes.append(spikes)
                prev_out = spikes   # pass to next timestep for lateral inhibition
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
        for layer in model.fc_layers:
            layer.weight.data *= (layer.weight.data.abs() > prune_weight).float()
            layer.bias.data   *= (layer.bias.data.abs() > prune_bias).float()
        for layer in model.lif_layers:
            layer.gate.data *= ((layer.gate.data.abs()).floor()).float()
            layer.threshold.data *= ((layer.threshold.data.abs()).floor()).float()
            layer.decay.data *= ((layer.decay.data.abs()).floor()).float()
            layer.refractory_power.data *= ((layer.refractory_power.data.abs()).floor()).float()

    return model

def test(model, T: int = 15, device: str = "cuda" if torch.cuda.is_available() else "cpu"):
    # --- Data ---
    test_data = datasets.MNIST(root="./data", train=False, download=True, 
                                transform=transforms.Compose(
                                    [transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))]
                                    )
                                )
    test_loader = DataLoader(test_data, batch_size=64, shuffle=False)

    model.eval()  # set model to evaluation mode (disables dropout, etc.)
    correct = 0
    total = 0

    with torch.no_grad():  # disable gradient computation for testing
        for x, targets in test_loader:
            x = x.to(device)
            targets = targets.to(device)

            x_spikes = latency_encode(x, T)

            layer_sizes = [fc.out_features for fc in model.fc_layers]
            states = [NeuronState(v=torch.zeros(x.shape[0], n, device=device)) for n in layer_sizes]
            prev_out = None
            output_spikes = []

            for t in range(T):
                inp = x_spikes[t]
                spikes, new_states = model(inp, states, prev_out)
                output_spikes.append(spikes)
                prev_out = spikes
                states = new_states

            output_spikes = torch.stack(output_spikes)

            never_spiked = (output_spikes.sum(dim=0) == 0)
            times = torch.argmax(output_spikes, dim=0).float()
            times[never_spiked] = float(T)
            predicted = torch.argmin(times, dim=1)
            correct += (predicted == targets).sum().item()
            total += targets.size(0)

    print(f"Test Accuracy: {100 * correct / total:.1f}%")

if __name__ == "__main__":
    model = train()
    torch.save(model.state_dict(), "mnist_snn.pth")
    test(model)
    weights = torch.load(Path("mnist_snn.pth"))
