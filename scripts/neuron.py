import torch
import torch.nn as nn
from typing import NamedTuple
from norse.torch.functional.threshold import threshold

class NeuronState(NamedTuple):
    v: torch.Tensor

class Neuron(nn.Module):
    def __init__(self, threshold: int, decay: int, gate: int, refractory_power: int):
        super().__init__()

        # Parameters, are exposed to the optimiser!
        self.threshold = nn.Parameter(torch.tensor(threshold, dtype=torch.float32))
        self.decay = nn.Parameter(torch.tensor(decay, dtype=torch.float32))
        self.gate = nn.Parameter(torch.tensor(gate, dtype=torch.float32))
        self.refractory_power = nn.Parameter(torch.tensor(refractory_power, dtype=torch.float32))

    def forward(self, inp: torch.Tensor, state: NeuronState) -> tuple[torch.Tensor, NeuronState]:
        v_above_gate = state.v > self.gate

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            torch.floor(state.v - (state.v - self.gate) / self.decay).clamp(min=self.gate),
            torch.floor(state.v + (self.gate - state.v) / self.refractory_power),
        )

        v_integrated = v_decayed + inp

        # Threshold is a surrogate gradient function
        spike = threshold(v_integrated - self.threshold, method="super", alpha=100.0)
 
        v_new = v_integrated * (1.0 - spike)

        return spike, NeuronState(v=v_new)
