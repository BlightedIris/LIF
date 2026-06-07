from pathlib import Path
from ptsv import load_model, CompilerConfig, Template
from logging import getLogger
import re

logger = getLogger(__name__)

def generate_layers(export_dir: Path, modules_folder: Path, model):
    layers = model.init_props.layers
    export_dir.mkdir(parents=True, exist_ok=True)
    for i, layer in enumerate(layers):
        layer_template = Template(Path(layer.sv))
        with open(export_dir/f"layer_{i}.sv", "+w") as f:
            template = open(layer.sv).read()
            lines = []
            for line in template.splitlines():
                if m := re.search(r"PTSV\s*:\s*(.*?\.sv)", line):
                    line = ""
                    neuron_template = Template(modules_folder/m.group(1))
                    for neuron in range(layer.neuron_count):
                        line += neuron_template.generate_module(**{
                            "indentation" : 1,
                            "module_name" : f"neuron_{neuron}",
                            "io_match": layer_template.io,
                            "parameter_match": layer_template.params
                        })
                lines.append(line + "\n")

            for line in lines:
                f.write(line) 
            
                    # The goal here is to be able to do something like
                    # {module_name} #( 
                    #   .PARAM(VALUE)
                    # ) {neuron_x} (
                    #   .IN(IN)
                    # )

                    
                    # for neuron in range(layer.neuron_count):
                    #     f.write(neuron_template)

    
def generate_network_file(file: Path, model):
    layers = model.init_props.layers
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "+w") as f:
        ...



def main(model_path: Path, config: CompilerConfig):
    model = load_model(model_path)
    export_dir = Path(config.export_dir)/config.network_name
    layers_dir = export_dir/"layers"
    modules_folder = Path(config.modules_folder)
    generate_layers(layers_dir, modules_folder, model)
    network_file = export_dir/(config.network_name+".sv")
    generate_network_file(network_file, model)
