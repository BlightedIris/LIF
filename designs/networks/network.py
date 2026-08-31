from dataclasses import dataclass, field
from pathlib import Path

import torch
from torch import nn

from designs.layers.hidden_layer import HiddenLayer
from designs.layers.input_layer import InputLayer
from ptsv import SvInput, SvOutput, SvParameter
from ptsv.classes.primitives.layer import LayerHookup
from ptsv.classes.primitives import _Network, _NetworkInterface

IN_NEURONS = 784
OUTPUT_C = 10

PARAMS = [
    SvParameter(type="int", name="IN_NEURONS", value=IN_NEURONS),
    SvParameter(type="int", name="INPUT_VALUE_RANGE", value=255),
    SvParameter(type="int", name="OUTPUT_C", value=OUTPUT_C),
]

# The boundary the generated top module presents. The image no longer arrives
# as one wide bus: it is streamed in a word at a time over the refresh port, so
# the host can swap the image being evaluated without rebuilding anything. The
# exact widths depend on the layers, so this is a description rather than the
# thing the generator reads - see _network_source and each layer's
# instantiate_layer for what actually gets written.
IO = [
    SvInput(name="clk", size="logic"),
    SvInput(name="rst", size="logic"),
    SvInput(name="start", size="logic"),
    SvInput(name="load_start", size="logic"),
    SvInput(name="load_valid", size="logic"),
    SvInput(name="load_data", size="logic [ADDR_WIDTH-1:0]"),
    SvOutput(name="load_ready", size="logic"),
    SvOutput(name="image_valid", size="logic"),
    SvOutput(name="sOUTs", size=f"logic [{OUTPUT_C - 1}:0]"),
    SvOutput(name="done", size="logic"),
]


@dataclass
class NetworkInterface(_NetworkInterface): ...


@dataclass
class GeneratedNetwork:
    """Everything a host needs to talk to what was just generated."""

    network: Path
    layers: list[Path]
    weights: list[list[Path]]
    core_counts: list[int]
    # The image refresh contract: how many words of what width the host has to
    # push through load_data to reprogram the image.
    address_width: int
    image_words: int
    output_neurons: int
    include_dirs: list[Path] = field(default_factory=list)


