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


def _round_ste(value: torch.Tensor) -> torch.Tensor:
    """Round, but let the gradient through as if nothing happened.

    The straight-through estimator: forward gives the integer the hardware
    will hold, backward gives the gradient of the identity. Without it a shift
    amount would train to 1.4, get rounded to 1 on export, and the model that
    was trained would not be the model that was built.
    """
    return value + (torch.round(value) - value).detach()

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
        # decay and refractory_power are shift amounts in the hardware
        # (decay_calc.sv does `seed - ((seed - gate) >> decay)`), so this
        # divides by two to that power rather than by the value itself.
        # Rounding them through a straight-through estimator means training
        # sees the same integer shift the export will round them to, instead of
        # learning a fractional one that cannot survive the trip.
        decay = torch.pow(2.0, _round_ste(self.decay))
        refractory_power = torch.pow(2.0, _round_ste(self.refractory_power))

        # Leak towards the gate from above, climb back towards it from below.
        # Branchless so both sides stay differentiable.
        v_leaked = torch.where(
            state > self.gate,
            state - (state - self.gate) / decay,
            state + (self.gate - state) / refractory_power,
        )

        # Integrate this timestep's current, which already carries the bias
        # through MaskedLinear. The membrane floors at rest: inhibition can
        # drive the sum under, and the potential the hardware stores is
        # unsigned, so it cannot go negative there either.
        v_integrated = (v_leaked + inp).clamp(min=0.0)

        # Reset by subtraction, one step late, which is what decay_calc.sv
        # does. A neuron that crossed the threshold last step spends this one
        # shedding it and ignores its input - that is the refractory step - and
        # the surplus above the threshold is carried forward rather than thrown
        # away, which is what keeps the firing rate proportional to the drive.
        fired_last_step = (state > self.threshold).detach()
        v_new = torch.where(fired_last_step, state - self.threshold, v_integrated)

        # Threshold is a surrogate gradient function
        spike = threshold(v_new - self.threshold, method="super", alpha=100.0)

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
