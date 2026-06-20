from dataclasses import dataclass
import torch
import torch.nn as nn 
from pathlib import Path
from typing import Any

# Layer Design
from ptsv.classes.primitives.layer import _Layer, _LayerInterface
from ptsv import SvIO, SvParameter
from .. neurons.neuron.neuron import Neuron
from ptsv.classes.primitives.masked_linear import MaskedLinear

PARAMS = [
    SvParameter("int", "N_NEURONS"),
    SvParameter("int", "IN_FEATURES"),
    SvParameter("int", "B_DEPTH"),
]

IO = [
    SvIO("input", "CLK", "logic", value="CLK"),
    SvIO("input", "RST", "logic", value="RST"),
    SvIO("input", "sINs", "logic [IN_FEATURES:0]"),
    SvIO("output", "sOUTs", "logic [N_NEURONS-1:0]")
]


@dataclass
class HiddenLayerInterface(_LayerInterface):
    neuron: Neuron
    linear: MaskedLinear
    inhibition: torch.Tensor
    name: str

class HiddenLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        # TODO typecheck
        super().__init__()
        if isinstance(kwargs.get("interface"), HiddenLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count: int = kwargs.get("neuron_count") 
            sparsity: float = kwargs.get("sparsity")
            in_features: int = kwargs.get("in_features")
            inhibition: bool = kwargs.get("inhibition")
            if inhibition:
                if_inhibition = nn.Parameter(torch.rand(neuron_count, neuron_count) * (torch.ones(neuron_count, neuron_count) - torch.eye(neuron_count))) 
            else:
                if_inhibition = nn.Parameter(torch.zeros(neuron_count, neuron_count) , requires_grad=False)

            linear: MaskedLinear = MaskedLinear(in_features=in_features, out_features=neuron_count, sparsity=sparsity)
            neuron: Neuron = Neuron(in_features=in_features,out_features=neuron_count)

            self.interface: HiddenLayerInterface = HiddenLayerInterface(
                io=IO,
                params=PARAMS,
                sv=None,
                sparsity=sparsity,
                in_features=in_features,
                linear=linear,
                neuron=neuron,
                neuron_count=neuron_count,
                inhibition=if_inhibition,
                name="hidden_layer"
            )
        
    def forward(self, spikes: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, list[torch.Tensor]]:
        input_currents = self.interface.linear(spikes)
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
        state = state + prev_spikes @ self.interface.inhibition.T


        # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
        spikes, new_membrane_potential = self.interface.neuron(input_currents, state)

        # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential
    
        
    def create_weight_file(self, export_path: Path) -> Any:
        ...


    def instantiate_layer(self) -> str:
        ...


    def create_layer_file(self, export_path: Path) -> Any:
        ...