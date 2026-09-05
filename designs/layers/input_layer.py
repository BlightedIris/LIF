from dataclasses import dataclass
from math import ceil
from pathlib import Path
from typing import Any

import torch

from designs.io.picture_sorter import pack_image, to_memh, validate
from ptsv.classes.primitives.layer import LayerHookup, _Layer, _LayerInterface
from ptsv.classes.utils.interface import SvInput, SvOutput, SvParameters

# The module this layer generates. There is no hand written input_layer.sv any
# more: the whole thing is emitted from create_layer_file, because the cores
# have to be written out one by one. Quartus will not take a `generate` /
# `genvar` loop, so anything that would have been elaborated by the tool is
# elaborated here instead.
PARAMS = SvParameters(
    type="int",
    name=[
        "NEURON_COUNT",
        "CORE_COUNT",
        "DATA_DEPTH",
        "POTENTIAL_DEPTH",
        "ADDR_WIDTH",
        "THRESHOLD",
    ],
).parse()

IO = [
    SvInput(name="clk", size="logic"),
    SvInput(name="rst", size="logic"),
    SvInput(name="start", size="logic"),
    SvInput(name="load_start", size="logic"),
    SvInput(name="load_valid", size="logic"),
    SvInput(name="load_data", size="logic [ADDR_WIDTH-1:0]"),
    SvOutput(name="load_ready", size="logic"),
    SvOutput(name="image_valid", size="logic"),
    SvOutput(name="sOUTs", size="logic [NEURON_COUNT-1:0]"),
    SvOutput(name="done", size="logic"),
]

# The input layer is fully connected to the image: one neuron per pixel.
SPARSITY = 1
DATA_DEPTH = 8
ADDR_WIDTH = 36
POTENTIAL_DEPTH = 16
CORE_COUNT = 1

MODULE = "input_layer"


@dataclass
class InputLayerInterface(_LayerInterface):
    neuron_count: int
    input_value_range: int
    sparsity: float
    core_count: int
    data_depth: int
    address_width: int
    potential_depth: int


