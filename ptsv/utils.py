from .classes.neuron_params import NeuronParams
from scripts.network import Network, MaskedLinear
from scripts.neuron import Neuron
from typing import Union, cast
import torch
import torch.nn as nn

def get_layer_neurons(model: Network, layer: int) -> list[NeuronParams]:
    lif_layer = cast(Neuron, model.lif_layers[layer])
    fc_layer = cast(Union[nn.Linear, MaskedLinear], model.fc_layers[layer])
    inhibition_map = cast(torch.Tensor, model.W_inh[layer])

    layer_size = lif_layer.threshold.shape[0]

    mask = getattr(fc_layer, "mask", None)
    neurons = []
    for x in range(layer_size):
        effective_weights = fc_layer.weight[x].detach()
        if mask is not None:
            effective_weights = effective_weights * mask[x]

        nz_idx = torch.nonzero(effective_weights != 0, as_tuple=False).flatten().tolist()
        weight_values = [effective_weights[idx].item() for idx in nz_idx]

        bias_value = 0.0 if fc_layer.bias is None else fc_layer.bias[x].item()
        # Mirror masked layer forward: if neuron has no active inputs, bias does not contribute.
        if mask is not None and len(nz_idx) == 0:
            bias_value = 0.0

        inhibition_row = inhibition_map[x].detach()
        inh_idx = torch.nonzero(inhibition_row != 0, as_tuple=False).flatten().tolist()
        inh_values = [inhibition_row[idx].item() for idx in inh_idx]

        neurons.append(
            NeuronParams(
                decay=lif_layer.decay[x].item(),
                gate=lif_layer.gate[x].item(),
                threshold=lif_layer.threshold[x].item(),
                refractory_power=lif_layer.refractory_power[x].item(),
                weights={
                    "indexes": nz_idx,
                    "weights": weight_values,
                },
                inhibitions={
                    "indexes": inh_idx,
                    "weights": inh_values,
                },
                bias=bias_value,
            )
        )
    return neurons

def get_neuron_data(neurons: list[NeuronParams]):
    data_string = "'{\n"
    
    for i in range(len(neurons)):
        neuron = neurons[i]
        entry = neuron.sv_syntax(index=i, indent=4).rstrip()
        if i != len(neurons)-1:
            entry += ","
        data_string += entry + "\n"
    
    data_string +="}\n"
    return data_string