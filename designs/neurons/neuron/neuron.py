from typing import override
import torch
import torch.nn as nn
from norse.torch.functional.threshold import threshold
from pathlib import Path
from dataclasses import dataclass
from logging import getLogger
from ptsv.classes.primitives.neuron import _Neuron, _NeuronInterface
from ptsv.classes.utils.interface import SvInput, SvOutput, SvParameters, SvParameter
from ptsv.classes.utils.interface import InterfaceMismatch

logger = getLogger(__name__)

PARAMS = SvParameters(
        type="int",
        name=["THRESHOLD_DEPTH",
              "GATE_DEPTH",
              "DECAY_DEPTH",
              "REFRACTORY_POWER_DEPTH",
              "POTENTIAL_DEPTH",
              "BIAS_DEPTH"],
    ).parse()

IO = [
    SvInput(name="clk", size="logic"),
    SvInput(name="rst", size="logic"),
    SvInput(name="en", size="logic"),
    SvInput(name="weight_in", size="logic [POTENTIAL_DEPTH-1:0]"),
    SvInput(name="potential_in", size="logic [POTENTIAL_DEPTH-1:0]"),
    SvInput(name="bias", size="logic [BIAS_DEPTH-1:0]"),
    SvInput(name="threshold", size="logic [THRESHOLD_DEPTH-1:0]"),
    SvInput(name="gate", size="logic [GATE_DEPTH-1:0]"),
    SvInput(name="decay", size="logic [DECAY_DEPTH-1:0]"),
    SvInput(name="refractory_power", size="logic [REFRACTORY_POWER_DEPTH-1:0]"),
    SvOutput(name="final_potential", size="logic [POTENTIAL_DEPTH-1:0]"),
    SvOutput(name="valid_o", size="logic"),
    SvOutput(name="sOUT", size="logic")
]


@dataclass
class NeuronInterface(_NeuronInterface):
    decay: torch.Tensor
    gate: torch.Tensor
    refractory_power: torch.Tensor
    threshold: torch.Tensor
    params: list[SvParameter]
    io: list[SvInput|SvOutput]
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
                name="decay_calc", 
                decay=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                threshold=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                refractory_power=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                gate=torch.rand((kwargs["out_features"],), dtype=torch.float32),
                io = IO,
                params= PARAMS,
                sv=Path(__file__).parent/"decay_calc.sv"
            )

        self.decay = nn.Parameter(self.interface.decay)
        self.gate = nn.Parameter(self.interface.gate)
        self.threshold = nn.Parameter(self.interface.threshold)
        self.refractory_power = nn.Parameter(self.interface.refractory_power)

    @override
    def forward(
        self, inp: torch.Tensor, state: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        v_above_gate = state > self.gate

        # decay and refractory_power are shift amounts in the hardware
        # (decay_calc.sv does `seed - ((seed - gate) >> decay)`), so the
        # software twin has to divide by two to that power rather than by the
        # value itself. It also keeps the divisor at 1 or above, which the
        # plain division did not: decay is learnable and starts uniform on
        # [0, 1), so it could reach zero and take the whole model to NaN.
        decay = torch.pow(2.0, self.decay)
        refractory_power = torch.pow(2.0, self.refractory_power)

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            (state - (state - self.gate) / decay).clamp(min=self.gate),
            state + (self.gate - state) / refractory_power,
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
