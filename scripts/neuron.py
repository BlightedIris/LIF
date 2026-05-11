import torch
import torch.nn as nn
from typing import NamedTuple
from math import floor

class NeuronState(NamedTuple):
    v: torch.Tensor

class Neuron(nn.Module):
    def __init__(self, threshold: int, decay: int, gate: int, refractory_power: int):
        super().__init__()
        self.threshold: int = threshold
        self.gate: int = gate
        self.decay: int = decay
        self.refractory_power = refractory_power


    def forward(self, inp: torch.Tensor, state: NeuronState) -> tuple[torch.Tensor, NeuronState]:
        z = (state.v + inp > self.threshold)
        if z:
            v_new = state.v * (1 - int(z))
        else:
            v_new = self.calculate_decay(inp, state)

        return torch.Tensor([z]), NeuronState(v=v_new)

    def calculate_decay(self, inp: torch.Tensor, state: NeuronState):
        if inp:
            return torch.tensor([floor(state.v + inp)])
        elif state.v < self.gate:
            return torch.tensor([floor(state.v + (self.gate - state.v)/self.refractory_power)])
        else:
            reduction = torch.tensor([floor(state.v - (state.v - self.gate)/self.decay)])
            return reduction if reduction > self.gate else torch.tensor([self.gate])