class InputLayer(_Layer):
    """One input neuron per pixel, integrating brightness into a spike train.

    There is no leak, gate or weight here: a neuron adds its pixel to a running
    membrane every timestep and fires when it reaches the threshold, which is
    set to the brightest value the image format can carry. A fully bright pixel
    therefore fires every timestep and a half bright one every other, so
    brightness maps straight onto firing rate.
    """

    def __init__(self, **kwargs) -> None:
        super().__init__()
        if isinstance(kwargs.get("interface"), InputLayerInterface):
            self.interface = kwargs["interface"]
        else:
            neuron_count = kwargs["neuron_count"]
            input_range = kwargs["input_range"]
            inhibition = kwargs.get("inhibition", False)
            core_count = kwargs.get("core_count", CORE_COUNT)
            data_depth = kwargs.get("data_depth", DATA_DEPTH)
            address_width = kwargs.get("address_width", ADDR_WIDTH)
            potential_depth = kwargs.get("potential_depth", POTENTIAL_DEPTH)

            self.interface = InputLayerInterface(
                sparsity=SPARSITY,
                in_features=neuron_count,
                neuron_count=neuron_count,
                # An input neuron has no weights, no leak, no gate and no
                # recurrent inhibition: it adds its own pixel to its own
                # membrane and fires. A MaskedLinear here would be a 784x784
                # matrix that never multiplies anything, and a Neuron would be
                # four more parameter vectors that nothing reads - all of them
                # trained by the optimiser and rounded on export, to no effect.
                linear=None,
                neuron=None,
                io=IO,
                params=PARAMS,
                sv=None,
                input_value_range=input_range,
                name=MODULE,
                inhibition=inhibition,
                core_count=core_count,
                data_depth=data_depth,
                address_width=address_width,
                potential_depth=potential_depth,
            )

        self.set_core_count(self.interface.core_count)

        # Kept as attributes so the layer still answers the same questions the
        # network and the training loop ask of every layer - they are simply
        # empty here, and anything iterating layers has to expect that.
        self.linear = None
        self.neuron = None

    # ------------------------------------------------------------------
    # cores
    # ------------------------------------------------------------------
    def set_core_count(self, core_count: int) -> None:
        """Tell the layer how many pixel accumulator cores to run.

        Unlike a hidden layer the cores here march through one shared pixel
        buffer in lockstep, so every core must own the same number of neurons.
        Rather than refusing a core count that does not divide the image, the
        layer rounds the neuron count up and quietly gives the leftover cores
        dark padding pixels, which never fire. 784 pixels over 5 cores becomes
        785 neurons of 157, and the network slices the extra one back off.

        The address also has to be wide enough to carry one pixel per core, so
        it is widened when the default cannot hold them all.
        """
        if core_count < 1:
            raise ValueError(f"A layer needs at least one core, got {core_count}")
        if core_count > self.interface.neuron_count:
            raise ValueError(
                f"{core_count} cores for {self.interface.neuron_count} pixels "
                "would leave a core with nothing to do."
            )

        self.interface.core_count = core_count
        self.interface.address_width = max(
            self.interface.address_width, core_count * self.interface.data_depth
        )

        # Fails early with the same rules the packer enforces, rather than
        # leaving a layer that cannot be packed or generated.
        validate(
            self.padded_neuron_count,
            core_count,
            self.interface.address_width,
            self.interface.data_depth,
        )

    @property
    def core_count(self) -> int:
        return self.interface.core_count

    @property
    def padded_neuron_count(self) -> int:
        """Neurons actually built, i.e. pixels rounded up to whole cores."""
        return self.neurons_per_core * self.interface.core_count

    @property
    def padding(self) -> int:
        """Dark neurons added so the cores divide evenly."""
        return self.padded_neuron_count - self.interface.neuron_count

    @property
    def neurons_per_core(self) -> int:
        return ceil(self.interface.neuron_count / self.interface.core_count)

    @property
    def threshold(self) -> int:
        """The brightest pixel the format can carry, so full brightness fires
        on every timestep."""
        return self.interface.input_value_range

    def forward(
        self, pixels: torch.Tensor, state: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Software twin of pixel_accumulator.sv.

        Firing resets by subtraction rather than to zero so the leftover charge
        carries forward, which is what keeps the rate proportional to
        brightness instead of rounding it down.
        """
        accumulated = state + pixels
        spikes = (accumulated >= self.threshold).to(accumulated.dtype)
        new_state = accumulated - spikes * self.threshold
        return spikes, new_state

    def reference_step(
        self, pixels: list[int], potentials: list[int] | None = None
    ) -> tuple[list[int], list[int]]:
        """Integer twin of one hardware timestep, in plain lists.

        Same arithmetic as forward(), but over the values the RTL actually
        holds, so it can be compared against a simulation without going
        through torch's dtypes.
        """
        if potentials is None:
            potentials = [0] * len(pixels)

        spikes = []
        new_potentials = []
        for pixel, state in zip(pixels, potentials):
            accumulated = state + pixel
            spiked = int(accumulated >= self.threshold)
            spikes.append(spiked)
            new_potentials.append(accumulated - spiked * self.threshold)
        return spikes, new_potentials

    def latency_encode(
        self, stimulus_intensity: torch.Tensor, time_steps: int
    ) -> torch.Tensor:
        """
        Literally only does this:
        If input value is important (close to 1.0), it should spike early (close to t=0).
        If input value is unimportant (close to 0.0), it should spike late (close to t=time_steps-1).
        Then we get a table of spikes per neuron per timestep, which is what the network expects as input.

        NOTE: this is time-to-first-spike coding, which is *not* what the RTL
        does. forward()/the hardware use rate coding. Kept for experiments that
        want to compare the two encodings.
        """
        spike_times = (
            ((1.0 - stimulus_intensity) * time_steps).long().clamp(0, time_steps - 1)
        )
        t_indices = torch.arange(time_steps, device=stimulus_intensity.device).view(
            time_steps, 1, 1
        )
        spikes = (spike_times.unsqueeze(0) == t_indices).float()
        return spikes

    def encode_image(self, image) -> list[int]:
        """Turn a raw image into the word stream the pixel buffer expects.

        This is the host side of the refresh path: flatten, clamp to the pixel
        depth, pad out to whole cores, interleave across cores and pack. The
        words come out in the order image_loader.sv writes them, so a transport
        only has to hand them over one at a time.
        """
        return pack_image(
            self.pad_pixels(self._flatten(image)),
            self.interface.core_count,
            self.interface.address_width,
            self.interface.data_depth,
        )

    def pad_pixels(self, pixels: list[int]) -> list[int]:
        """Top an image up with dark pixels for the padding neurons."""
        if len(pixels) != self.interface.neuron_count:
            raise ValueError(
                f"Image has {len(pixels)} pixels but the layer has "
                f"{self.interface.neuron_count} neurons."
            )
        return list(pixels) + [0] * self.padding

    def _flatten(self, image) -> list[int]:
        """Flatten anything list-, tensor- or array-shaped into clamped ints."""
        if isinstance(image, torch.Tensor):
            values = image.flatten().tolist()
        else:
            values = list(image)
            while values and isinstance(values[0], (list, tuple)):
                values = [pixel for row in values for pixel in row]

        ceiling = (1 << self.interface.data_depth) - 1
        return [max(0, min(int(value), ceiling)) for value in values]

    def create_weight_file(self, export_path: Path) -> Any:
        """The input layer has no trained weights; its memory holds the image.

        The host loads the real image at runtime over image_loader, so this
        only gives the pixel buffer a defined power-on state (a blank image).
        """
        words = pack_image(
            [0] * self.padded_neuron_count,
            self.interface.core_count,
            self.interface.address_width,
            self.interface.data_depth,
        )
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(to_memh(words, self.interface.address_width))
        return export_path

    def split_weights(self, export_dir: Path, layer_index: int = 0) -> list[Path]:
        """One blank image for the whole layer, not one file per core.

        Every core reads the same pixel buffer here - that is the point of the
        interleaved packing - so there is nothing to split. Kept so the network
        can treat all its layers the same way.
        """
        export_dir = Path(export_dir) / f"layer_{layer_index}"
        export_dir.mkdir(parents=True, exist_ok=True)
        return [self.create_weight_file(export_dir / "image.memh")]

    # ------------------------------------------------------------------
    # generation
    # ------------------------------------------------------------------
    def module_name(self, layer_index: int = 0) -> str:
        """What the generated module is called.

        Every input layer generates the same module name, because a network
        only ever has one of them, and the file it is written to is named to
        match - both verilator's library search and Quartus find modules by
        file name.
        """
        return MODULE

    def instantiate_layer(self, *args, **kwargs) -> LayerHookup:
        """Tell the network how to wire this layer in.

        Beyond the usual spike chain, the input layer needs the image refresh
        path brought all the way out to the network's boundary: that is how the
        host reprograms the image being evaluated.

        The padding neurons are sliced off here rather than inside a wrapper
        module, so the network sees exactly one output per real pixel and the
        design stays one module per layer.
        """
        index = kwargs["index"]
        interface = self.interface
        width = interface.address_width
        padded = self.padded_neuron_count
        real = interface.neuron_count

        declarations = (
            f"  logic [{padded - 1}:0] layer_{index}_padded;\n"
            f"  logic [{real - 1}:0] layer_{index}_spikes;\n"
            f"  logic layer_{index}_done;\n"
        )
        if self.padding:
            declarations += (
                f"  // {self.padding} padding neuron(s) keep {self.core_count} cores "
                f"even over {padded}; they see dark pixels and never fire.\n"
            )
        declarations += (
            f"  assign layer_{index}_spikes = layer_{index}_padded[{real - 1}:0];\n"
        )

        instantiation = f"""  {MODULE} #(
      .NEURON_COUNT({padded}),
      .CORE_COUNT({interface.core_count}),
      .DATA_DEPTH({interface.data_depth}),
      .POTENTIAL_DEPTH({interface.potential_depth}),
      .ADDR_WIDTH({width}),
      .THRESHOLD({self.threshold})
  ) {MODULE}_{index} (
      .clk(clk),
      .rst(rst),
      .start(layer_start[{index}]),
      .load_start(load_start),
      .load_valid(load_valid),
      .load_data(load_data),
      .load_ready(load_ready),
      .image_valid(image_valid),
      .sOUTs(layer_{index}_padded),
      .done(layer_{index}_done)
  );