class Network(_Network):
    """A stack of layers, and the sequencer that walks a timestep through them.

    The network owns two things the layers cannot: the order they run in, and
    the connection to the outside world. Everything else - how wide a layer is,
    how many cores it was cut into, what its module is called, which extra
    ports it needs - the network asks the layer for.
    """

    def __init__(self, **kwargs):
        super().__init__()
        if isinstance(kwargs.get("interface"), NetworkInterface):
            self.interface = kwargs["interface"]
        else:
            self.interface = NetworkInterface(
                name=kwargs.get("name", "network"),
                sv=None,
                io=IO,
                params=PARAMS,
                layers=kwargs.get("layers")
                or [
                    InputLayer(
                        neuron_count=IN_NEURONS, input_range=255, inhibition=True
                    ),
                    HiddenLayer(neuron_count=300, sparsity=0.1, in_features=IN_NEURONS),
                    HiddenLayer(neuron_count=300, sparsity=0.1, in_features=300),
                    HiddenLayer(
                        neuron_count=10, sparsity=0.1, in_features=300, inhibition=True
                    ),
                ],
            )

        self.layers = nn.ModuleList(self.interface.layers)

        if kwargs.get("core_counts") is not None:
            self.set_core_counts(kwargs["core_counts"])

    # ------------------------------------------------------------------
    # cores
    # ------------------------------------------------------------------
    def set_core_counts(self, core_counts: int | list[int]) -> None:
        """Say how many computation cores each layer gets.

        One number applies to every layer; a list gives each layer its own.
        The layers decide what that actually means for them - a hidden layer
        shares its neurons out unevenly if it has to, the input layer pads up
        to a whole number per core - so the network only has to pass it on.
        """
        layers = self.interface.layers
        if isinstance(core_counts, int):
            core_counts = [core_counts] * len(layers)

        if len(core_counts) != len(layers):
            raise ValueError(
                f"{len(core_counts)} core counts for {len(layers)} layers. "
                "Pass one number per layer, or a single number for all of them."
            )

        for layer, count in zip(layers, core_counts):
            layer.set_core_count(count)

    @property
    def core_counts(self) -> list[int]:
        return [layer.core_count for layer in self.interface.layers]

    @property
    def input_layer(self) -> InputLayer | None:
        first = self.interface.layers[0]
        return first if isinstance(first, InputLayer) else None

    def forward(self, spikes: torch.Tensor, states: list[torch.Tensor]):
        new_states = []
        current_spikes = spikes

        for layer, state in zip(self.layers[1:], states):
            current_spikes, new_state = layer(current_spikes, state)
            new_states.append(new_state)

        return current_spikes, new_states

    def clear_spikes(self):
        for layer in self.interface.layers:
            if hasattr(layer, "prev_spikes"):
                layer.prev_spikes = None

    # ------------------------------------------------------------------
    # reference model
    # ------------------------------------------------------------------
    def reference_run(self, image, timesteps: int) -> list[list[int]]:
        """Integer twin of the whole network, one entry per timestep.

        Runs the same sequence network.sv does - input layer, then each hidden
        layer in turn, all off the previous layer's spikes from this timestep -
        using each layer's own integer reference. What comes back is the output
        layer's spikes for every timestep, which is what a simulation of the
        generated RTL should produce word for word.
        """
        layers = self.interface.layers
        input_layer = self.input_layer
        if input_layer is None:
            raise TypeError("reference_run needs an InputLayer at the front")

        pixels = input_layer.pad_pixels(input_layer._flatten(image))
        states: list[list[int] | None] = [None] * len(layers)
        history = []

        for _ in range(timesteps):
            spikes, states[0] = input_layer.reference_step(pixels, states[0])
            # The padding neurons are sliced off in the wrapper, so nothing
            # downstream ever sees them.
            spikes = spikes[: input_layer.interface.neuron_count]

            for index, layer in enumerate(layers[1:], start=1):
                fed = spikes
                if layer.interface.inhibition:
                    # The layer's own previous spikes sit above the incoming
                    # ones, matching how split_weights numbered the synapses.
                    previous = getattr(layer, "_reference_spikes", None)
                    if previous is None:
                        previous = [0] * layer.interface.neuron_count
                    fed = spikes + previous

                spikes, states[index] = layer.reference_step(fed, states[index])
                layer._reference_spikes = spikes

            history.append(spikes)

        for layer in layers[1:]:
            layer._reference_spikes = None

        return history

    @staticmethod
    def classify(history: list[list[int]]) -> int:
        """Pick a winner from an output layer's spike train.

        Most spikes wins; ties break towards whichever fired first, which is
        the same "earliest and loudest" reading the training loop uses.
        """
        if not history:
            return -1
        counts = [sum(step[n] for step in history) for n in range(len(history[0]))]
        first = [
            next((t for t, step in enumerate(history) if step[n]), len(history))
            for n in range(len(history[0]))
        ]
        return max(range(len(counts)), key=lambda n: (counts[n], -first[n]))

    # ------------------------------------------------------------------
    # generation
    # ------------------------------------------------------------------
    def _hookups(self) -> list[LayerHookup]:
        """Ask every layer how it wants to be wired in, front to back."""
        hookups: list[LayerHookup] = []
        source = "'0"
        for index, layer in enumerate(self.interface.layers):
            hookup = layer.instantiate_layer(index=index, source=source)
            hookups.append(hookup)
            source = hookup.spikes
        return hookups

    def generate_network(
        self, export_dir: Path, network_name: str = "network"
    ) -> GeneratedNetwork:
        """Write the whole design: weights, one file per layer, and the top.

        Weight files land under `<export_dir>/weights/layer_<n>/`, split per
        core by the layer that owns them, and the generated layer modules point
        their brams straight at those paths.
        """
        export_dir = Path(export_dir)
        layers_dir = export_dir / "layers"
        weights_dir = export_dir / "weights"
        layers_dir.mkdir(parents=True, exist_ok=True)
        weights_dir.mkdir(parents=True, exist_ok=True)

        layer_files = []
        weight_files = []
        for index, layer in enumerate(self.interface.layers):
            weight_files.append(layer.split_weights(weights_dir, layer_index=index))
            # Named after the module it holds: verilator's library search and
            # Quartus both find a module by its file name.
            layer_files.append(
                layer.create_layer_file(
                    export_path=layers_dir / f"{layer.module_name(index)}.sv",
                    layer_index=index,
                    weights=weights_dir,
                )
            )

        network_file = export_dir / f"{network_name}.sv"
        network_file.write_text(self._network_source(network_name))

        input_layer = self.input_layer
        return GeneratedNetwork(
            network=network_file,
            layers=layer_files,
            weights=weight_files,
            core_counts=self.core_counts,
            address_width=input_layer.interface.address_width if input_layer else 0,
            image_words=input_layer.neurons_per_core if input_layer else 0,
            output_neurons=self.interface.layers[-1].interface.neuron_count,
            include_dirs=[layers_dir, *self.source_dirs()],
        )

    @staticmethod
    def source_dirs() -> list[Path]:
        """Where the hand written RTL the generated modules lean on lives.

        Everything here is passed to verilator as a library directory, so the
        generated layers can just name `input_layer`, `neuron_calc` and the
        rest without knowing where they sit in the tree.
        """
        # designs/layers holds no RTL any more - the layer modules are all
        # generated, and land in the export directory instead.
        designs = Path(__file__).resolve().parent.parent
        return [
            designs / "io",
            designs / "neurons" / "components",
            designs / "neurons" / "neuron",
            designs / "neurons" / "input_neuron",
        ]

    def source_files(self) -> list[Path]:
        """Every hand written .sv the generated design instantiates.

        Quartus wants an explicit file list rather than a search path, and it
        is the more honest thing to hand a simulator too.
        """
        return sorted(
            path for directory in self.source_dirs() for path in directory.glob("*.sv")
        )

    def _network_source(self, network_name: str) -> str:
        hookups = self._hookups()
        layer_count = len(hookups)
        input_layer = self.input_layer

        ports = "".join(f"{port}\n" for port in hookups[0].top_ports)
        declarations = "".join(hookup.declarations for hookup in hookups)
        instantiations = "\n".join(hookup.instantiation for hookup in hookups)
        # layer_done is packed high-index-first, so bit i is layer i.
        done_bits = ", ".join(hookup.done for hookup in reversed(hookups))
        # Running before an image has been loaded would classify whatever the
        # pixel buffer happened to power on holding.
        gate = " && image_valid" if input_layer else ""

        summary = "\n".join(
            f"//   layer {hookup.index}: {hookup.neuron_count} neurons over "
            f"{layer.core_count} core(s)"
            for hookup, layer in zip(hookups, self.interface.layers)
        )

        return f"""// Generated by designs/networks/network.py - do not edit by hand.
//
// One `start` pulse runs one timestep: the input layer turns the stored image
// into spikes, then each layer in turn consumes the one before it, and `done`
// rises again with the output layer's spikes on sOUTs. The host repeats that
// for as many timesteps as it wants to integrate over.
//
// The image itself is reprogrammed through load_start/load_valid/load_data,
// which run straight through to the input layer's loader. Pulse load_start,
// push the packed words while load_ready is high, and image_valid rises when
// the new image is in place. designs/io/picture_sorter.py packs them in
// exactly the order this expects.
//
{summary}
module {network_name} (
    input logic clk,
    input logic rst,
    input logic start,

{ports}
    output logic [{hookups[-1].neuron_count - 1}:0] sOUTs,
    output logic done
);

  localparam int LayerCount = {layer_count};

  logic [LayerCount-1:0] layer_start;
  logic [LayerCount-1:0] layer_done;

{declarations}
  assign layer_done = {{{done_bits}}};
  assign sOUTs = {hookups[-1].spikes};

  // ------------------------------ sequencer ------------------------------
  // StLaunch exists so the layer's `done` has a cycle to fall after it takes
  // its start pulse; without it the sequencer would see the layer still idle
  // and run straight past it.
  localparam logic [1:0] StIdle = 2'd0;
  localparam logic [1:0] StLaunch = 2'd1;
  localparam logic [1:0] StRun = 2'd2;

  logic [1:0] state;
  logic [$clog2(LayerCount+1)-1:0] stage;

  // The layers walk their state memories once after reset before they park in
  // idle, so being between timesteps is not the same as being ready. Waiting
  // on the layers too stops a start pulse landing on a layer that is still
  // clearing, which would otherwise be skipped rather than run.
  logic layers_idle;
  assign layers_idle = &layer_done;
  assign done = (state == StIdle) && layers_idle;

  always_ff @(posedge clk) begin
    if (rst) begin
      state       <= StIdle;
      stage       <= '0;
      layer_start <= '0;
    end else begin
      case (state)
        StIdle: begin
          layer_start <= '0;
          if (start && layers_idle{gate}) begin
            stage          <= '0;
            layer_start[0] <= 1'b1;
            state          <= StLaunch;
          end
        end

        StLaunch: begin
          layer_start <= '0;
          state       <= StRun;
        end

        StRun: begin
          if (layer_done[stage]) begin
            if (stage == LayerCount - 1) begin
              state <= StIdle;
            end else begin
              layer_start[stage+1] <= 1'b1;
              stage                <= stage + 1;
              state                <= StLaunch;
            end
          end
        end

        default: state <= StIdle;
      endcase
    end
  end

{instantiations}
endmodule
"""
