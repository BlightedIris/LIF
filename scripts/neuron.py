import torch
import torch.nn as nn
from typing import NamedTuple
from norse.torch.functional.threshold import threshold
from pathlib import Path
import sys
from dataclasses import dataclass
sys.path.insert(0, str(Path(__file__).parent.parent))
from logging import getLogger
from ptsv import Template

logger = getLogger(__name__)


class NeuronState(NamedTuple):
    v: torch.Tensor


@dataclass
class InstantiateNeuronParams:
    INPUT_C: int | str
    THRESH: int | str
    DECAY: int | str
    REFRACTORY_PERIOD: int | str
    GATE: int | str
    BIAS: int | str
    B_DEPTH: int | str


@dataclass
class InstantiateNeuronIO:
    WEIGHTS: str
    sINs: str
    sOUT: str
    CLK: str = "CLK"
    RST: str = "RST"


@dataclass
class NeuronInterface:
    name: str
    params: InstantiateNeuronParams
    io: InstantiateNeuronIO
    sv: Template | None = None
    
    def __post_init__(self):
        if self.sv:
            # TODO
            # add functionality to check params and io against a known sv file using the template stuff
            # Raise Exception if it doesn't match, as that is a show stopper for the instantiation of the neuron
            ...
        else:
            ...

    def instantiate_neuron(self):
        string = "\tneuron #(\n"
        for i, param in enumerate(self.params.__dataclass_fields__):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{param}({getattr(self.params, param)})"
        string += f"\n\t) {self.name} (\n"
        for i, io in enumerate(self.io.__dataclass_fields__):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io}({getattr(self.io, io)})"
        string += "\n\t);\n"
        return string


class Neuron(nn.Module):
    def __init__(
        self,
        threshold: torch.Tensor,
        decay: torch.Tensor,
        gate: torch.Tensor,
        refractory_power: torch.Tensor,
    ):
        super().__init__()

        # Parameters, are exposed to the optimiser!
        self.THRESH = nn.Parameter(threshold)
        self.DECAY = nn.Parameter(decay)
        self.GATE = nn.Parameter(gate)
        self.REFRACTORY_PERIOD = nn.Parameter(refractory_power)

    def forward(
        self, inp: torch.Tensor, state: NeuronState
    ) -> tuple[torch.Tensor, NeuronState]:
        v_above_gate = state.v > self.GATE

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            (state.v - (state.v - self.GATE) / self.DECAY).clamp(min=self.GATE),
            state.v + (self.GATE - state.v) / self.REFRACTORY_PERIOD,
        )

        v_integrated = v_decayed + inp

        # Threshold is a surrogate gradient function
        spike = threshold(v_integrated - self.THRESH, method="super", alpha=100.0)

        v_new = v_integrated * (1.0 - spike)

        return spike, NeuronState(v=v_new)
