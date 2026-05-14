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
from network import SpikingMNIST, latency_encode  # from Guide 1


# =============================================================================
# LOSS FUNCTION
# =============================================================================

def first_spike_loss(spikes: torch.Tensor, targets: torch.Tensor, T: int) -> torch.Tensor:
    """
    Temporal coding loss: reward the correct class neuron for spiking first.

    spikes:  [T, batch, 10] — output spikes across all timesteps
    targets: [batch]        — integer class labels (0-9)
    T:       number of timesteps

    Strategy:
      1. Find the first spike time for each output neuron
      2. Convert to scores: earlier spike = higher score (invert times)
      3. Apply cross-entropy: penalise if correct class doesn't have highest score

    Why cross-entropy over inverted times?
    Cross-entropy expects logits (higher = more confident). First spike time is
    the opposite (lower = more confident). Negating times converts to logits.
    Then cross-entropy does the rest — it's the same maths as a classifier,
    just operating on temporal information instead of activation magnitudes.
    """

    # --- Find first spike time per neuron ---
    # spikes: [T, batch, 10]
    # We want: [batch, 10] — the timestep of the first spike per neuron

    # torch.argmax over dim=0 finds the index of the maximum value along time.
    # Since spikes are 0/1, argmax finds the FIRST 1 — which is the first spike.
    # Problem: if a neuron never spikes, argmax returns 0 (wrong — looks like it
    # spiked immediately). We need to handle the silent neuron case.

    # Detect which neurons never spiked: [batch, 10]
    never_spiked = (spikes.sum(dim=0) == 0)

    # Get first spike times: [batch, 10]
    # argmax returns the first occurrence of the maximum value (1.0)
    first_spike_times = torch.argmax(spikes, dim=0).float()

    # Silent neurons get assigned T (maximum possible latency = worst score)
    first_spike_times[never_spiked] = float(T)

    # --- Convert to logits ---
    # Negate: earlier spike (low time) -> high score
    # The network should learn to make the correct class fire early.
    scores = -first_spike_times  # [batch, 10]

    # --- Cross-entropy loss ---
    # This compares scores against targets and penalises wrong answers.
    # Internally it applies softmax then negative log likelihood.
    # Gradients flow back through scores -> first_spike_times -> spikes -> network weights.
    return nn.functional.cross_entropy(scores, targets)


# =============================================================================
# TRAINING LOOP
# =============================================================================

def train(
    n_epochs: int = 10,
    T: int = 16,            # number of timesteps per sample — a hyperparameter
    batch_size: int = 64,
    lr: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
):
    # --- Data ---
    # ToTensor() converts PIL image to [1, 28, 28] tensor, scales to [0, 1]
    # Flatten() converts [1, 28, 28] -> [784]
    transform = transforms.Compose([transforms.ToTensor(), transforms.Lambda(lambda x: x.view(-1))])
    train_data = datasets.MNIST(root="./data", train=True, download=True, transform=transform)
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True)

    # --- Model ---
    model = SpikingMNIST().to(device)

    # --- Optimiser ---
    # Adam adjusts the learning rate per parameter based on gradient history.
    # model.parameters() returns all registered nn.Parameter tensors —
    # fc1.weight, fc1.bias, fc2.weight, fc2.bias. NOT W_inh (it's a buffer).
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    # --- Training ---
    for epoch in range(n_epochs):
        total_loss = 0.0
        correct = 0
        total = 0

        for batch_idx, (x, targets) in enumerate(train_loader):
            x = x.to(device)            # [batch, 784]
            targets = targets.to(device)  # [batch]

            # 1. ENCODE
            # Convert static pixels to spike train: [T, batch, 784]
            # This happens outside the computation graph — no gradients here.
            x_spikes = latency_encode(x, T)

            # 2. FORWARD PASS — timestep loop
            # State is reset to None at the start of every batch.
            # Each sample gets a fresh neuron with zero membrane voltage.
            # If you forget this, membrane state bleeds across batches — gradients
            # from batch N pollute batch N+1. Silent bug, hard to diagnose.
            state1 = None
            state2 = None
            prev_out = None
            output_spikes = []  # will collect [batch, 10] tensors, one per timestep

            for t in range(T):
                inp = x_spikes[t]   # [batch, 784] — one timestep's input spikes

                # Run one timestep through the network.
                # spikes: [batch, 10], states: updated LIFState namedtuples
                spikes, state1, state2 = model(inp, state1, state2, prev_out)

                output_spikes.append(spikes)
                prev_out = spikes   # pass to next timestep for lateral inhibition

            # Stack collected spikes into [T, batch, 10]
            # This is the full temporal output of the network for this batch.
            output_spikes = torch.stack(output_spikes)

            # 3. LOSS
            # Compute scalar loss from output spikes and ground truth labels.
            # This builds the final node in the computation graph.
            loss = first_spike_loss(output_spikes, targets, T)

            # 4. BACKWARD PASS
            # Zero gradients from previous batch — PyTorch accumulates gradients
            # by default (useful for some techniques), so you must clear manually.
            # Forgetting this is one of the most common PyTorch bugs.
            optimizer.zero_grad()

            # loss.backward() walks the computation graph backwards from loss,
            # computing d(loss)/d(param) for every learnable parameter.
            # The surrogate gradient in LIFCell kicks in here — it substitutes
            # a smooth gradient for the non-differentiable spike function.
            loss.backward()

            # 5. UPDATE
            # Adjust each parameter by -lr * gradient (approximately).
            # Adam uses gradient history to scale this adaptively per parameter.
            optimizer.step()

            # --- Logging ---
            total_loss += loss.item()

            # Accuracy: correct class = output neuron with earliest first spike
            # argmin over classes of first spike times = predicted class
            never_spiked = (output_spikes.sum(dim=0) == 0)  # [batch, 10]
            times = torch.argmax(output_spikes, dim=0).float()
            times[never_spiked] = float(T)
            predicted = torch.argmin(times, dim=1)  # [batch] — earliest firing neuron
            correct += (predicted == targets).sum().item()
            total += targets.size(0)

            if batch_idx % 100 == 0:
                print(
                    f"Epoch {epoch+1} | Batch {batch_idx}/{len(train_loader)} "
                    f"| Loss: {loss.item():.4f} "
                    f"| Acc: {100 * correct / total:.1f}%"
                )

        print(f"Epoch {epoch+1} complete | Avg loss: {total_loss / len(train_loader):.4f}")

    return model


if __name__ == "__main__":
    model = train()
