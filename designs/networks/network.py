import torch
from pathlib import Path
from ptsv.classes.primitives import _NetworkInterface, _Network
from ptsv import SvIO, SvParameter, make_module_header
from dataclasses import dataclass

from designs.layers.input_layer import InputLayer
from designs.layers.hidden_layer import HiddenLayer
import torch.nn as nn


IN_NEURONS = 784
OUTPUT_C = 10

PARAMS = [
    SvParameter(type="int", name="IN_NEURONS", value=IN_NEURONS),
    SvParameter(type="int", name="INPUT_VALUE_RANGE", value=255),
    SvParameter(type="int", name="OUTPUT_C", value=OUTPUT_C)
]

IO =[
    SvIO(io_type="input", name="CLK", size="logic"),
    SvIO(io_type="input", name="RST", size="logic"),
    SvIO(io_type="input", name="DATA_IN", size="[$clog2(INPUT_VALUE_RANGE)+1:0]", unpacked_size="[0:IN_NEURONS]"),
    SvIO(io_type="output", name="sOUTs", size=f"logic [{OUTPUT_C-1}:0]")
]

@dataclass
class NetworkInterface(_NetworkInterface):
    ...

class Network(_Network):
    def __init__(self, **kwargs):
        super().__init__()
        if isinstance(kwargs.get("interface"), NetworkInterface):
            self.interface = kwargs["interface"]
        else:
            self.interface = NetworkInterface(
                name="network",
                sv = None,
                io = IO,
                params= PARAMS,
                layers=[
                    InputLayer(
                        neuron_count=IN_NEURONS,
                        input_range=255,
                        inhibition=True
                    ),
                    HiddenLayer(
                        neuron_count=300,
                        sparsity=0.1,
                        in_features=IN_NEURONS
                    ),
                    HiddenLayer(
                        neuron_count=300,
                        sparsity=0.1,
                        in_features=300
                    ),
                    HiddenLayer(
                        neuron_count=10,
                        sparsity=0.1,
                        in_features=300,
                        inhibition=True
                    )
                ]
            )
        self.layers = nn.ModuleList(self.interface.layers)

    def forward(self, spikes: torch.Tensor, states: list[torch.Tensor]):
        new_states = []
        current_spikes = spikes

        for layer, state in zip(self.layers[1:], states):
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

        # with open(export_dir / (network_name+".sv"), "+w") as f:
        #     header = make_module_header(
        #         name=self.interface.name,
        #         parameters=self.interface.params,
        #         io=self.interface.io
        #     )

        #     self.interface.layers[0].create_layer_file(
        #         export_path=layers_dir
        #     )
        #     f.write(header+"\n")
        #     f.write(
        #         f"\tlogic [{self.interface.layers[0].linear.in_features - 1}:0] input_layer_outputs = '0;\n"
        #     )
        #     f.write(self.interface.layers[0].instantiate_layer())
        #     f.write("\n")
        #     i = 0
        #     for i, layer in enumerate(self.interface.layers):
        #         layer.create_weight_file(export_dir / "weights" / f"hidden_layer_{i}.hex")
        #         layer.create_layer_file(
        #             export_path=export_dir / "layers" / f"hidden_layer_{i}.sv"
        #         )
        #         f.write(layer.instantiate_layer(layer_index=i))
        #         f.write("\n")

        #     f.write(f"\tassign sOUTs = layer_{i}_output;\n")
        #     f.write("endmodule\n")

        for i, layer in enumerate(self.interface.layers):
            layer.create_weight_file(export_path=Path(export_dir)/"weights"/f"layer_{i}.hex")
            
