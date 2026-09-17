from collections.abc import Callable
from dataclasses import dataclass, field
from math import ceil
from pathlib import Path
from typing import Any

import torch

# Layer Design
from ptsv.classes.primitives.layer import LayerHookup, _Layer, _LayerInterface
from ptsv.classes.primitives.masked_linear import MaskedLinear
from torch import nn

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
    core_count: int = 1


class BAD_KWARG(Exception):
    def __init__(self, msg, *args: object) -> None:
        super().__init__(*args)
        self.msg = msg

class TooManySources(Exception):
    """More source neurons than a synapse index can address."""


@dataclass
class NeuronRecord:
    """One neuron's configuration exactly as the hardware will read it."""

    potential: int
    synapse_count: int
    gate: int
    threshold: int
    bias: int
    decay: int
    refractory_period: int
    synapses: list[tuple[int, int]] = field(default_factory=list)

    # TODO: Naming reverted to the old scheme (memory_address_count -> word_count) to get the
    # pipeline green again. The rename to the memory-oriented names was applied as a
    # blunt find/replace and mangled identifiers on the way through (words became
    # memory_addresss), and it missed word_count in the benches, which broke deploy.
    # Redo it properly when picking this back up: hidden_layer.py,
    # designs/layers/test/hidden_layer/tb.py, designs/networks/test/network/tb.py
    # and docs/{handover,network}.md all have to move together.
    @property
    def word_count(self) -> int:
        # 3 header words, then two synapses per word. A neuron with no
        # synapses still gets one (empty) weight word, because decay_proto
        # consumes exactly one when connection_count is zero.
        return 3 + max(1, ceil(len(self.synapses) / 2))


