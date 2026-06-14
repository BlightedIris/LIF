import torch
import torch.nn as nn
from pathlib import Path
from neuron import NeuronState
from input_neuron import InputLayer
from layer import HiddenLayer, HiddenLayerInterface, InstantiateHiddenLayerIO, InstantiateHiddenLayerParams
import sys
from utils import make_module_header

sys.path.insert(0, "..")
from ptsv import Layer, Props, SvIO, SvParameter


class Network(nn.Module):
    def __init__(
        self,
        layers: list[Layer],
        sparsity: float = -1
    ):
        super().__init__()


        self.init_props = Props(
            **{
                "layers": layers,
                "sparsity": sparsity,
            }
        )

        self.layers = nn.ModuleList(
            [
                HiddenLayer(
                    Layer(
                        inhibition=layer.inhibition,
                        neuron_count=layer.neuron_count,
                        in_features=layer.in_features,
                        sparsity=layer.sparsity,
                    )
                )
                for layer in layers[1:]
            ]
        )

    def forward(self, spikes: torch.Tensor, states: list[NeuronState]):
        new_states = []
        current_spikes = spikes

        for layer, state in zip(self.layers, states):
            current_spikes, new_state = layer(current_spikes, state)
            new_states.append(new_state)

        return current_spikes, new_states
   
    def clear_spikes(self):
        for layer in self.layers:
            if hasattr(layer, 'prev_spikes'):
                layer.prev_spikes = None

    def generate_network(self, export_dir: Path, network_name: str):
        layers_dir = export_dir / "layers"
        layers_dir.mkdir(parents=True, exist_ok=True)
        weights_dir = export_dir / "weights"
        weights_dir.mkdir(parents=True, exist_ok=True)

        with open(export_dir / (network_name+".sv"), "+w") as f:
            header = make_module_header(
                name=network_name,
                parameters=[
                    SvParameter(type="int", name="IN_NEURONS", value=self.layers[0].weights.in_features),
                    SvParameter(type="int", name="INPUT_VALUE_RANGE", value=255),
                    SvParameter(type="int", name="OUTPUT_C", value=self.layers[-1].neuron_count)
                ],
                io=[
                    SvIO(io_type="input", name="CLK", size="logic"),
                    SvIO(io_type="input", name="RST", size="logic"),
                    SvIO(io_type="input", name="DATA_IN", size="[$clog2(INPUT_VALUE_RANGE)+1:0]", unpacked_size="[0:IN_NEURONS]"),
                    SvIO(io_type="output", name="sOUTs", size=f"logic [{self.layers[-1].neuron_count - 1}:0]")
                ]
            )

            InputLayer.create_layer(
                input_range=255,
                input_count=self.layers[0].weights.in_features,
                export_dir=layers_dir
            )
            f.write(header+"\n")
            f.write(
                f"\tlogic [{self.layers[0].weights.in_features - 1}:0] input_layer_outputs = '0;\n"
            )
            f.write(InputLayer.instantiate_layer(DATA_IN="DATA_IN", sOUTs="input_layer_outputs"))
            f.write("\n")
            i = 0
            for i, layer in enumerate(self.layers):
                layer.export_layer_hex(export_dir / "weights" / f"hidden_layer_{i}.hex")
                layer.generate_layer_file(
                    export_path=export_dir / "layers" / f"hidden_layer_{i}.sv"
                )
                f.write(
                    f"\tlogic [{layer.neuron_count-1}:0] layer_{i}_output = '0;\n"
                )
                f.write(layer.instantiate_layer(
                    hidden_layer_params=HiddenLayerInterface(
                        name=f"layer_{i}",
                        params=InstantiateHiddenLayerParams(
                            B_DEPTH=16,
                            N_NEURONS=layer.neuron_count,
                            PREV_lAYER_OUTPUTS=self.layers[i].neuron_count,
                            WEIGHT_PATH=""
                        ),
                        io=InstantiateHiddenLayerIO(
                            sINs=f"layer_{i-1}_output" if i >0 else "input_layer_outputs",
                            sOUTs=f"layer_{i}_output"
                        )
                    )
                ))
                f.write("\n")

            f.write(f"\tassign sOUTs = layer_{i}_output;\n")
            f.write("endmodule\n")


if __name__ == "__main__":
    net = Network(
        [Layer(10, False), Layer(10, False), Layer(10, True), Layer(10, True)],
        sparsity=0.4
    )
