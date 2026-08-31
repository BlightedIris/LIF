from collections.abc import Callable
from dataclasses import dataclass
from math import ceil, floor
from pathlib import Path
from typing import Any

import torch
from torch import nn

# Layer Design
from ptsv.classes.primitives.layer import _Layer, _LayerInterface
from ptsv.classes.primitives.masked_linear import MaskedLinear

from ..neurons.neuron.neuron import Neuron


@dataclass
class DecayProto:
    ENTRY_DEPTH: int | Callable
    POTENTIAL_DEPTH: int | Callable
    GATE_DEPTH: int | Callable
    DECAY_DEPTH: int | Callable
    REFRACTORY_POWER_DEPTH: int | Callable
    BIAS_DEPTH: int | Callable
    THRESHOLD_DEPTH: int | Callable


@dataclass
class HiddenLayerInterface(_LayerInterface):
    neuron: Neuron
    linear: MaskedLinear
    name: str
    decay_proto: DecayProto

class BAD_KWARG(Exception):
    def __init__(self, msg, *args: object) -> None:
        super().__init__(*args)
        self.msg = msg

def bad_kwargs(value, param: str):
    raise BAD_KWARG(f"BAD KWARG:\nPARAM: {param}\nVALUE: {value}")


class HiddenLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        # TODO typecheck
        super().__init__()
        if isinstance(kwargs.get("interface"), HiddenLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count = kwargs.get("neuron_count",BAD_KWARG("neuron_count NOT PROVIDED!"))
            sparsity = kwargs.get("sparsity",BAD_KWARG("sparsity NOT PROVIDED!"))
            in_features = kwargs.get("in_features",BAD_KWARG("in_features NOT PROVIDED!"))
            inhibition = kwargs.get("inhibition", False)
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
                io=[],
                params=[],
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

    # BRAM packing in bits, must match decay_proto.sv's protocol contract:
    # Address 1: { potential(24), pad, synapse_count(12) }
    # Address 2: { gate(18), threshold(18) }
    # Address 3: { bias(12), decay(12), refractory_period(12) }
    # Address 4+: { weight(8), index(10), weight(8), index(10) }
    B_ENTRY = 36
    B_POTENTIAL = 24
    B_SYNAPSE_COUNT = 12
    B_GATE = 18
    B_THRESHOLD = 18
    B_DECAY = 12
    B_REFRACTORY_PERIOD = 12
    B_BIAS = 12
    B_WEIGHT = 8
    B_INDEX = 10

    def create_weight_file(self, export_path: Path) -> Any:
        # NOTE: assumes that the weights of the network have been turned into integers

        def field(value: int, width: int) -> int:
            return int(value) & ((1 << width) - 1)

        def entry(word: int) -> str:
            # $readmemh entries: plain hex digits, no 0x prefix
            return format(word, f"0{ceil(self.B_ENTRY / 4)}x") + "\n"

        with open(export_path, "w+") as f:
            for neuron_idx in range(self.interface.neuron_count):
                weights = self.linear.weights[neuron_idx]
                indices = weights.nonzero(as_tuple=True)[0]
                synapse_count = len(indices)
                decay = int(self.neuron.decay[neuron_idx].item())
                refractory_period = int(self.neuron.refractory_power[neuron_idx].item())
                bias = int(self.linear.biases[neuron_idx].sum().item())
                gate = int(self.neuron.gate[neuron_idx].item())
                threshold = int(self.neuron.threshold[neuron_idx].item())
                potential = 0

                address_1 = (field(potential, self.B_POTENTIAL) << 12) | field(
                    synapse_count, self.B_SYNAPSE_COUNT
                )
                f.write(entry(address_1))

                address_2 = (field(gate, self.B_GATE) << 18) | field(
                    threshold, self.B_THRESHOLD
                )
                f.write(entry(address_2))

                address_3 = (
                    (field(bias, self.B_BIAS) << 24)
                    | (field(decay, self.B_DECAY) << 12)
                    | field(refractory_period, self.B_REFRACTORY_PERIOD)
                )
                f.write(entry(address_3))

                # Pack two (weight, source index) pairs into each address
                for i in range(0, synapse_count, 2):
                    index_1 = int(indices[i].item())
                    weight_1 = int(weights[index_1].item())
                    if i + 1 < synapse_count:
                        index_2 = int(indices[i + 1].item())
                        weight_2 = int(weights[index_2].item())
                    else:
                        index_2 = 0
                        weight_2 = 0

                    weight_address = (
                        (field(weight_1, self.B_WEIGHT) << 28)
                        | (field(index_1, self.B_INDEX) << 18)
                        | (field(weight_2, self.B_WEIGHT) << 10)
                        | field(index_2, self.B_INDEX)
                    )
                    f.write(entry(weight_address))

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

    {self.generate_cores(core_count, weights, layer_index)};

endmodule
"""
        f.write(string)
        return
