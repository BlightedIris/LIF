from dataclasses import dataclass
from math import ceil
from pathlib import Path
from typing import Any

import torch
from torch import nn

from designs.io.picture_sorter import pack_image, to_memh, validate
from ptsv.classes.primitives.layer import LayerHookup, _Layer, _LayerInterface
from ptsv.classes.primitives.masked_linear import MaskedLinear
from ptsv.classes.utils.interface import SvInput, SvOutput, SvParameters

from ..neurons.neuron.neuron import Neuron

# Mirrors designs/layers/input_layer.sv. `sv` is left unset on the interface
# for now: ptsv's cross-check cannot yet parse `parameter string` or the
# multi-signal `input logic clk, rst,` declarations the module uses.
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
                linear=MaskedLinear(
                    in_features=neuron_count,
                    out_features=neuron_count,
                    sparsity=SPARSITY,
                ),
                neuron=Neuron(in_features=neuron_count, out_features=neuron_count),
                io=IO,
                params=PARAMS,
                sv=None,
                input_value_range=input_range,
                name="input_layer",
                inhibition=inhibition,
                core_count=core_count,
                data_depth=data_depth,
                address_width=address_width,
                potential_depth=potential_depth,
            )

        self.set_core_count(self.interface.core_count)

        if self.interface.inhibition:
            self.inhib = nn.Parameter(
                torch.rand(self.interface.neuron_count, self.interface.neuron_count)
                * (
                    torch.ones(self.interface.neuron_count, self.interface.neuron_count)
                    - torch.eye(self.interface.neuron_count)
                )
            )
        else:
            self.inhib = nn.Parameter(
                torch.zeros(self.interface.neuron_count, self.interface.neuron_count),
                requires_grad=False,
            )

        self.linear = self.interface.linear
        self.neuron = self.interface.neuron

    # ------------------------------------------------------------------
    # cores
    # ------------------------------------------------------------------
    def set_core_count(self, core_count: int) -> None:
        """Tell the layer how many pixel_accumulator cores to run.

        Unlike a hidden layer the cores here march through one shared pixel
        buffer in lockstep, so every core must own the same number of neurons.
        Rather than refusing a core count that does not divide the image, the
        layer rounds the neuron count up and quietly gives the leftover cores
        dark padding pixels, which never fire. 784 pixels over 5 cores becomes
        785 neurons of 157, and the wrapper hides the extra one again.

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

    def instantiate_layer(self, *args, **kwargs) -> LayerHookup:
        """Tell the network how to wire this layer in.

        Beyond the usual spike chain, the input layer needs the image refresh
        path brought all the way out to the network's boundary: that is how the
        host reprograms the image being evaluated.
        """
        index = kwargs["index"]
        module = f"layer_{index}"
        width = self.interface.address_width

        declarations = (
            f"  logic [{self.interface.neuron_count - 1}:0] layer_{index}_spikes;\n"
            f"  logic layer_{index}_done;\n"
        )
        instantiation = f"""  {module} {module}_inst (
      .clk(clk),
      .rst(rst),
      .start(layer_start[{index}]),
      .load_start(load_start),
      .load_valid(load_valid),
      .load_data(load_data),
      .load_ready(load_ready),
      .image_valid(image_valid),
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
            top_ports=[
                "    // image refresh, driven by whatever transport the host uses",
                "    input logic load_start,",
                "    input logic load_valid,",
                f"    input logic [{width - 1}:0] load_data,",
                "    output logic load_ready,",
                "    output logic image_valid,",
            ],
        )

    def create_layer_file(
        self,
        export_path: Path = Path(),
        layer_index: int = 0,
        init_data: Path | str = "",
        weights: Path = Path(),
        **kwargs,
    ) -> Any:
        """Emit a thin wrapper around the parameterised input_layer module.

        Unlike a hidden layer there is nothing per-instance to generate: every
        input layer is the same RTL with different parameters, so this only has
        to pin them down - and hide the padding neurons again, so the rest of
        the network sees exactly one output per pixel.
        """
        interface = self.interface
        padded = self.padded_neuron_count

        if not init_data and weights != Path():
            init_data = (
                Path(weights) / f"layer_{layer_index}" / "image.memh"
            ).as_posix()

        padding_note = (
            f"//\n// {self.padding} padding neuron(s) are built so {self.core_count} "
            f"cores divide\n// {padded} neurons evenly; they are fed dark pixels and "
            "sliced back off below.\n"
            if self.padding
            else ""
        )

        string = f"""// Generated by designs/layers/input_layer.py - do not edit by hand.
{padding_note}module layer_{layer_index} (
    input logic clk,
    rst,
    start,

    input logic load_start,
    load_valid,
    input logic [{interface.address_width - 1}:0] load_data,
    output logic load_ready,
    image_valid,

    output logic [{interface.neuron_count - 1}:0] sOUTs,
    output logic done
);

  logic [{padded - 1}:0] padded_sOUTs;
  assign sOUTs = padded_sOUTs[{interface.neuron_count - 1}:0];

  input_layer #(
      .NEURON_COUNT({padded}),
      .CORE_COUNT({interface.core_count}),
      .DATA_DEPTH({interface.data_depth}),
      .POTENTIAL_DEPTH({interface.potential_depth}),
      .ADDR_WIDTH({interface.address_width}),
      .THRESHOLD({self.threshold}),
      .INIT_DATA("{init_data}")
  ) input_layer_{layer_index} (
      .clk(clk),
      .rst(rst),
      .start(start),
      .load_start(load_start),
      .load_valid(load_valid),
      .load_data(load_data),
      .load_ready(load_ready),
      .image_valid(image_valid),
      .sOUTs(padded_sOUTs),
      .done(done)
  );

endmodule
"""
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(string)
        return export_path
