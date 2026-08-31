from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from torch import nn

from designs.io.picture_sorter import pack_image, to_memh, validate
from ptsv.classes.primitives.layer import _Layer, _LayerInterface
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

            # Fails early with the same rules the packer enforces, rather than
            # leaving a layer that cannot be packed or generated.
            validate(neuron_count, core_count, address_width, data_depth)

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

    @property
    def threshold(self) -> int:
        """The brightest pixel the format can carry, so full brightness fires
        on every timestep."""
        return self.interface.input_value_range

    @property
    def neurons_per_core(self) -> int:
        return self.interface.neuron_count // self.interface.core_count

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
        depth, interleave across cores and pack. The words come out in the
        order image_loader.sv writes them, so a transport only has to hand them
        over one at a time.
        """
        pixels = self._flatten(image)
        if len(pixels) != self.interface.neuron_count:
            raise ValueError(
                f"Image has {len(pixels)} pixels but the layer has "
                f"{self.interface.neuron_count} neurons."
            )
        return pack_image(
            pixels,
            self.interface.core_count,
            self.interface.address_width,
            self.interface.data_depth,
        )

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
            [0] * self.interface.neuron_count,
            self.interface.core_count,
            self.interface.address_width,
            self.interface.data_depth,
        )
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(to_memh(words, self.interface.address_width))
        return export_path

    def instantiate_layer(self, *args, **kwargs) -> str:
        string = "\tinput_layer #(\n"

        for i, param in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t{param.match()}"
        string += f"\n\t) {self.interface.name}_{kwargs['index']} (\n"
        for i, io in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t{io.match()}"
        string += "\n\t);\n"
        return string

    def create_layer_file(
        self,
        export_path: Path = Path(),
        layer_index: int = 0,
        init_data: Path | str = "",
    ) -> Any:
        """Emit a thin wrapper around the parameterised input_layer module.

        Unlike a hidden layer there is nothing per-instance to generate: every
        input layer is the same RTL with different parameters, so this only has
        to pin them down.
        """
        interface = self.interface
        string = f"""// Generated by designs/layers/input_layer.py - do not edit by hand.
module layer_{layer_index} (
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

  input_layer #(
      .NEURON_COUNT({interface.neuron_count}),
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
      .sOUTs(sOUTs),
      .done(done)
  );

endmodule
"""
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(string)
        return export_path
