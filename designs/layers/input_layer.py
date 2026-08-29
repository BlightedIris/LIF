from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from torch import nn

from ptsv.classes.primitives.layer import _Layer, _LayerInterface
from ptsv.classes.primitives.masked_linear import MaskedLinear
from ptsv.classes.utils.interface import SvInput, SvOutput, SvParameters

from ..neurons.neuron.neuron import Neuron

PARAMS = SvParameters(type="int", name=["N_NEURONS, INPUT_VALUE_RANGE"]).parse()
IO = [
    SvInput(name="CLK", size="logic", value="CLK"),
    SvInput(name="RST", size="logic", value="RST"),
    SvInput(name="DATA_IN", size="logic [7:0]", unpacked_size="[0:N_NEURONS]"),
    SvOutput(name="sOUTs", size="logic [N_NEURONS-1:0]"),
]
SPARSITY = 1


@dataclass
class InputLayerInterface(_LayerInterface):
    neuron_count: int
    input_value_range: int
    sparsity: float


class InputLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        super().__init__()
        if isinstance(kwargs.get("interface"), InputLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count = kwargs["neuron_count"]
            input_range = kwargs["input_range"]
            inhibition = kwargs["inhibition"]

            self.interface = InputLayerInterface(
                sparsity=SPARSITY,
                in_features=neuron_count,
                neuron_count=neuron_count,
                linear=MaskedLinear(
                    in_features=neuron_count,
                    out_features=neuron_count,
                    sparsity=SPARSITY,
                ),
                neuron=Neuron(in_features=neuron_count, out_features=neuron_count),
                io=IO,
                params=PARAMS,
                sv=None,
                input_value_range=input_range,
                name="input_layer",
                inhibition=inhibition,
            )

        if self.interface.inhibition:
            self.inhib = nn.Parameter(
                torch.rand(self.interface.neuron_count, self.interface.neuron_count)
                * (
                    torch.ones(self.interface.neuron_count, self.interface.neuron_count)
                    - torch.eye(self.interface.neuron_count)
                )
            )
        else:
            self.inhib = nn.Parameter(
                torch.zeros(self.interface.neuron_count, self.interface.neuron_count),
                requires_grad=False,
            )

        self.linear = self.interface.linear
        self.neuron = self.interface.neuron

    def latency_encode(
        self, stimulus_intensity: torch.Tensor, time_steps: int
    ) -> torch.Tensor:
        """
        Literally only does this:
        If input value is important (close to 1.0), it should spike early (close to t=0).
        If input value is unimportant (close to 0.0), it should spike late (close to t=time_steps-1).
        Then we get a table of spikes per neuron per timestep, which is what the network expects as input.
        """
        spike_times = (
            ((1.0 - stimulus_intensity) * time_steps).long().clamp(0, time_steps - 1)
        )
        t_indices = torch.arange(time_steps, device=stimulus_intensity.device).view(
            time_steps, 1, 1
        )
        spikes = (spike_times.unsqueeze(0) == t_indices).float()
        return spikes

    def instantiate_layer(self, *args, **kwargs):
        string = "\tinput_layer #(\n"

        for i, param in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t{param.match()}"
        string += f"\n\t) {self.interface.name}_{kwargs['index']} (\n"
        for i, io in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t{io.match()}"
        string += "\n\t);\n"
        return string

    def create_weight_file(self, export_path: Path) -> Any:
        return ""

    def create_layer_file(self, export_path: Path) -> Any: ...

