import torch
import torch.nn as nn
from norse.torch.functional.threshold import threshold
from pathlib import Path
from dataclasses import dataclass
from logging import getLogger
from ptsv.classes.primitives.neuron import _Neuron, _NeuronInterface
from ptsv.classes.utils.interface import SvIO, SvParameters, SvParameter
from ptsv.classes.utils.interface import InterfaceMismatch
from random import random

logger = getLogger(__name__)

PARAMS = SvParameters(
        type="int",
        name=["INPUT_C", "DECAY", "THRESH","REFRACTORY_PERIOD", "GATE", "BIAS", "B_DEPTH"],
    ).parse()

IO = [
    SvIO(io_type="input", name="clk", size="logic"),
    SvIO(io_type="input", name="rst", size="logic"),
    SvIO(io_type="input", name="sINs", size="logic [INPUT_C-1:0]"),
    SvIO(io_type="input", name="WEIGHTS", size="logic signed [B_DEPTH-1:0]", unpacked_size="[0:INPUT_C-1]"),
    SvIO(io_type="output", name="sOUT", size="logic")
]


@dataclass
class NeuronInterface(_NeuronInterface):
    decay: torch.Tensor
    gate: torch.Tensor
    refractory_power: torch.Tensor
    threshold: torch.Tensor
    params: list[SvParameter]
    io: list[SvIO]
    sv: Path | None

class Neuron(_Neuron):
    def __init__(self, **kwargs):
        super().__init__()
        if isinstance(kwargs.get("interface"), NeuronInterface):
            self.interface: NeuronInterface = kwargs["interface"]
        else:
            if not isinstance(kwargs["out_features"],int) or not isinstance(kwargs["in_features"], int):
                raise InterfaceMismatch("{\ninterface: NeuronInterface,\n in_features: int,\n out_features: int\n}",
                                  kwargs)
    
            self.interface = NeuronInterface(
                name="neuron", 
                decay=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                threshold=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                refractory_power=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                gate=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                io = IO,
                params= PARAMS,
                sv=Path(__file__).parent/"neuron.sv"
            )

        self.decay = nn.Parameter(self.interface.decay)
        self.gate = nn.Parameter(self.interface.gate)
        self.threshold = nn.Parameter(self.interface.threshold)
        self.refractory_power = nn.Parameter(self.interface.refractory_power)


    def forward(
        self, inp: torch.Tensor, state: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        v_above_gate = state > self.gate

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            (state - (state - self.gate) / self.decay).clamp(min=self.gate),
            state + (self.gate - state) / self.refractory_power,
        )

        v_integrated = v_decayed + inp

        # Threshold is a surrogate gradient function
        spike = threshold(v_integrated - self.threshold, method="super", alpha=100.0)

        v_new = v_integrated * (1.0 - self.threshold)

        return spike, v_new

    def instantiate_neuron(self):
        string = "\tneuron #(\n"
        for i, param in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{param.match()})"
        string += f"\n\t) {self.interface.name} (\n"
        for i, io in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io.match()})"
        string += "\n\t);\n"
        return string
