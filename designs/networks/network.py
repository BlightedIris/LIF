import torch
from pathlib import Path
from ptsv.classes.primitives import _NetworkInterface, _Network
from ptsv import SvIO, SvParameter, make_module_header
from dataclasses import dataclass
from ..layers.input_layer import InputLayer, InputLayerInterface
from ..layers.hidden_layer import HiddenLayer, HiddenLayerInterface

LAYERS = [InputLayer(interface=InputLayerInterface("", [], [], None, 0 , 0 ,0 ,0)),
          HiddenLayer(interface=HiddenLayerInterface("", [], [], None, 0 , 0 ,0 ,0))]
IN_NEURONS = 784
OUTPUT_C = 10

@dataclass
class NetworkInterface(_NetworkInterface):
    name = "network",
    sv = None
    layers: list[InputLayer|HiddenLayer] = LAYERS,
    parameters=[
                    SvParameter(type="int", name="IN_NEURONS", value=IN_NEURONS),
                    SvParameter(type="int", name="INPUT_VALUE_RANGE", value=255),
                    SvParameter(type="int", name="OUTPUT_C", value=OUTPUT_C)
                ],
    io=[
                    SvIO(io_type="input", name="CLK", size="logic"),
                    SvIO(io_type="input", name="RST", size="logic"),
                    SvIO(io_type="input", name="DATA_IN", size="[$clog2(INPUT_VALUE_RANGE)+1:0]", unpacked_size="[0:IN_NEURONS]"),
                    SvIO(io_type="output", name="sOUTs", size=f"logic [{OUTPUT_C-1}:0]")
                ]

class Network(_Network):
    def __init__(
        self,
        interface: NetworkInterface
    ):
        super().__init__()
        self.interface = interface

    def forward(self, spikes: torch.Tensor, states: list[torch.Tensor]):
        new_states = []
        current_spikes = spikes

        for layer, state in zip(self.interface.layers, states):
            current_spikes, new_state = layer(current_spikes, state)
            new_states.append(new_state)

        return current_spikes, new_states
   
    def clear_spikes(self):
        for layer in self.interface.layers:
            if hasattr(layer, 'prev_spikes'):
                layer.prev_spikes = None

    def generate_network(self, export_dir: Path, network_name: str):
        layers_dir = export_dir / "layers"
        layers_dir.mkdir(parents=True, exist_ok=True)
        weights_dir = export_dir / "weights"
        weights_dir.mkdir(parents=True, exist_ok=True)

        with open(export_dir / (network_name+".sv"), "+w") as f:
            header = make_module_header(
                name=self.interface.name,
                parameters=self.interface.parameters,
                io=self.interface.io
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
