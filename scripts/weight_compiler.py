from dataclasses import dataclass, field
from pathlib import Path
import torch
from network import Network
import re
from math import log2, ceil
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
        
        return f"{" "*indent}{index}: " + "'{\n" \
        f"{" "*indent*2}weight_count: {len(self.weights['indexes'])},\n" \
        f"{" "*indent*2}inhibition_count: {len(self.inhibitions['indexes'])},\n" \
        f"{" "*indent*2}bias: {self.bias},\n" \
        f"{" "*indent*2}threshold: {self.threshold},\n" \
        f"{" "*indent*2}gate: {self.gate},\n" \
        f"{" "*indent*2}decay: {self.decay},\n" \
        f"{" "*indent*2}refractory_period: {self.refractory_power},\n"\
        f"{" "*indent*2}" + "synapses: '{\n" \
        f"{" "*indent*3}" + "indxs: '{" + f"{str(self.weights['indexes'])[1:-1] if str(self.weights['indexes'])[1:-1] else "default: '0"}" + "},\n" \
        f"{" "*indent*3}" + "weight: '{" + f"{str(self.weights['weights'])[1:-1] if str(self.weights['weights'])[1:-1] else "default: '0"}" + "}\n" \
        f"{" "*indent*2}" + "},\n" + inhib + f"{" "*indent}" + "}\n"


@dataclass
class TemplateParams:
    template_file: Path | None = None
    params: dict = field(default_factory=dict)

    def _get_line_param(self, line):
        m = [ma for ma in re.findall(r'[A-Z_]*\b', line) if ma]
        if m:
            return m[0]
    
    def get_io(self):
        inputs = []
        outputs = []
        full_inputs = []
        full_outputs = []

        for line in self.template_file.open().read().splitlines():
            if matches := re.findall(r"(input|output) logic (\[[\w\-\+]*?:\w*?\] ){0,1}([\w]*),{0,1} {0,1}(\w*)", line):
                matches = matches[0]
                
                if matches[0] == "input":
                    inputs += [m for m in matches[2:] if m]
                    full_inputs.append(line)
                elif matches[0] == "output":
                    outputs += [m for m in matches[2:] if m]
                    full_outputs.append(line)
            elif ");" in line:
                break

        return inputs, outputs, full_inputs, full_outputs

    def render_template(self, path: Path):
        in_param_section = False
        lines = self.template_file.open().read().splitlines()
        module_title_changed = False
        with open(path, "w+") as f:
            if self.params:
                for i, line in enumerate(lines):
                    if f"module {self.template_file.stem}" in line and not module_title_changed:
                        line = line.replace(f"module {self.template_file.stem}", f"module {path.stem}")
                        module_title_changed = True
                    if "parameter" in line:
                        in_param_section = True
                        param = self._get_line_param(line)
                        trailing_comma = "," if line.rstrip()[-1] == "," else ""
                        line = line.rstrip(",").rstrip() + " = " + str(self.params[param]) + trailing_comma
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

def generate_input_layer_file(layers_dir: Path, model: Network, parameters: TemplateParams):
    parameters.params = {"N_NEURONS" : model.fc_layers[0].in_features, "INPUT_RANGE" : 255}
    file_path = layers_dir / Path(layers_dir.parent.stem + "_input_layer.sv")

    return parameters.render_template(file_path)

def generate_output_layer_file(layers_dir: Path, model: Network, parameters: TemplateParams):
    file_path = layers_dir / Path(layers_dir.parent.stem + "_output_layer.sv")
    neurons = get_layer_neurons(model=model, layer=-1)
    parameters.params = {
        "N_NEURONS" : len(neurons),
        "PREV_LAYER_OUTPUTS" : len(get_layer_neurons(model=model, layer=-2)),
        "IN_CONNECTION_DATA" : get_neuron_data(neurons=neurons)
    }
    return parameters.render_template(file_path)
        