"""
        return LayerHookup(
            index=index,
            module=MODULE,
            neuron_count=real,
            declarations=declarations,
            instantiation=instantiation,
            spikes=f"layer_{index}_spikes",
            done=f"layer_{index}_done",
            start=f"layer_start[{index}]",
            top_ports=[
                "    // image refresh, driven by whatever transport the host uses",
                "    input logic load_start,",
                "    input logic load_valid,",
                f"    input logic [{width - 1}:0] load_data,",
                "    output logic load_ready,",
                "    output logic image_valid,",
            ],
        )

    def generate_cores(self, core_count: int) -> str:
        """Write the cores out one by one.

        This is the whole reason the module is generated rather than written by
        hand: Quartus does not accept a `generate`/`genvar` loop, so the
        elaboration has to happen here.
        """
        string = ""
        for core in range(core_count):
            string += f"""
  input_neuron_calc #(
      .NEURON_COUNT(NeuronsPerCore),
      .DATA_DEPTH(DATA_DEPTH),
      .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
      .THRESHOLD(THRESHOLD)
  ) core_{core} (
      .clk(clk),
      .rd_index(idx[IndexDepth-1:0]),
      .wr_index(core_wr_index),
      .update(core_update),
      .clear(clearing),
      .pixel(pixel_word[PackingBits+{core}*DATA_DEPTH+:DATA_DEPTH]),
      .sOUT(core_sOUT[{core}])
  );
