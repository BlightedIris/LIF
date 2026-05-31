from scripts.network import Network, MaskedLinear
from scripts.neuron import Neuron
from pathlib import Path
from .classes.template_params import TemplateParams
from .layers import generate_input_layer_file, generate_layer_files, generate_output_layer_file
from typing import Union, cast
import torch.nn as nn
from math import log2
import torch


def generate_network_file(file: Path, model: Network, parameters: TemplateParams):
    input_count = cast(Union[nn.Linear, MaskedLinear], model.fc_layers[0]).in_features
    output_count = cast(Neuron, model.lif_layers[-1]).threshold.shape[0]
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
        f.write("    .CLK(CLK),\n")
        f.write("    .RST(RST),\n")
        f.write("    .DATA_IN(DATA_IN),\n")
        f.write("    .sOUTs(input_layer_sOUTs)\n")
        f.write(");\n\n")

        i = 1
        for file in layers_dir.iterdir():
            if "input" in file.stem or "output" in file.stem:
                continue
            f.write(f"logic [{cast(Union[nn.Linear, MaskedLinear], model.fc_layers[i]).in_features-1}:0] layer_{i-1}_sOUTs;\n")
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
        f.write("    .CLK(CLK),\n")
        f.write("    .RST(RST),\n")
        f.write(f"    .sINs(layer_{i-2}_sOUTs),\n")
        f.write("    .sOUTs(output_layer_sOUTs)\n")
        f.write(");\n\n")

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

def main(file: Path, model: Network):
    model.eval()
    parse_model_data(file=file, model=model)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(prog="|PTSV|",
                                       description="A python package that takes in PyTorch training data" \
                                       "and converts it to a SV circuit.",
                                       epilog="P(ython) T(o) S(ystem) V(erilog)")
    
    parser.add_argument(
        "-o", "--output",
        required=True,
        type=str,
        nargs=1,
        help="The path to export to."
    )

    parser.add_argument(
        "-n", "--name",
        required=True,
        type=str,
        nargs=1,
        help="The name of the network."
    )

    parser.add_argument(
        "-w", "--weigths",
        required=True,
        type=str,
        nargs=1,
        help="The path to the weight file to load."
    )

    args = parser.parse_args()

    main(file=Path(args.ouptut)/args.name, model=torch.load(args.weights))