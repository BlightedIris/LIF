"""
GUIDE 2: THE TRAINING LOOP
===========================

The training loop is the engine that adjusts the network's weights.
Every iteration does the same four things:

  1. FORWARD PASS  — run data through the network, collect output
  2. LOSS          — measure how wrong the output is
  3. BACKWARD PASS — compute gradients (how much each weight contributed to the error)
  4. UPDATE        — nudge weights in the direction that reduces the error

The SNN version adds one thing: a timestep loop inside the forward pass.
Everything else is identical to a standard PyTorch training loop.
"""

import torch
import torch.nn as nn
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from network import Network
from utils import latency_encode

# =============================================================================
# LOSS FUNCTION
# =============================================================================

def first_spike_loss(spikes: torch.Tensor, targets: torch.Tensor, T: int) -> torch.Tensor:
    # sum all the spikes per neuron to find out which neurons never spiked at all
    never_spiked = (spikes.sum(dim=0) == 0)

    # argmax returns the first occurrence of the maximum value (1.0) a.k.a. the first spike time for each neuron
    first_spike_times = torch.argmax(spikes, dim=0).float()

    # Silent neurons get assigned T (maximum possible latency = worst score)
    first_spike_times[never_spiked] = float(T)

    # The network should learn to make the correct class fire early.
    scores = -first_spike_times

    # This compares scores against targets and penalises wrong answers.
    return nn.functional.cross_entropy(scores, targets)

# =============================================================================
# region PARAMETER RANGES
# =============================================================================

MAX_THRESHOLD = 4096
MIN_THRESHOLD = 2
MIN_GATE = 1
MAX_GATE = 4095
MIN_DECAY = 1
MAX_DECAY = 64
MIN_REFRACTORY_POWER = 1
MAX_REFRACTORY_POWER = 16


# =============================================================================
# region TRAINING LOOP
# =============================================================================

def train(
    n_epochs: int = 10,
    T: int = 16,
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
    model = Network(layers=[728, 128, 10], 
                    gate=[MIN_GATE, MAX_GATE], 
                    threshold=[MIN_THRESHOLD, MAX_THRESHOLD], 
                    decay=[MIN_DECAY, MAX_DECAY], 
                    refractory_power=[MIN_REFRACTORY_POWER, MAX_REFRACTORY_POWER]).to(device)

    # --- Optimiser ---
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)

    # --- Training ---
    for epoch in range(n_epochs):
        total_loss = 0.0
        correct = 0
        total = 0

        for i, (x, targets) in enumerate(train_loader):
            # moving to the device (GPU or CPU)... must be done for every batch, every tensor.
            x = x.to(device)
            targets = targets.to(device)

            # Get the initial input spikes for the data
            x_spikes = latency_encode(x, T)

            states = [None] * len(model.lif_layers)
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
            predicted = torch.argmin(times, dim=1)
            correct += (predicted == targets).sum().item()
            total += targets.size(0)

            if i % 100 == 0:
                print(
                    f"Epoch {epoch+1} | Batch {i}/{len(train_loader)} "
                    f"| Loss: {loss.item():.4f} "
                    f"| Acc: {100 * correct / total:.1f}%"
                )

        print(f"Epoch {epoch+1} complete | Avg loss: {total_loss / len(train_loader):.4f}")

    return model


if __name__ == "__main__":
    model = train()
