from dataclasses import dataclass
import torch
import torch.nn as nn 
from pathlib import Path
from typing import Any

# Layer Design
from ptsv.classes.primitives.layer import _Layer, _LayerInterface
from ptsv import SvOutput, SvInput, SvParameter
from .. neurons.neuron.neuron import Neuron
from ptsv.classes.primitives.masked_linear import MaskedLinear

PARAMS = [
    SvParameter("int", "neuron_count"),
    SvParameter("int", "in_features"),
    SvParameter("int", "b_depth"),
]

IO = [
    SvInput(name="CLK", size="logic", value="CLK"),
    SvInput(name="RST", size="logic", value="RST"),
    SvInput(name="sINs", size="logic [IN_FEATURES:0]"),
    SvOutput(name="sOUTs", size="logic [N_NEURONS-1:0]")
]


@dataclass
class HiddenLayerInterface(_LayerInterface):
    neuron: Neuron
    linear: MaskedLinear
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
            
            self.inhib = nn.Parameter(torch.zeros(neuron_count, neuron_count) , requires_grad=False)
            if inhibition:
                self.inhib = nn.Parameter(torch.rand(neuron_count, neuron_count) * (torch.ones(neuron_count, neuron_count) - torch.eye(neuron_count))) 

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
                inhibition=inhibition,
                name="hidden_layer"
            )
        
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
        
        state = state + prev_spikes @ self.inhib.T
        
        spikes, new_membrane_potential = self.neuron(input_currents, state)

        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential
        
    def create_weight_file(self, export_path: Path) -> Any:
        # NOTE: assumes that the weights of the network have been turned into integers
        
        # BRAM packing in bits
        # Address 1
        # b_synapse_count = 12
        # b_potential = 24
        # Address 2 & 3
        # b_gate = 18
        # b_threshold = 18
        # b_decay = 12
        # b_refractory_period = 12
        # b_bias = 12

        with open(export_path, "w+") as f:
            for neuron_idx in range(self.interface.neuron_count):
                synapse_count = int(self.linear.weights[neuron_idx].count_nonzero().item())
                decay = int(self.neuron.decay[neuron_idx].item())
                refractory_period = int(self.neuron.refractory_power[neuron_idx].item())
                bias = int(self.linear.biases[neuron_idx].sum().item())
                gate = int(self.neuron.gate[neuron_idx].item())
                threshold = int(self.neuron.gate[neuron_idx].item())
                
                address_1 = format(synapse_count, '012b') + format(0, '024b')
                f.write(hex(int(address_1,2)) + "\n")

                address_2 = (int(format(gate, "018b")) << 18) | int(format(threshold, "018b"), 2)
                f.write(hex(address_2) + "\n")

                address_3 = (int(format(bias, "012b")) << 24) | (int(format(decay, "012b"), 2) << 12) | int(format(refractory_period, "012b"), 2)
                f.write(hex(address_3) + "\n")
                # Pack two weights at a time into each address
                nonzero_indices = self.linear.weights[neuron_idx].nonzero(as_tuple=True)
                for i in range(0, len(nonzero_indices[0]), 2):
                    weight1 = self.linear.weights[neuron_idx][nonzero_indices[0][i]].item() if i < len(nonzero_indices[0]) else 0
                    weight2 = self.linear.weights[neuron_idx][nonzero_indices[0][i+1]].item() if i + 1 < len(nonzero_indices[0]) else 0
                    packed_weight1 = (int(format(int(weight1), "08b"), 2) << 10) | int(format(i, "010b"), 2)
                    packed_weight2 = (int(format(int(weight2), "08b"), 2) << 10) | int(format(i+1, "010b"), 2)
                    weight_address = (int(format(packed_weight1, "018b"), 2) << 18) | int(format(packed_weight2, "018b"), 2)
                    f.write(hex(weight_address) + "\n")


    def instantiate_layer(self, **kwargs) -> str:
        string =  f"\tlogic [{self.interface.neuron_count-1}:0] layer_{kwargs["layer_index"]}_output = '0;\n"
        string += f"\thidden_layer #(\n"
        for parameter in self.interface.params: 
            string += parameter.match() + ""
        return string
    
    def create_layer_file(self, export_path: Path) -> Any:
        with open(export_path, "w+") as f:
            ...