from neuron import Neuron, NeuronState, NeuronInterface, InstantiateNeuronIO, InstantiateNeuronParams
import torch
from torch import nn as nn
from ptsv import build_random_mask, make_module_header
from ptsv.classes.masked_linear import MaskedLinear
from pathlib import Path
from ptsv import SvIO, SvParameter, Layer
from dataclasses import dataclass

@dataclass
class InstantiateHiddenLayerParams:
    N_NEURONS: int | str
    PREV_lAYER_OUTPUTS: int | str
    WEIGHT_PATH: Path | str
    B_DEPTH: int | str

@dataclass
class InstantiateHiddenLayerIO:
    sINs: str
    sOUTs: str
    CLK: str = "CLK"
    RST: str = "RST"

@dataclass
class HiddenLayerInterface:
    name: str
    params: InstantiateHiddenLayerParams | None
    io: InstantiateHiddenLayerIO

class HiddenLayer(nn.Module):
    def __init__(self, layer_params: Layer):
        super().__init__()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.neuron_count = layer_params.neuron_count
        self.lif = Neuron(
            gate=torch.full((layer_params.neuron_count,), 1, dtype=torch.float32)
            * torch.rand(layer_params.neuron_count,),
            threshold=torch.full((layer_params.neuron_count,), 1, dtype=torch.float32)
            * torch.rand(layer_params.neuron_count),
            decay=torch.full((layer_params.neuron_count,), 1, dtype=torch.float32)
            * torch.rand(layer_params.neuron_count),
            refractory_power=torch.full(
                (layer_params.neuron_count,), 1, dtype=torch.float32
            )
            * torch.rand(layer_params.neuron_count),
        )
        self.weights = MaskedLinear(
            in_features=layer_params.in_features,
            out_features=layer_params.neuron_count,
            mask=build_random_mask(
                layer_params.in_features,
                layer_params.neuron_count,
                layer_params.sparsity,
            ),
            bias=True,
            dtype=torch.float32,
        )
        self.inhibs = (
            nn.Parameter(
                torch.rand(layer_params.neuron_count, layer_params.neuron_count)
                * (
                    torch.ones(layer_params.neuron_count, layer_params.neuron_count)
                    - torch.eye(layer_params.neuron_count)
                )
            )
            if layer_params.inhibition
            else nn.Parameter(
                torch.zeros(layer_params.neuron_count, layer_params.neuron_count),
                requires_grad=False,
            )
        )
        self.prev_spikes: torch.Tensor | None = None
    
    def forward(self, spikes: torch.Tensor, state: NeuronState) -> tuple[torch.Tensor, list[NeuronState]]:
        new_membrane_potentials = []
        input_currents = self.weights(spikes)
        prev_spikes = self.prev_spikes
        if (
            prev_spikes is None
            or prev_spikes.shape != state.v.shape
            or prev_spikes.device != state.v.device
            or prev_spikes.dtype != state.v.dtype
        ):
            prev_spikes = torch.zeros_like(state.v)
            self.prev_spikes = prev_spikes

        # Apply per-layer recurrent inhibition from previous timestep spikes.
        state = NeuronState(v=state.v + prev_spikes @ self.inhibs.T)

        # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
        spikes, new_membrane_potential = self.lif(input_currents, state)

        # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential

    def export_layer_hex(self, weight_export_path: Path):
        # Assumes that weight data is correct and only needs to be turned into hex
        # No treatment to be done here!
        sum = 0
        with open(weight_export_path, "+w") as f:
            tens = torch.cat([self.weights.WEIGHTS, self.inhibs], dim=1) if torch.count_nonzero(self.inhibs).item() else self.weights.WEIGHTS
            for neuron in range(self.weights.out_features):
                conn = [
                    str(hex(int(item)))[2:]
                    for item in tens[
                        neuron
                    ]
                    .flatten().tolist()
                ]

                f.write(f"@{sum:04X}\n")
                for val in conn:
                    f.write(val + "\n")
                sum += len(conn)

    def generate_layer_file(
        self,
        export_path: Path,
    ): 
        tens = torch.cat([self.weights.WEIGHTS, self.inhibs], dim=1) if torch.count_nonzero(self.inhibs).item() else self.weights.WEIGHTS
        layer_params = [
            SvParameter(name="N_NEURONS", type="int", value=len(self.weights.WEIGHTS)),
            SvParameter(name="PREV_LAYER_OUTPUTS", type="int", value=self.weights.in_features),
            SvParameter(name="INPUT_TOTAL", type="int", value=torch.count_nonzero(tens).item()),
            SvParameter(name="B_DEPTH", type="int", value=16),
        ]
        layer_io = [
            SvIO(io_type="input", size="logic", name="CLK"),
            SvIO(io_type="input", size="logic", name="RST"),
            SvIO(io_type="input", size="[PREV_LAYER_OUTPUTS-1:0]", name="sINs"),
            SvIO(io_type="output", size="[N_NEURONS-1:0]", name="sOUTs"),
        ]

        header = make_module_header(
            export_path.stem, parameters=layer_params, io=layer_io
        )
        neuron_connections = torch.cat([self.weights.WEIGHTS, self.inhibs], dim=1)

        with open(export_path, "w+") as f:
            f.write(header)
            f.write("\tlogic signed [B_DEPTH-1:0] weights [0:INPUT_TOTAL-1];\n")
            f.write(f'\tinitial $readmemh("{str(
                    (
                        export_path.parent.parent
                        / "weights"
                        / (export_path.stem + ".hex")
                    ).absolute().as_posix()
                )}", weights);\n')
            f.write("\n")
            for neuron, address in enumerate(self.get_neuron_addresses(export_path.parent.parent/"weights"/(export_path.stem+".hex"))):
                print(address)
                f.write(
                    f"\tlogic signed [B_DEPTH-1:0] n{neuron}_w [0:{int(torch.count_nonzero(neuron_connections[neuron]).item()) - 1}];\n"
                )
                f.write(
                    f"\talways_comb for (int i = 0; i < {int(torch.count_nonzero(neuron_connections[neuron]).item())}; i++) n{neuron}_w[i] = weights[{int(address, 16)} + i];\n"
                )
                f.write("\n")
                neuron_params = NeuronInterface(
                    name=f"neuron_{neuron}",
                    params=InstantiateNeuronParams(
                        B_DEPTH="B_DEPTH",
                        BIAS=int(torch.sum(self.weights.BIAS[neuron], dim=0, dtype=torch.float).item()),
                        INPUT_C=int(torch.count_nonzero(neuron_connections[neuron]).item()),
                        THRESH=int(self.lif.THRESH[neuron].item()),
                        GATE=int((self.lif.GATE[neuron]).item()),
                        DECAY=int(self.lif.DECAY[neuron].item()),
                        REFRACTORY_PERIOD=int(self.lif.REFRACTORY_PERIOD[neuron].item()),
                    ),
                    io=InstantiateNeuronIO(
                        sINs="{" + ", ".join(
                            [f"sINs[{i}]" for i, _ in enumerate(self.weights.WEIGHTS[neuron].nonzero())] + 
                            [ f"sOUTs[{i}]" for i, _ in enumerate(self.inhibs[neuron].nonzero())]
                            ) + "}",
                        WEIGHTS=f"n{neuron}_w",
                        sOUT=f"sOUTs[{neuron}]",
                    ),
                )
                f.write(neuron_params.instantiate_neuron())
                f.write("\n")
            f.write("endmodule")

    def get_neuron_addresses(self, weight_file):
        with open(weight_file, "r") as f:
            yield from (line.strip()[1:] for line in f if line.strip().startswith("@"))


    def instantiate_layer(self, hidden_layer_params: HiddenLayerInterface):
        return f"\thidden_{hidden_layer_params.name} {hidden_layer_params.name}(\n"\
               f"\t\t.CLK({hidden_layer_params.io.CLK}),\n"\
               f"\t\t.RST({hidden_layer_params.io.RST}),\n"\
               f"\t\t.sINs({hidden_layer_params.io.sINs}),\n"\
               f"\t\t.sOUTs({hidden_layer_params.io.sOUTs})\n"\
                "\t);\n"