"""
        return string

    def generate_spike_writeback(self, core_count: int) -> str:
        """Unroll the per-core spike write-back.

        A `for` inside always_ff would synthesise, but keeping it in step with
        generate_cores means one place decides how many cores there are.
        """
        return "".join(
            f"      sOUTs[{core}*NeuronsPerCore+idx_d] <= core_sOUT[{core}];\n"
            for core in range(core_count)
        )

    def create_layer_file(
        self,
        export_path: Path = Path(),
        layer_index: int = 0,
        init_data: Path | str = "",
        weights: Path = Path(),
        **kwargs,
    ) -> Any:
        """Emit the whole input layer module.

        The pixel buffer holds one word per index, with every core's pixel for
        that index packed side by side (see designs/io/picture_sorter.py), so a
        single read keeps all CORE_COUNT cores fed and the layer advances one
        neuron per core per cycle.

        Sequencing is a two stage pipeline, because both the pixel buffer and
        the cores' membrane memories read on a clock edge:
          stage 0  present index idx    -> pixel word and membrane are fetched
          stage 1  present index idx_d  -> accumulate, spike, write state back

        After reset the layer walks every index once with `clear` asserted to
        zero the membrane memories, then parks in idle with `done` high.
        """
        interface = self.interface
        padded = self.padded_neuron_count

        if not init_data and weights != Path():
            init_data = (
                Path(weights) / f"layer_{layer_index}" / "image.memh"
            ).as_posix()

        string = f"""// Generated by designs/layers/input_layer.py - do not edit by hand.
