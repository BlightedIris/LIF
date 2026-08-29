from dataclasses import dataclass
from math import ceil, floor, log2
from pathlib import Path
from typing import Any

from numpy import core
import torch
from torch.jit import interface
import torch.nn as nn

from ptsv import SvInput, SvOutput, SvParameter

# Layer Design
from ptsv.classes.primitives import neuron
from ptsv.classes.primitives.layer import _Layer, _LayerInterface
from ptsv.classes.primitives.masked_linear import MaskedLinear

from ..neurons.neuron.neuron import Neuron

PARAMS = [
    SvParameter("int", "neuron_count"),
    SvParameter("int", "in_features"),
    SvParameter("int", "b_depth"),
]

IO = [
    SvInput(name="CLK", size="logic", value="CLK"),
    SvInput(name="RST", size="logic", value="RST"),
    SvInput(name="sINs", size="logic [IN_FEATURES:0]"),
    SvOutput(name="sOUTs", size="logic [N_NEURONS-1:0]"),
]


@dataclass
class DecayProto:
    ENTRY_DEPTH: int | callable
    POTENTIAL_DEPTH: int | callable
    GATE_DEPTH: int | callable
    DECAY_DEPTH: int | callable
    REFRACTORY_POWER_DEPTH: int | callable
    BIAS_DEPTH: int | callable
    THRESHOLD_DEPTH: int | callable


@dataclass
class HiddenLayerInterface(_LayerInterface):
    neuron: Neuron
    linear: MaskedLinear
    name: str
    decay_proto: DecayProto


class HiddenLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        # TODO typecheck
        super().__init__()
        if isinstance(kwargs.get("interface"), HiddenLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count: int = kwargs.get("neuron_count")
            sparsity: float = kwargs.get("sparsity")
            in_features: int = kwargs.get("in_features")
            inhibition: bool = kwargs.get("inhibition")

            self.inhib = nn.Parameter(
                torch.zeros(neuron_count, neuron_count), requires_grad=False
            )
            if inhibition:
                self.inhib = nn.Parameter(
                    torch.rand(neuron_count, neuron_count)
                    * (torch.ones(neuron_count, neuron_count) - torch.eye(neuron_count))
                )

            linear: MaskedLinear = MaskedLinear(
                in_features=in_features, out_features=neuron_count, sparsity=sparsity
            )
            neuron: Neuron = Neuron(in_features=in_features, out_features=neuron_count)

            self.interface: HiddenLayerInterface = HiddenLayerInterface(
                io=IO,
                params=PARAMS,
                sv=None,
                sparsity=sparsity,
                in_features=in_features,
                linear=linear,
                neuron=neuron,
                neuron_count=neuron_count,
                inhibition=inhibition,
                name="hidden_layer",
                decay_proto=DecayProto(36, 24, 18, 12, 12, 12, 28),
            )

        self.linear = self.interface.linear
        self.neuron = self.interface.neuron

    def forward(
        self, spikes: torch.Tensor, state: torch.Tensor
    ) -> tuple[torch.Tensor, list[torch.Tensor]]:
        input_currents = self.linear(spikes)
        prev_spikes = self.prev_spikes
        if (
            prev_spikes is None
            or prev_spikes.shape != state.shape
            or prev_spikes.device != state.device
            or prev_spikes.dtype != state.dtype
        ):
            prev_spikes = torch.zeros_like(state)
            self.prev_spikes = prev_spikes

        state = state + prev_spikes @ self.inhib.T

        spikes, new_membrane_potential = self.neuron(input_currents, state)

        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential

    def create_weight_file(self, export_path: Path) -> Any:
        # NOTE: assumes that the weights of the network have been turned into integers

        # BRAM packing in bits
        # Address 1
        # b_synapse_count = 12
        # b_potential = 24
        # Address 2 & 3
        # b_gate = 18
        # b_threshold = 18
        # b_decay = 12
        # b_refractory_period = 12
        # b_bias = 12

        with open(export_path, "w+") as f:
            for neuron_idx in range(self.interface.neuron_count):
                synapse_count = int(
                    self.linear.weights[neuron_idx].count_nonzero().item()
                )
                decay = int(self.neuron.decay[neuron_idx].item())
                refractory_period = int(self.neuron.refractory_power[neuron_idx].item())
                bias = int(self.linear.biases[neuron_idx].sum().item())
                gate = int(self.neuron.gate[neuron_idx].item())
                threshold = int(self.neuron.gate[neuron_idx].item())

                address_1 = format(synapse_count, "012b") + format(0, "024b")
                f.write(hex(int(address_1, 2)) + "\n")

                address_2 = (int(format(gate, "018b")) << 18) | int(
                    format(threshold, "018b"), 2
                )
                f.write(hex(address_2) + "\n")

                address_3 = (
                    (int(format(bias, "012b")) << 24)
                    | (int(format(decay, "012b"), 2) << 12)
                    | int(format(refractory_period, "012b"), 2)
                )
                f.write(hex(address_3) + "\n")
                # Pack two weights at a time into each address
                nonzero_indices = self.linear.weights[neuron_idx].nonzero(as_tuple=True)
                for i in range(0, len(nonzero_indices[0]), 2):
                    weight1 = (
                        self.linear.weights[neuron_idx][nonzero_indices[0][i]].item()
                        if i < len(nonzero_indices[0])
                        else 0
                    )
                    weight2 = (
                        self.linear.weights[neuron_idx][
                            nonzero_indices[0][i + 1]
                        ].item()
                        if i + 1 < len(nonzero_indices[0])
                        else 0
                    )
                    packed_weight1 = (int(format(int(weight1), "08b"), 2) << 10) | int(
                        format(i, "010b"), 2
                    )
                    packed_weight2 = (int(format(int(weight2), "08b"), 2) << 10) | int(
                        format(i + 1, "010b"), 2
                    )
                    weight_address = (
                        int(format(packed_weight1, "018b"), 2) << 18
                    ) | int(format(packed_weight2, "018b"), 2)
                    f.write(hex(weight_address) + "\n")

    def instantiate_layer(self, **kwargs) -> str:
        string = f"\tlogic [{self.interface.neuron_count - 1}:0] layer_{
            kwargs['layer_index']
        }_output = '0;\n"
        string += "\thidden_layer #(\n"
        for parameter in self.interface.params:
            string += parameter.match() + ""
        return string

    def generate_cores(self, core_count: int, weights: Path, layer_index: int):
        # TODO: Dynamic weight packing should obbey this:
        # .CONNECTION_DEPTH({ceil(log2(self.linear.weights.nonzero()))}),
        # .WEIGHT_DEPTH({ceil(log2(self.linear.weights.max()))}),
        # .INDEX_DEPTH({ceil(log2(self.linear.weights.nonzero()))}),
        # .ENTRY_DEPTH(WEIGHT_DEPTH+INDEX_DEPTH)
        # And then the module should surf the addresses taking this into account
        # For now we will use hardcoded values...
        string = ""
        for i in range(core_count):
            weight_path = weights / Path(f"layer_{layer_index}") / Path(f"core_{i}.hex")
            neurons_processed = 0
            with open(weight_path) as f:
                addr_count = f.read().splitlines()
                neuron_count = (
                    floor(self.linear.out_features / core_count)
                    if i + 1 < core_count
                    else floor(self.linear.out_features / core_count)
                    + ceil(self.linear.out_features % core_count)
                )
                string += f"""
neuron_calc #(
    .PREV_LAYER_NEURON_COUNT({self.linear.in_features + self.interface.inhibition * self.linear.out_features}),
    .NEURON_COUNT({neuron_count}),
    .ADDR_COUNT({addr_count}),
    .ADDR_WIDTH(36),
    .INIT_DATA({weight_path}),
    .ENTRY_DEPTH(ENTRY_DEPTH),
    .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
    .GATE_DEPTH(GATE_DEPTH),
    .DECAY_DEPTH(DECAY_DEPTH),
    .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
    .BIAS_DEPTH(BIAS_DEPTH),
    .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
    .CONNECTION_DEPTH(12),
    .WEIGHT_DEPTH(8),
    .INDEX_DEPTH(10),
    .WRITE_FIFO_DEPTH(WRITE_FIFO_DEPTH)
) core_{i + 1} (
    .clk(clk),
    .rst(global_neuron_calc_reset),
    .sINs({"sINS" if not self.interface.inhibition else "{sINs," + f"core_{i}.sOUTs" + "}"}),
    .sOUTs(sOUTs[{neuron_count + neurons_processed}-1:{neurons_processed}),
    .ready(ready_states[{i}])
);
"""

            neurons_processed += neuron_count
        return string

    def create_layer_file(
        self,
        export_path: Path = Path(),
        layer_index: int = 0,
        core_count=1,
        weights: Path = Path(),
    ) -> Any:
        with open(export_path, "w+") as f:
            string = f"""
module layer_{layer_index} #(
    parameter int INHIBITION = {int(self.interface.inhibition)},
    parameter int PREV_LAYER_NEURON_COUNT = {self.linear.in_features},
    parameter int NEURON_COUNT = {self.linear.out_features},
    parameter int SPIKE_COUNT = PREV_LAYER_NEURON_COUNT + INHIBITION*NEURON_COUNT-1:0,

    // decay interface
    parameter int ENTRY_DEPTH = {self.interface.decay_proto.ENTRY_DEPTH},
    parameter int POTENTIAL_DEPTH = {self.interface.decay_proto.POTENTIAL_DEPTH},
    parameter int GATE_DEPTH = {self.interface.decay_proto.GATE_DEPTH},
    parameter int DECAY_DEPTH = {self.interface.decay_proto.DECAY_DEPTH},
    parameter int REFRACTORY_POWER_DEPTH = {self.interface.decay_proto.REFRACTORY_POWER_DEPTH},
    parameter int BIAS_DEPTH = {self.interface.decay_proto.BIAS_DEPTH},
    parameter int THRESHOLD_DEPTH = {self.interface.decay_proto.THRESHOLD_DEPTH},

    parameter int CORE_COUNT = {core_count},
    localparam int CoreCountDepth = $clog2(CORE_COUNT) + 1,

    // WRITE_FIFO
    parameter int WRITE_FIFO_DEPTH = 4
) (
    input logic clk,
    rst,
    start,
    input logic [PREV_LAYER_NEURON_COUNT-1:0] sINs,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic ready
);
    logic [CoreCountDepth-1:0] ready_states = '0;
    logic global_neuron_calc_reset = '0;
    logic [NEURON_COUNT-1:0] spikes_out = '0;
    logic [SPIKE_COUNT-1:0] spikes = '0;
    logic [NEURON_COUNT/CORE_COUNT + NEURON_COUNT%CORE_COUNT:0] neurons_per_core;
    assign ready = &ready_states;

    always_ff @(posedge clk) begin
        if (rst) begin
            sOUTs <= '0;
            global_neuron_count_reset <= 1;
            spikes <= '0;
        end else if (start && ready) begin
            global_neuron_count_reset <= 1;
            if (INHIBITION) begin
                spikes[SPIKE_COUNT -: PREV_LAYER_NEURONS] <= sINs;
            end else begin
                spikes <= sINs;
            end
        else if (ready) begin
            if (INHIBITION) begin
                spikes[0 +: NEURON_COUNT] <= sOUTs;
            end
        end else begin
            global_neuron_count_reset <= 0;
        end
    end

    {self.generate_cores(core_count, weights, layer_index)}


endmodule
"""