class HiddenLayer(_Layer):
    def __init__(self, **kwargs) -> None:
        # TODO typecheck
        super().__init__()
        if isinstance(kwargs.get("interface"), HiddenLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count = kwargs.get(
                "neuron_count", BAD_KWARG("neuron_count NOT PROVIDED!")
            )
            sparsity = kwargs.get("sparsity", BAD_KWARG("sparsity NOT PROVIDED!"))
            in_features = kwargs.get(
                "in_features", BAD_KWARG("in_features NOT PROVIDED!")
            )
            inhibition = kwargs.get("inhibition", False)
            core_count = kwargs.get("core_count", 1)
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
                decay_proto=DecayProto(
                    ENTRY_DEPTH=36,
                    POTENTIAL_DEPTH=24,
                    GATE_DEPTH=18,
                    DECAY_DEPTH=12,
                    REFRACTORY_POWER_DEPTH=12,
                    BIAS_DEPTH=12,
                    THRESHOLD_DEPTH=18,
                ),
                core_count=core_count,
            )

        self.set_core_count(self.interface.core_count)

        self.linear = self.interface.linear
        self.neuron = self.interface.neuron

    def set_core_count(self, core_count: int) -> None:
        """Tell the layer how many neuron_calc cores to spread itself over.

        A hidden layer does not need the cores to divide neatly: the neurons
        are handed out as evenly as they go and the first `remainder` cores
        take one extra, so 10 neurons over 3 cores becomes 4/3/3.
        """
        if core_count < 1:
            raise ValueError(f"A layer needs at least one core, got {core_count}")
        if core_count > self.interface.neuron_count:
            raise ValueError(
                f"{core_count} cores for {self.interface.neuron_count} neurons "
                "would leave a core with nothing to do."
            )
        self.interface.core_count = core_count

    @property
    def core_count(self) -> int:
        return self.interface.core_count

    @property
    def neurons_per_core(self) -> list[int]:
        """How many neurons each core owns, longest first."""
        count = self.interface.neuron_count
        cores = self.interface.core_count
        base, remainder = divmod(count, cores)
        return [base + (1 if core < remainder else 0) for core in range(cores)]

    @property
    def core_ranges(self) -> list[tuple[int, int]]:
        """[start, stop) neuron index owned by each core."""
        ranges = []
        start = 0
        for size in self.neurons_per_core:
            ranges.append((start, start + size))
            start += size
        return ranges

    @property
    def spike_count(self) -> int:
        return self.interface.in_features + (
            self.interface.neuron_count if self.interface.inhibition else 0
        )

    def forward(
        self, spikes: torch.Tensor, state: torch.Tensor, quantised = False
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if quantised:
            linear = self.linear.detached().int()
            input_currents = linear(spikes)
        else:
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
        if quantised:
            return spikes, new_membrane_potential.int()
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

    @staticmethod
    def clamp(value, width: int) -> int:
        """Fit a trained value into an unsigned field."""
        return max(0, min(int(value), (1 << width) - 1))

    @staticmethod
    def clamp_signed(value, width: int) -> int:
        """Fit a trained value into a two's complement field of width-1 length."""
        limit = 1 << (width - 1)
        return max(-limit, min(int(value), limit - 1))

    # TODO: Naming reverted to the old scheme (_neuron_data -> _records) to get the
    # pipeline green again. The rename to the memory-oriented names was applied as a
    # blunt find/replace and mangled identifiers on the way through (words became
    # memory_addresss), and it missed word_count in the benches, which broke deploy.
    # Redo it properly when picking this back up: hidden_layer.py,
    # designs/layers/test/hidden_layer/tb.py, designs/networks/test/network/tb.py
    # and docs/{handover,network}.md all have to move together.

    def _records(self) -> list[NeuronRecord]:
        """Decode this layer's trained parameters into hardware records."""
        # TODO: I think this is an interesting place to assert this but I think
        # it is necessary to identify a better way of verifying memory programatically
        # We need to come up with a way of doing something like a param by param
        # test between the network and the architecture

        limit = 1 << self.B_INDEX
        if self.spike_count > limit:
            raise TooManySources(
                f"{self.spike_count} source neurons need more than "
                f"{self.B_INDEX} index bits (max {limit}). Widen B_INDEX and "
                "the weight word packing in decay_proto.sv together."
            )

        mask = self.linear.mask.detach().cpu()
        weights = self.linear.weights.detach().cpu() * mask
        biases = self.linear.biases.detach().cpu()
        inhib = self.inhib.detach().cpu()

        records = []
        for neuron_idx in range(self.interface.neuron_count):
            row = weights[neuron_idx]
            synapses = [
                (int(source), self.clamp_signed(row[source].item(), self.B_WEIGHT))
                for source in row.nonzero(as_tuple=True)[0].tolist()
            ]

            if self.interface.inhibition:
                # Recurrent inhibition lives above the previous layer's
                # neurons in the spike vector, so it is just another synapse
                # as far as the hardware is concerned.
                inhib_row = inhib[neuron_idx]
                synapses += [
                    (
                        self.interface.in_features + int(source),
                        self.clamp_signed(inhib_row[source].item(), self.B_WEIGHT),
                    )
                    for source in inhib_row.nonzero(as_tuple=True)[0].tolist()
                ]

            records.append(
                # TODO: (CONTINUATION) - I think it might be here; We make an explicit
                # declaration of what the memory layout limitations are
                # if we have to clamp the values at any point, we should probably flag that
                # as part of our workflows/logs
                NeuronRecord(
                    potential=0,
                    synapse_count=self.clamp(len(synapses), self.B_SYNAPSE_COUNT),
                    gate=self.clamp(self.neuron.gate[neuron_idx].item(), self.B_GATE),
                    threshold=self.clamp(
                        self.neuron.threshold[neuron_idx].item(), self.B_THRESHOLD
                    ),
                    bias=self.clamp_signed(biases[neuron_idx].sum().item(), self.B_BIAS),
                    decay=self.clamp(self.neuron.decay[neuron_idx].item(), self.B_DECAY),
                    refractory_period=self.clamp(
                        self.neuron.refractory_power[neuron_idx].item(),
                        self.B_REFRACTORY_PERIOD,
                    ),
                    synapses=synapses,
                )
            )
        return records

    # TODO: Naming reverted to the old scheme (_memory_addresses -> _words) to get the
    # pipeline green again. The rename to the memory-oriented names was applied as a
    # blunt find/replace and mangled identifiers on the way through (words became
    # memory_addresss), and it missed word_count in the benches, which broke deploy.
    # Redo it properly when picking this back up: hidden_layer.py,
    # designs/layers/test/hidden_layer/tb.py, designs/networks/test/network/tb.py
    # and docs/{handover,network}.md all have to move together.
    def _words(self, record: NeuronRecord) -> list[int]:
        """Render one record as the bram words the hardware streams."""

        def entry(value: int, width: int) -> int:
            return int(value) & ((1 << width) - 1)

        words = [
            (entry(record.potential, self.B_POTENTIAL) << 12)
            | entry(record.synapse_count, self.B_SYNAPSE_COUNT),
            (entry(record.gate, self.B_GATE) << 18)
            | entry(record.threshold, self.B_THRESHOLD),
            (entry(record.bias, self.B_BIAS) << 24)
            | (entry(record.decay, self.B_DECAY) << 12)
            | entry(record.refractory_period, self.B_REFRACTORY_PERIOD),
        ]

        # Pack two (weight, source index) pairs into each address. An empty
        # second slot is a weight of zero, which contributes nothing whatever
        # the paired index does.
        pairs = record.synapses or [(0, 0)]
        for i in range(0, len(pairs), 2):
            index_1, weight_1 = pairs[i]
            index_2, weight_2 = pairs[i + 1] if i + 1 < len(pairs) else (0, 0)
            words.append(
                (entry(weight_1, self.B_WEIGHT) << 28)
                | (entry(index_1, self.B_INDEX) << 18)
                | (entry(weight_2, self.B_WEIGHT) << 10)
                | entry(index_2, self.B_INDEX)
            )
        return words

    def _to_memh(self, words: list[int]) -> str:
        # one hex = 4 bits so entry in hex is B_ENTRY/4 hex wide
        digits = ceil(self.B_ENTRY / 4)
        return "".join(format(word, f"0{digits}x") + "\n" for word in words)

    def create_weight_files(self, export_dir: Path, layer_index: int = 0) -> list[Path]:
        """Cut the layer's weights into one file per core."""
        export_dir = Path(export_dir) / f"layer_{layer_index}"
        export_dir.mkdir(parents=True, exist_ok=True)

        records = self._records()
        paths = []
        for core, (start, stop) in enumerate(self.core_ranges):
            words = [
                word for record in records[start:stop] for word in self._words(record)
            ]
            path = export_dir / f"core_{core}.hex"
            path.write_text(self._to_memh(words))
            paths.append(path)
        return paths

    def core_address_counts(self) -> list[int]:
        """Words in each core's weight file, i.e. its bram's ADDR_COUNT."""
        records = self._records()
        return [
            sum(record.word_count for record in records[start:stop])
            for start, stop in self.core_ranges
        ]

    # ------------------------------------------------------------------
    # reference model
    # ------------------------------------------------------------------

    def reference_step(self, spikes: torch.Tensor, states: torch.Tensor):
        mask = (1 << self.B_POTENTIAL) - 1
        spikes, new_states = self.forward(spikes, states, True)
        new_states = torch.clamp(new_states, min=0, max=new_states)

        new_states &= mask
        return spikes, new_states

    def reference_step_1(
        self, spikes: list[int], potentials: list[int] | None = None
    ) -> tuple[list[int], list[int]]:
        """Integer twin of one hardware timestep for this layer."""
        records = self._records()
        if potentials is None:
            potentials = [record.potential for record in records]

        mask = (1 << self.B_POTENTIAL) - 1
        out_spikes = []
        new_potentials = []

        # TODO: This should be generalised/inferred from what happens in the forward function.
        # To repeat this here is just a nice way of making things get out of sync
        # the way that should be done is by exposing from the "forward" function whatever this function exposes
        # as properties from the class. That way this becomes redundant and those properties can be used accross
        # testing for other purposes
        # maybe the solution is to create a "quantize" function that takes in the params of the layer, quantises them
        # And then we run the neuron's forward function through them?

        for record, current_potential in zip(records, potentials):
            if current_potential > record.threshold:
                # The spike was visible last step; carry the surplus forward.
                new = current_potential - record.threshold
            else:
                if current_potential < record.gate:
                    base = (
                        current_potential
                        + ((record.gate - current_potential) >> record.refractory_period)
                        + record.bias
                    )
                else:
                    base = current_potential - ((current_potential - record.gate) >> record.decay) + record.bias

                weight_sum = sum(
                    weight
                    for source, weight in record.synapses
                    if source < len(spikes) and spikes[source]
                )
                new = base + weight_sum

                # No such thing as a negative potential in hardware land
                new = max(0, new)

            new &= mask
            out_spikes.append(int(new >= record.threshold))
            new_potentials.append(new)

        return out_spikes, new_potentials

    # ------------------------------------------------------------------
    # generation
    # ------------------------------------------------------------------
    # TODO: Does this reeeaally need to be a function? I mean, can the network not say
    # what the layer should be called?
    def module_name(self, layer_index: int = 0) -> str:
        """What the generated module is called."""
        return f"layer_{layer_index}"

    def generate_cores(self, weights_dir: Path, layer_index: int) -> str:
        """Instantiate one neuron_calc per core, each with its own slice.

        Written out one by one rather than with a generate loop: Quartus does
        not accept genvar, and the cores differ anyway once the neurons do not
        divide evenly.
        """
        proto = self.interface.decay_proto
        weights_dir = Path(weights_dir) / f"layer_{layer_index}"
        address_counts = self.core_address_counts()

        string = ""
        for core, ((start, stop), addr_count) in enumerate(
            zip(self.core_ranges, address_counts)
        ):
            init_data = (weights_dir / f"core_{core}.hex").as_posix()
            string += f"""
  neuron_calc #(
      .PREV_LAYER_NEURON_COUNT({self.spike_count}),
      .NEURON_COUNT({stop - start}),
      .ADDR_COUNT({addr_count}),
      .ADDR_WIDTH({proto.ENTRY_DEPTH}),
      .INIT_DATA("{init_data}"),
      .ENTRY_DEPTH({proto.ENTRY_DEPTH}),
      .POTENTIAL_DEPTH({proto.POTENTIAL_DEPTH}),
      .GATE_DEPTH({proto.GATE_DEPTH}),
      .DECAY_DEPTH({proto.DECAY_DEPTH}),
      .REFRACTORY_POWER_DEPTH({proto.REFRACTORY_POWER_DEPTH}),
      .BIAS_DEPTH({proto.BIAS_DEPTH}),
      .THRESHOLD_DEPTH({proto.THRESHOLD_DEPTH}),
      .CONNECTION_DEPTH({self.B_SYNAPSE_COUNT}),
      .WEIGHT_DEPTH({self.B_WEIGHT}),
      .INDEX_DEPTH({self.B_INDEX}),
      .WRITE_FIFO_DEPTH(WriteFifoDepth)
  ) core_{core} (
      .clk(clk),
      .rst(core_reset),
      .sINs(spikes),
      .sOUTs(core_spikes[{stop - 1}:{start}]),
      .ready(core_ready[{core}])
  );
"""
        return string

    def create_layer_file(
        self,
        export_path: Path = Path(),
        layer_index: int = 0,
        weights: Path = Path(),
        **kwargs,
    ) -> Any:
        """Emit `layer_<n>.sv`: the cores plus the handshake around them."""
        # HACK: Maybe templates would be good afterall? I hate this crap
        # of having this whole thing in a python string...
        # TODO: Implement a template for this.
        interface = self.interface
        spike_source = "{sOUTs, sINs}" if interface.inhibition else "sINs"
        split = "/".join(str(n) for n in self.neurons_per_core)

        string = f"""
// {interface.neuron_count} neurons over {self.core_count} core(s): {split}.
module layer_{layer_index} #(
    parameter int WriteFifoDepth = 4
) (
    input logic clk,
    input logic rst,
    input logic start,

    input logic [{interface.in_features - 1}:0] sINs,

    output logic [{interface.neuron_count - 1}:0] sOUTs,
    output logic done
);

  localparam int CoreCount = {self.core_count};

  // The vector the cores index into with their synapse indices.
  logic [{self.spike_count - 1}:0] spikes;
  logic [{interface.neuron_count - 1}:0] core_spikes;
  logic [CoreCount-1:0] core_ready;

  logic core_rst;
  logic core_reset;
  logic running;

  // Held in reset between timesteps, so a core only runs when asked to.
  assign core_reset = rst || core_rst;
  assign done = !running;

  always_ff @(posedge clk) begin
    if (rst) begin
      spikes   <= '0;
      core_rst <= 1'b1;
      running  <= 1'b0;
      sOUTs    <= '0;
    end else if (!running) begin
      core_rst <= 1'b1;
      if (start) begin
        spikes  <= {spike_source};
        running <= 1'b1;
      end
    end else begin
      // core_rst falls one cycle after start, which is also the cycle the
      // latched spike vector becomes visible. Waiting for it to fall before
      // trusting core_ready keeps the pass from ending before it began.
      core_rst <= 1'b0;
      if (!core_rst && &core_ready) begin
        running <= 1'b0;
        sOUTs   <= core_spikes;
      end
    end
  end
{self.generate_cores(weights, layer_index)}
endmodule
"""
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(string)
        return export_path

    def instantiate_layer(self, *args, **kwargs) -> LayerHookup:
        index = kwargs["index"]
        source = kwargs.get("source", "'0")
        module = f"layer_{index}"

        declarations = (
            f"  logic [{self.interface.neuron_count - 1}:0] layer_{index}_spikes;\n"
            f"  logic layer_{index}_done;\n"
        )
        instantiation = f"""  {module} {module}_inst (
      .clk(clk),
      .rst(rst),
      .start(layer_start[{index}]),
      .sINs({source}),
      .sOUTs(layer_{index}_spikes),
      .done(layer_{index}_done)
  );
"""
        return LayerHookup(
            index=index,
            module=module,
            neuron_count=self.interface.neuron_count,
            declarations=declarations,
            instantiation=instantiation,
            spikes=f"layer_{index}_spikes",
            done=f"layer_{index}_done",
            start=f"layer_start[{index}]",
            top_ports=[],
        )