//
// {padded} neurons over {interface.core_count} core(s) of {self.neurons_per_core}.
// Cores are written out individually rather than with a generate loop,
// because Quartus will not elaborate genvar.
module {MODULE} #(
    parameter int NEURON_COUNT = {padded},
    parameter int CORE_COUNT = {interface.core_count},
    parameter int DATA_DEPTH = {interface.data_depth},
    parameter int POTENTIAL_DEPTH = {interface.potential_depth},
    parameter int ADDR_WIDTH = {interface.address_width},
    // The brightest pixel the format can carry, so a fully bright pixel fires
    // every timestep.
    parameter int THRESHOLD = {self.threshold},
    // Untyped rather than `string`; Quartus rejects a string-typed parameter.
    parameter INIT_DATA = "{init_data}"
) (
    input logic clk,
    input logic rst,
    input logic start,

    // image refresh interface, driven by whatever transport the host uses
    input logic load_start,
    input logic load_valid,
    input logic [ADDR_WIDTH-1:0] load_data,
    output logic load_ready,
    output logic image_valid,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic done
);

  // Derived widths. These sit here rather than in the parameter port list
  // because Quartus rejects `localparam` there - it is SystemVerilog-2009 and
  // Quartus stops at 2005.
  localparam int NeuronsPerCore = NEURON_COUNT / CORE_COUNT;
  localparam int PackingBits = ADDR_WIDTH - CORE_COUNT * DATA_DEPTH;
  localparam int IndexDepth = (NeuronsPerCore <= 1) ? 1 : $clog2(NeuronsPerCore);

  localparam logic [1:0] StClear = 2'd0;
  localparam logic [1:0] StIdle = 2'd1;
  localparam logic [1:0] StRun = 2'd2;

  // Sized so they can hold NeuronsPerCore itself, which needs one bit more
  // than an index does.
  localparam logic [IndexDepth:0] NeuronLimit = NeuronsPerCore;
  localparam logic [IndexDepth:0] LastIndex = NeuronsPerCore - 1;

  logic [1:0] state;
  // One bit wider than an index so it can reach NeuronsPerCore and stop.
  logic [IndexDepth:0] idx;
  logic [IndexDepth-1:0] idx_d;
  logic stage1_valid;

  logic clearing;
  logic fetching;
  logic accept_start;
  logic loader_busy;

  assign clearing = (state == StClear);
  assign fetching = (state == StRun) && (idx != NeuronLimit);
  assign done = (state == StIdle);
  assign accept_start = done && start && image_valid && !loader_busy;

  // ------------------------------ sequencer ------------------------------
  always_ff @(posedge clk) begin
    if (rst) begin
      state        <= StClear;
      idx          <= '0;
      idx_d        <= '0;
      stage1_valid <= '0;
    end else begin
      idx_d        <= idx[IndexDepth-1:0];
      stage1_valid <= fetching;

      case (state)
        StClear: begin
          // No pipeline needed: clearing only uses the write port.
          if (idx == LastIndex) begin
            idx   <= '0;
            state <= StIdle;
          end else begin
            idx <= idx + 1;
          end
        end

        StIdle: begin
          idx <= '0;
          if (accept_start) begin
            state <= StRun;
          end
        end

        StRun: begin
          if (fetching) begin
            idx <= idx + 1;
          end else if (!stage1_valid) begin
            // Both stages drained, the timestep is complete.
            state <= StIdle;
          end
        end

        default: state <= StIdle;
      endcase
    end
  end

  // ------------------------------ pixel buffer ------------------------------
  logic ld_wr_en;
  logic [IndexDepth-1:0] ld_wr_addr;
  logic [ADDR_WIDTH-1:0] ld_wr_data;
  logic [ADDR_WIDTH-1:0] pixel_word;

  image_loader #(
      .ADDR_COUNT(NeuronsPerCore),
      .ADDR_WIDTH(ADDR_WIDTH)
  ) loader (
      .clk(clk),
      .rst(rst),
      .load_start(load_start),
      .in_valid(load_valid),
      .in_data(load_data),
      .in_ready(load_ready),
      .busy(loader_busy),
      .image_valid(image_valid),
      .wr_en(ld_wr_en),
      .wr_addr(ld_wr_addr),
      .wr_data(ld_wr_data)
  );

  // One word per index, holding every core's pixel for that index, so the
  // buffer is NeuronsPerCore deep rather than NEURON_COUNT deep.
  bram #(
      .ADDR_COUNT(NeuronsPerCore),
      .ADDR_WIDTH(ADDR_WIDTH),
      .INIT_DATA (INIT_DATA)
  ) pixel_buffer (
      .clk(clk),
      .rst(rst),
      .en(ld_wr_en || fetching),
      .read(fetching),
      .write(ld_wr_en),
      .write_value(ld_wr_data),
      .address(ld_wr_en ? ld_wr_addr : idx[IndexDepth-1:0]),

      .ready(),
      .invalid_addr(),
      .entry(pixel_word)
  );

  // ------------------------------ cores ------------------------------
  logic [CORE_COUNT-1:0] core_sOUT;
  logic [IndexDepth-1:0] core_wr_index;
  logic core_update;

  // Clearing walks idx directly; running writes back the delayed index.
  assign core_wr_index = clearing ? idx[IndexDepth-1:0] : idx_d;
  assign core_update = (state == StRun) && stage1_valid;
{self.generate_cores(interface.core_count)}
  // ------------------------------ spike outputs ------------------------------
  // Core c owns neurons [c * NeuronsPerCore, (c + 1) * NeuronsPerCore), which
  // is the same mapping picture_sorter.py packs the image for.
  always_ff @(posedge clk) begin
    if (rst) begin
      sOUTs <= '0;
    end else if (accept_start) begin
      // Clear up front so a partially finished pass can never be mistaken for
      // a result; every neuron is written again before done rises.
      sOUTs <= '0;
    end else if (core_update) begin
{self.generate_spike_writeback(interface.core_count)}    end
  end

endmodule
"""
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(string)
        return export_path
