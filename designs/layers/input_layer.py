import torch
import torch.nn as nn
from dataclasses import dataclass
from ptsv.classes.primitives.layer import _LayerInterface, _Layer
from ptsv.classes.primitives.masked_linear import MaskedLinear
from ..neurons.neuron.neuron import Neuron
from ptsv.classes.utils.interface import SvIO, SvParameters
from pathlib import Path
from typing import Any

PARAMS = SvParameters(type="int", name=["N_NEURONS, INPUT_VALUE_RANGE"]).parse()
IO = [
    SvIO("input", "CLK", "logic", value="CLK"),
    SvIO("input", "RST", "logic", value="RST"),
    SvIO("input", "DATA_IN", "logic [7:0]", "[0:N_NEURONS]"),
    SvIO("output", "sOUTs", "logic [N_NEURONS-1:0]")
    ]
SPARSITY = 1

@dataclass
class InputLayerInterface(_LayerInterface):
    neuron_count: int
    input_value_range:int
    sparsity: float


class InputLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        super().__init__()
        if isinstance(kwargs.get("interface"), InputLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count=kwargs["neuron_count"]
            input_range=kwargs["input_range"]
            inhibition=kwargs["inhibition"]
            
            self.interface = InputLayerInterface(
                sparsity=SPARSITY,
                in_features=neuron_count,
                neuron_count=neuron_count,
                linear=MaskedLinear(in_features=neuron_count, out_features=neuron_count,sparsity=SPARSITY),
                neuron=Neuron(in_features=neuron_count, out_features=neuron_count),
                io=IO,
                params=PARAMS,
                sv=None,
                input_value_range=input_range,
                name = "input_layer",
                inhibition=inhibition
            )
        
        if self.interface.inhibition:
            self.inhib = nn.Parameter(
                torch.rand(self.interface.neuron_count, self.interface.neuron_count) *
                (torch.ones(self.interface.neuron_count, self.interface.neuron_count) - 
                 torch.eye(self.interface.neuron_count))) 
        else:
            self.inhib = nn.Parameter(torch.zeros(self.interface.neuron_count, self.interface.neuron_count) , requires_grad=False)

        self.linear = self.interface.linear
        self.neuron = self.interface.neuron

    def forward(self, spikes: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, list[torch.Tensor]]:
        input_currents = self.linear(spikes)
        prev_spikes = self.prev_spikes
        if (
            prev_spikes is None
            or prev_spikes.shape != state.shape
            or prev_spikes.device != state.device
            or prev_spikes.dtype != state.dtype
        ):
            prev_spikes = torch.zeros_like(state)
            self.prev_spikes = prev_spikes
        
        # Apply per-layer recurrent inhibition from previous timestep spikes.
        state = state + prev_spikes @ self.inhib.T


        # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
        spikes, new_membrane_potential = self.neuron(input_currents, state)

        # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential
        

    def latency_encode(self,
        stimulus_intensity: torch.Tensor, time_steps: int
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

    def instantiate_layer(self):
        string = "\tinput_layer #(\n"
        for i, param in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{param.match()})"
        string += f"\n\t) {self.name} (\n"
        for i, io in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io.match()})"
        string += "\n\t);\n"
        return string
    
        
    def create_weight_file(self, export_path: Path) -> Any:
        ...

    def create_layer_file(self, export_path: Path) -> Any:
        ...