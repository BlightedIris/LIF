import torch
import torch.nn as nn
from typing import NamedTuple


class NeuronState(NamedTuple):
    v: torch.Tensor


class Neuron(nn.Module):
    def __init__(self, threshold: float, decay: float, gate: float, refractory_power: float):
        super().__init__()
        self.threshold = threshold
        self.gate = gate
        self.decay = decay
        self.refractory_power = refractory_power

    def forward(self, inp: torch.Tensor, state: NeuronState) -> tuple[torch.Tensor, NeuronState]:
        # 1. Decay: bring membrane toward gate
        v_above_gate = state.v > self.gate
        v_decayed = torch.where(
            v_above_gate,
            torch.floor(state.v - (state.v - self.gate) / self.decay).clamp(min=self.gate),
            torch.floor(state.v + (self.gate - state.v) / self.refractory_power),
        )

        # 2. Integrate input
        v_integrated = v_decayed + inp

        # 3. Threshold: spike if integrated voltage exceeds threshold
        #    NOTE: non-differentiable — surrogate gradient needed for training
        spike = (v_integrated >= self.threshold).float()

        # 4. Hard reset: voltage -> 0 on spike, otherwise keep integrated value
        v_new = v_integrated * (1.0 - spike)

        return spike, NeuronState(v=v_new)
