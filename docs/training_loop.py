import torch
import torch.nn as nn
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from network import SpikingMNIST, latency_encode


def first_spike_loss(spikes: torch.Tensor, targets: torch.Tensor, T: int) -> torch.Tensor:
    never_spiked = (spikes.sum(dim=0) == 0)
    first_spike_times = torch.argmax(spikes, dim=0).float()
    first_spike_times[never_spiked] = float(T)
    scores = -first_spike_times
    return nn.functional.cross_entropy(scores, targets)


def train(
    layer_sizes: list[int] = [784, 256, 10],
    n_epochs: int = 10,
    T: int = 16,
    batch_size: int = 64,
    lr: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
):
    # --- Data ---
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Lambda(lambda x: x.view(-1))
    ])
    train_data = datasets.MNIST(root="./data", train=True, download=True, transform=transform)
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True)

    # --- Model ---
    model = SpikingMNIST(layer_sizes=layer_sizes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr) # model parameters are exposed here!

    # --- Training ---
    for epoch in range(n_epochs):
        total_loss = 0.0
        correct = 0
        total = 0

        for batch_idx, (x, targets) in enumerate(train_loader):
            x = x.to(device)
            targets = targets.to(device)

            # encode
            x_spikes = latency_encode(x, T)

            # reset state for every batch — one None per layer
            states = [None] * len(model.lif_layers)
            prev_out = None
            output_spikes = []

            # timestep loop
            for t in range(T):
                spikes, states = model(x_spikes[t], states, prev_out)
                output_spikes.append(spikes)
                prev_out = spikes

            output_spikes = torch.stack(output_spikes)  # [T, batch, n_outputs]

            # loss
            loss = first_spike_loss(output_spikes, targets, T)

            # backward
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            # logging
            total_loss += loss.item()
            never_spiked = (output_spikes.sum(dim=0) == 0)
            times = torch.argmax(output_spikes, dim=0).float()
            times[never_spiked] = float(T)
            predicted = torch.argmin(times, dim=1)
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
    # easy to experiment with different architectures
    model = train(layer_sizes=[784, 256, 128, 10])
