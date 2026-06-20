import torch
import torch.nn as nn
from norse.torch.functional.threshold import threshold
from pathlib import Path
from dataclasses import dataclass
from logging import getLogger
from ptsv.classes.primitives.neuron import _Neuron, _NeuronInterface
from ptsv.classes.utils.interface import SvIO, SvParameters, SvParameter
from ptsv.classes.utils.interface import InterfaceMismatch

logger = getLogger(__name__)

PARAMS = SvParameters(
        type="int",
        name=["INPUT_C", "DECAY", "THRESH","REFRACTORY_PERIOD", "GATE", "BIAS", "B_DEPTH"],
    ).parse()

IO = [
    SvIO(io_type="input", name="CLK", size="logic", value="CLK"),
    SvIO(io_type="input", name="RST", size="logic", value="RST"),
    SvIO(io_type="input", name="WEIGHTS", size="logic signed [B_DEPTH-1:0]", unpacked_size="[0: INPUT_C-1]"),
    SvIO(io_type="output", name="sOUT", size="logic")
]


@dataclass
class NeuronInterface(_NeuronInterface):
    decay: nn.Parameter
    gate: nn.Parameter
    refractory_power: nn.Parameter
    threshold: nn.Parameter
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
                decay=nn.Parameter(torch.rand(kwargs["out_features"], kwargs["in_features"], dtype=torch.float32)),
                threshold=nn.Parameter(torch.rand(kwargs["out_features"], kwargs["in_features"], dtype=torch.float32)),
                refractory_power=nn.Parameter(torch.rand(kwargs["out_features"], kwargs["in_features"], dtype=torch.float32)),
                gate=nn.Parameter(torch.rand(kwargs["out_features"], kwargs["in_features"], dtype=torch.float32)),
                io = IO,
                params= PARAMS,
                sv=Path(__file__).parent/"neuron.sv"
            )

    
    def forward(
        self, inp: torch.Tensor, state: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        v_above_gate = state > self.interface.gate

        # Brancheless if-else to compute decayed voltage:
        v_decayed = torch.where(
            v_above_gate,
            (state - (state - self.interface.gate) / self.interface.decay).clamp(min=self.interface.gate),
            state + (self.interface.gate - state) / self.interface.refractory_power,
        )

        v_integrated = v_decayed + inp

        # Threshold is a surrogate gradient function
        spike = threshold(v_integrated - self.interface.threshold, method="super", alpha=100.0)

        v_new = v_integrated * (1.0 - spike)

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
