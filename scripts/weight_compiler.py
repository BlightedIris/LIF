from dataclasses import dataclass, field
from pathlib import Path
import torch
from network import Network
import re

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

def use_module_template(template: Path, parameters: dict):
    with open(template) as f:
        text = f.read()
    print(text)
    for line in text.splitlines():
        if "parameter" in line:
            match = re.search(r"(\w*)[,)]{0,2}$", line)
            print(match)

def generate_layer_files(file: Path, model: Network):
    offset = 0
    neurons = []
    layers_dir = file.parent / Path("layers")

    for j, (lif_layer, fc_layer, inhibition_map) in enumerate(
        zip(model.lif_layers, model.fc_layers, model.W_inh)
    ):
        layer_size = lif_layer.threshold.shape[0]

        mask = getattr(fc_layer, "mask", None)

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
        if j != len(model.lif_layers) -1:  
            file_path = layers_dir  / Path(file.stem + "_layer_"+str(j)+".sv")
        else:
            file_path = layers_dir  / Path(file.stem + "_output_layer.sv")

        with open(file_path, "w+") as f:
            f.write(f"// LAYER {j}: len = {layer_size}\n")
            f.write("import neuron_pkg::neuron_t;\n")
            f.write(f"module {file_path.stem} #(\n")

            f.write(f"    parameter int N_NEURONS = {layer_size},\n")
            f.write(f"    parameter int PREV_LAYER_OUTPUTS = {model.fc_layers[j].in_features},\n")
            f.write("    parameter neuron_t IN_CONNECTION_DATA [0:N_NEURONS-1]= '{\n")
            
            for i in range(layer_size):
                neuron = neurons[i+offset]
                f.write(f"     {i}: " + "'{\n")
                f.write(f"         bias: {neuron.bias},\n")
                f.write(f"         threshold: {neuron.threshold},\n")
                f.write(f"         gate: {neuron.gate},\n")
                f.write(f"         decay: {neuron.decay},\n")
                f.write(f"         refractory_period: {neuron.refractory_power},\n")
                f.write("         synapses: '{\n")
                f.write("              indxs:  '{" + f"{str(neuron.weights['indexes'])[1:-1] if str(neuron.weights['indexes'])[1:-1] else "default: '0"}" + "},\n")
                f.write("              weight: '{" + f"{str(neuron.weights['weights'])[1:-1] if str(neuron.weights['weights'])[1:-1] else "default: '0"}" + "}\n")
                f.write("              },\n")
                if neuron.inhibitions["indexes"] or neuron.inhibitions["weights"]:
                    f.write("         inhibitions: '{\n")
                    f.write("              indxs:  '{" + f"{str(neuron.inhibitions['indexes'])[1:-1] if str(neuron.inhibitions['indexes'])[1:-1] else "default: '0"}" + "},\n")
                    f.write("              weight: '{" + f"{str(neuron.inhibitions['weights'])[1:-1] if str(neuron.inhibitions['weights'])[1:-1] else "default: '0"}" + "}\n")
                    f.write("              }\n")
                else:
                    f.write("         inhibitions: '{default: '0}\n")
                if i != layer_size -1:
                    f.write("    },\n\n")
                else:
                    f.write("    }\n\n")
            f.write("    }\n")
            f.write(") (\n")
            f.write("    input logic CLK,\n")
            f.write("    input logic RST,\n")
            f.write("    input logic sINs [0:PREV_LAYER_OUTPUTS-1],\n")
            f.write("    output logic sOUTs [0:N_NEURONS-1]\n);\n")
            f.write("lif_layer #(\n" \
                    "    .N_NEURONS(N_NEURONS),\n" \
                    "    .PREV_LAYER_OUTPUTS(PREV_LAYER_OUTPUTS),\n" \
                    "    .IN_CONNECTION_DATA(IN_CONNECTION_DATA)\n"
                    ") layer (.CLK(CLK), .RST(RST), .sINs(sINs), .sOUTs(sOUTs));\n"
                )
            f.write("endmodule")
        offset += layer_size

def generate_network_file(file: Path, model: Network):
    layers_dir = file.parent / Path("layers")

    output_count = model.lif_layers[-1].threshold.shape[0]
    
    with open(file, "w+" ,encoding="utf-8") as f:
        f.write(f"module {Path(f.name).stem}\n")
        f.write("#(\n")
        f.write("    // parameter int = 0 ")
        f.write("\n) (\n")
        f.write("    input logic CLK, RST,\n")
        f.write(f"    output logic [{output_count-1}:0] result\n")
        f.write(");\n")
        f.write("\n")

        for i, file in enumerate(layers_dir.iterdir(),1):
            f.write(f"localparam int layer_{i}_sOUTs = 0;\n")
            f.write(Path(file.name).stem + f" layer_{i} (\n")
            f.write("    .RST(RST),\n") 
            f.write("    .CLK(CLK),\n") 
            f.write(f"    .sINs(layer_{i-1}_sOUTs),\n") 
            f.write(f"    .sOUTs(layer_{i}_sOUTs)\n")
            f.write(');\n\n')

        f.write(f"assign result = layer_{i}_sOUTs;\n")
        f.write("endmodule")

def parse_model_data(model: Network, file: Path):
    neurons: list[NeuronParams] = []
    layers_dir = file.parent / Path(file.stem) / Path("layers")
    layers_dir.mkdir(exist_ok=True, parents=True)
    root = file.parent / Path(file.stem)
    actual_layer_sizes = [layer.threshold.shape[0] for layer in model.lif_layers]
    
    generate_layer_files(root/file.name, model=model)

    print(f"Exported neuron parameters: {len(neurons)}")
    print(f"Layer sizes exported: {actual_layer_sizes}")

    generate_network_file(root/file.name, model=model)