import torch
import torch.nn as nn
from typing import NamedTuple
from norse.torch.functional.threshold import threshold
from pathlib import Path

class NeuronState(NamedTuple):
    v: torch.Tensor

class Neuron(nn.Module):
    def __loc__(self):
        return Path(__file__)

    def __init__(self, n: int, threshold: torch.Tensor, decay: torch.Tensor, gate: torch.Tensor, refractory_power: torch.Tensor):
        super().__init__()
        
        # Parameters, are exposed to the optimiser!
        self.threshold = nn.Parameter(threshold)
        self.decay = nn.Parameter(decay)
        self.gate = nn.Parameter(gate)
        self.refractory_power = nn.Parameter(refractory_power)

    def forward(self, inp: torch.Tensor, state: NeuronState) -> tuple[torch.Tensor, NeuronState]:
        v_above_gate = state.v > self.gate

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            (state.v - (state.v - self.gate) / self.decay).clamp(min=self.gate),
            state.v + (self.gate - state.v) / self.refractory_power,
        )

        v_integrated = v_decayed + inp

        # Threshold is a surrogate gradient function
        spike = threshold(v_integrated - self.threshold, method="super", alpha=100.0)
 
        v_new = v_integrated * (1.0 - spike)

        return spike, NeuronState(v=v_new)
