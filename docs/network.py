import torch
import torch.nn as nn
from norse.torch import LIFCell


class SpikingMNIST(nn.Module):
    def __init__(
        self,
        layer_sizes: list[int] = [784, 256, 10],
        inh_strength: float = 0.2,
    ):
        super().__init__()

        # fc_layers: one Linear per adjacent pair in layer_sizes
        # e.g. [784, 256, 10] -> Linear(784,256), Linear(256,10)
        self.fc_layers = nn.ModuleList([
            nn.Linear(a, b) for a, b in zip(layer_sizes[:-1], layer_sizes[1:])
        ])

        # one LIFCell per fc layer — matches population count
        self.lif_layers = nn.ModuleList([
            LIFCell() for _ in layer_sizes[1:]
        ])

        # lateral inhibition only at the output layer
        # output size is the last entry in layer_sizes
        n_outputs = layer_sizes[-1]
        W_inh = -inh_strength * (torch.ones(n_outputs, n_outputs) - torch.eye(n_outputs))
        self.register_buffer("W_inh", W_inh)

        # track which layer index is the output layer
        self.output_idx = len(self.lif_layers) - 1

    def forward(
        self,
        x: torch.Tensor,               # [batch, n_inputs] — one timestep
        states: list,                   # list of LIFState | None, one per layer
        prev_out: torch.Tensor | None,  # previous timestep output spikes for inhibition
    ) -> tuple[torch.Tensor, list]:

        new_states = []

        for i, (fc, lif, state) in enumerate(zip(self.fc_layers, self.lif_layers, states)):

            # project
            x = fc(x)

            # inject lateral inhibition into output layer input
            if i == self.output_idx and prev_out is not None:
                x = x + prev_out @ self.W_inh.time_steps

            # apply LIF dynamics
            x, new_state = lif(x, state)
            new_states.append(new_state)

        return x, new_states


def latency_encode(stimulus_intensity: torch.Tensor, time_steps: int) -> torch.Tensor:
    """
    Literally only does this:
    If input value is important (close to 1.0), it should spike early (close to t=0).
    If input value is unimportant (close to 0.0), it should spike late (close to t=time_steps-1).
    """
    spike_times = ((1.0 - stimulus_intensity) * time_steps).long().clamp(0, time_steps - 1)
    t_indices = torch.arange(time_steps, device=stimulus_intensity.device).view(time_steps, 1, 1)
    spikes = (spike_times.unsqueeze(0) == t_indices).float()
    return spikes
