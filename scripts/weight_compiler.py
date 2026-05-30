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
    weights: dict[str, str] = field(
        default_factory=lambda: {"indexes": "", "weights": ""}
    )
    inhibitions: dict[str, str] = field(
        default_factory=lambda: {"indexes": "", "weights": ""}
    )
    bias: float = 0.0

    def sv_syntax(self, index: int, indent: int = 4):
        if self.inhibitions["indexes"] or self.inhibitions["weights"]:
            inhib = f"{" "*indent*2}" + "inhibitions: '{\n" \
            f"{" "*indent*3}" + "indxs: '{" + f"{str(self.inhibitions['indexes'])[1:-1] if str(self.inhibitions['indexes'])[1:-1] else "default: '0"}" + "},\n" \
            f"{" "*indent*3}" + "weight: '{" + f"{str(self.inhibitions['weights'])[1:-1] if str(self.inhibitions['weights'])[1:-1] else "default: '0"}" + "}\n" \
            f"{" "*indent*2}" + "}\n"
        else:
            inhib = f"{" "*indent*2}" + "inhibitions: '{default: '0}\n" \
        
        return f"{" "*indent}{index}: " + "'{\n"\
        f"{" "*indent*2}count: {len(self.weights['indexes'])},\n"\
        f"{" "*indent*2}bias: {self.bias},\n"\
        f"{" "*indent*2}threshold: {self.threshold},\n" \
        f"{" "*indent*2}gate: {self.gate},\n"\
        f"{" "*indent*2}decay: {self.decay},\n"\
        f"{" "*indent*2}refractory_period: {self.refractory_power},\n"\
        f"{" "*indent*2}" + "synapses: '{\n"\
        f"{" "*indent*3}" + "indxs: '{" + f"{str(self.weights['indexes'])[1:-1] if str(self.weights['indexes'])[1:-1] else "default: '0"}" + "},\n"\
        f"{" "*indent*3}" + "weight: '{" + f"{str(self.weights['weights'])[1:-1] if str(self.weights['weights'])[1:-1] else "default: '0"}" + "}\n"\
        f"{" "*indent*2}" + "},\n" + inhib + f"{" "*indent}" + "}\n"


@dataclass
class TemplateParams:
    template_file: Path
    params: dict = field(default_factory=dict)

    def _get_line_param(self, line):
        m = [ma for ma in re.findall(r'[A-Z_]*\b', line) if ma]
        if m:
            return m[0]
        
    def render_template(self, path: Path):
        in_param_section = False
        lines = self.template_file.open().read().splitlines()
        module_title_changed = False
        with open(path, "w+") as f:
            print(path)
            if self.params:
                for i, line in enumerate(lines):
                    if f"module {self.template_file.stem}" in line and not module_title_changed:
                        line = line.replace(f"module {self.template_file.stem}", f"module {path.stem}")
                        module_title_changed = True
                    if "parameter" in line:
                        in_param_section = True
                        param = self._get_line_param(line)
                        line += " = " + str(self.params[param])
                    elif in_param_section and "parameter" not in line and line:
                        break
                    lines[i] = line
            for line in lines:
                f.write(line + "\n") 

def get_layer_neurons(model: Network, layer: int) -> list[NeuronParams]:
    lif_layer = model.lif_layers[layer]
    fc_layer = model.fc_layers[layer]
    inhibition_map = model.W_inh[layer]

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

def generate_input_layer_file(layers_dir: Path, model: Network, parameters: TemplateParams):
    neurons = get_layer_neurons(model=model, layer=0)
    with open(layers_dir /(layers_dir.parent.stem + "_input_layer.sv"), "w+") as f:
        ...

def generate_output_layer_file(layers_dir: Path, model: Network):
    file_name = layers_dir / (layers_dir.parent.stem + "_output_layer.sv")
    ...

def generate_layer_files(layers_dir: Path, model: Network, template_file: Path = Path("../modules/templates/lif_layer_template.sv")):
    neurons = []
    
    for j in range(len(model.lif_layers[:-1])):
        neurons = get_layer_neurons(model=model, layer=j)
        file_path = layers_dir  / Path(layers_dir.parent.stem + "_layer_"+str(j)+".sv")

        template = TemplateParams(
            template_file=template_file,
            params={
                "N_NEURONS" : len(neurons),
                "PREV_LAYER_OUTPUTS" : model.fc_layers[j].in_features,
                "IN_CONNECTION_DATA": ""
            }
        )
        template.params["IN_CONNECTION_DATA"] +="'{\n"
        for i in range(len(neurons)):
            neuron = neurons[i]
            entry = neuron.sv_syntax(index=i, indent=4).rstrip()
            if i != len(neurons)-1:
                entry += ","
            template.params["IN_CONNECTION_DATA"] += entry + "\n"
        
        template.params["IN_CONNECTION_DATA"] +="}\n"
        
        template.render_template(file_path)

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
    layers_dir = file.parent / Path(file.stem) / Path("layers")
    layers_dir.mkdir(exist_ok=True, parents=True)
    root = file.parent / Path(file.stem)
    generate_input_layer_file(layers_dir, model=model)
    generate_layer_files(layers_dir, model=model)
    # generate_output_layer_file()
    generate_network_file(root/file.name, model=model)