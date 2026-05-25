from dataclasses import dataclass, field
from pathlib import Path
import torch
import torch.nn as nn
from network import Network

@dataclass
class NeuronParams:
    decay: float
    threshold: float
    refractory_power: float
    gate: float
    weights: list[float] = field(default_factory=list)
    bias: float = 0 

def parse_model_data(model: Network, file: Path):
    neurons = []

    for layer in model.lif_layers:
        for x in range(layer.threshold.shape[0]):
            neuron = NeuronParams(
                decay=layer.decay[x].item(),
                gate=layer.gate[x].item(),
                threshold=layer.threshold[x].item(),
                refractory_power=layer.refractory_power[x].item()
                )
            neurons.append(neuron)

    biases = []
    weights = []
    for layer in model.fc_layers:
        for x in range(layer.weight.shape[0]):
            weight_data = {
                "indexes": [],
                "weights": [],
            } 

            neuron_weights = layer.weight[x] * layer.mask[x]

            for index in range(neuron_weights.shape[0]):
                if neuron_weights[index] != 0:
                    weight_data['indexes'].append(index)
                    weight_data['weights'].append(neuron_weights[index].item())
            
            weights.append(weight_data)

            neuron_bias = (layer.bias[x] * layer.mask[x]).sum(dtype=torch.float32)
            biases.append(neuron_bias)

    for neuron, weight, bias in zip(neurons, weights, biases):
        neuron.weights = weight
        neuron.bias = bias

    with open(file, "w+") as f:
        offset = 0
        for c, layer in enumerate(model.lif_layers.shape[0]):
            f.write(f"// LAYER {c}: len = {layer}\n")
            
            for i in range(layer):
                neuron = neurons[i+offset]
                f.write(f"{i+offset}: " + "'{\n")
                f.write(f"    bias: {neuron.bias};\n")
                f.write(f"    threshold: {neuron.threshold };\n")
                f.write(f"    gate: {neuron.gate };\n")
                f.write(f"    decay: {neuron.decay };\n")
                f.write(f"    fractory_period: {neuron.refractory_power };\n")
                f.write("    synapses: '{\n")
                f.write(f"        {i}: " + "'{\n")
                f.write("              indxs:  '{" + f"{str(neuron.weights["indexes"])[1:-1]}" + "}\n")
                f.write("              weight: '{" + f"{str(neuron.weights["weights"])[1:-1]}" + "}\n")
                f.write("              }\n")
                f.write("}\n\n")

            offset += layer