def generate_layer_files(layers_dir: Path, model: Network, parameters: TemplateParams):
    neurons = []
    template_file = parameters.template_file
    for j in range(len(model.lif_layers[:-1])):
        neurons = get_layer_neurons(model=model, layer=j)
        file_path = layers_dir / Path(layers_dir.parent.stem + "_layer_"+str(j)+".sv")

        parameters = TemplateParams(
            template_file=template_file,
            params={
                "N_NEURONS" : len(neurons),
                "PREV_LAYER_OUTPUTS" : model.fc_layers[j].in_features,
                "IN_CONNECTION_DATA": get_neuron_data(neurons=neurons)
            }
        )
        
        parameters.render_template(file_path)

def generate_network_file(file: Path, model: Network, parameters: TemplateParams):
    input_count = model.fc_layers[0].in_features
    output_count = model.lif_layers[-1].threshold.shape[0]
    layers_dir = file.parent / "layers"
    network_stem = file.parent.stem
    with open(file, "w+" ,encoding="utf-8") as f:
        f.write(f"module {Path(f.name).stem}\n")
        f.write("#(\n")
        f.write("    // parameter int = 0 ")
        f.write("\n) (\n")
        f.write("    input logic CLK,\n")
        f.write("    input logic RST,\n")
        f.write(f"    input logic [{input_count-1}:0][{round(log2(parameters.params['INPUT_RANGE']))-1}:0] DATA_IN,\n")
        f.write(f"    output logic [{output_count-1}:0] results\n")
        f.write(");\n\n")
        f.write(f"logic [{input_count-1}:0] input_layer_sOUTs;\n")
        f.write(f"{network_stem}_input_layer input_layer (\n")
        f.write("    .CLK(CLK),\n"), 
        f.write("    .RST(RST),\n"),
        f.write("    .DATA_IN(DATA_IN),\n"),
        f.write("    .sOUTs(input_layer_sOUTs)\n")
        f.write(f");\n\n")

        i = 1
        for file in layers_dir.iterdir():
            if "input" in file.stem or "output" in file.stem:
                continue
            f.write(f"logic [{model.fc_layers[i].in_features-1}:0] layer_{i-1}_sOUTs;\n")
            f.write(Path(file.name).stem + f" layer_{i-1} (\n")
            f.write("    .RST(RST),\n") 
            f.write("    .CLK(CLK),\n") 
            if i != 1:
                f.write(f"    .sINs(layer_{i-2}_sOUTs),\n") 
            else:
                f.write("    .sINs(input_layer_sOUTs),\n")
            f.write(f"    .sOUTs(layer_{i-1}_sOUTs)\n")
            f.write(');\n\n')
            i += 1

        f.write(f"logic [{output_count-1}:0] output_layer_sOUTs;\n")
        f.write(f"{network_stem}_output_layer output_layer (\n")
        f.write("    .CLK(CLK),\n"), 
        f.write("    .RST(RST),\n"),
        f.write(f"    .sINs(layer_{i-2}_sOUTs),\n") 
        f.write("    .sOUTs(output_layer_sOUTs)\n")
        f.write(f");\n\n")

        f.write("assign results = output_layer_sOUTs;\n")
        f.write("endmodule")

def parse_model_data(model: Network, file: Path):
    layers_dir = file.parent / Path(file.stem) / Path("layers")
    layers_dir.mkdir(exist_ok=True, parents=True)
    root = file.parent / Path(file.stem)
    input_params = TemplateParams(
        template_file=Path("../modules/templates/lif_input_layer_template.sv"),
        params={}
    )
    generate_input_layer_file(layers_dir, model=model, parameters=input_params)
    hidden_params = TemplateParams(
        template_file=Path("../modules/templates/lif_layer_template.sv"),
        params={}
    )
    generate_layer_files(layers_dir, model=model, parameters=hidden_params)
    output_params = TemplateParams(
        template_file=Path("../modules/templates/lif_output_layer_template.sv"),
        params={}
    )
    generate_output_layer_file(layers_dir=layers_dir, model=model, parameters=output_params)

    generate_network_file(root/file.name, model=model, parameters=TemplateParams(
        params={"INPUT_RANGE": 255}
    ))