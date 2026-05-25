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
    weights: dict[str, list[float]] = field(
        default_factory=lambda: {"indexes": [], "weights": []}
    )
    inhibitions: dict[str, list[float]] = field(
        default_factory=lambda: {"indexes": [], "weights": []}
    )
    bias: float = 0.0


def parse_model_data(model: Network, file: Path):
    neurons: list[NeuronParams] = []

    actual_layer_sizes = [layer.threshold.shape[0] for layer in model.lif_layers]


    for layer_idx, (lif_layer, fc_layer, inhibition_map) in enumerate(
        zip(model.lif_layers, model.fc_layers, model.W_inh)
    ):
        n_neurons = lif_layer.threshold.shape[0]

        if fc_layer.weight.shape[0] != n_neurons:
            raise ValueError(
                f"Layer {layer_idx} mismatch: fc out_features={fc_layer.weight.shape[0]} vs lif neurons={n_neurons}"
            )

        if inhibition_map.shape != (n_neurons, n_neurons):
            raise ValueError(
                f"Layer {layer_idx} inhibition shape mismatch: {tuple(inhibition_map.shape)} vs {(n_neurons, n_neurons)}"
            )

        mask = getattr(fc_layer, "mask", None)

        for x in range(n_neurons):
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

    with open(Path("data.txt"), "w+") as f:
        offset = 0
        for c, layer in enumerate(model.lif_layers):
            layer_size = layer.threshold.shape[0]
            f.write(f"// LAYER {c}: len = {layer_size}\n")

            for i in range(layer_size):
                neuron = neurons[i + offset]
                f.write(f"{i+offset}: " + "'{\n")
                f.write(f"    bias: {neuron.bias};\n")
                f.write(f"    threshold: {neuron.threshold};\n")
                f.write(f"    gate: {neuron.gate};\n")
                f.write(f"    decay: {neuron.decay};\n")
                f.write(f"    refractory_period: {neuron.refractory_power};\n")
                f.write("    synapses: '{\n")
                f.write(f"        {i}: " + "'{\n")
                f.write("              indxs:  '{" + f"{str(neuron.weights['indexes'])[1:-1]}" + "}\n")
                f.write("              weight: '{" + f"{str(neuron.weights['weights'])[1:-1]}" + "}\n")
                f.write("              }\n")
                f.write("    inhibitions: '{\n")
                f.write(f"        {i}: " + "'{\n")
                f.write("              indxs:  '{" + f"{str(neuron.inhibitions['indexes'])[1:-1]}" + "}\n")
                f.write("              weight: '{" + f"{str(neuron.inhibitions['weights'])[1:-1]}" + "}\n")
                f.write("              }\n")
                f.write("}\n\n")

            offset += layer_size

    print(f"Exported neuron parameters: {len(neurons)}")
    print(f"Layer sizes exported: {actual_layer_sizes}")