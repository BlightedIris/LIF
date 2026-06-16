import torch
from dataclasses import dataclass
from ...ptsv.classes.primitives.layer import _LayerInterface, _Layer
from ...ptsv.classes.utils.interface import SvIO, SvParameters, SvParameter
from pathlib import Path

NEURON_COUNT = 784
INPUT_VALUE_RANGE = 255
PARAMS = SvParameters(type="int",
                       name=["N_NEURONS, INPUT_VALUE_RANGE"],
                       value=["784", "255"]).parse()
IO = [
    SvIO("input", "CLK", "logic", value="CLK"),
    SvIO("input", "RST", "logic", value="RST"),
    SvIO("input", "DATA_IN", "logic [7:0]", "[0:N_NEURONS]"),
    SvIO("output", "sOUTs", "logic [N_NEURONS-1:0]")
    ]


@dataclass
class InputLayerInterface(_LayerInterface):
    name: str = "input_layer"
    params: list[SvParameter] = PARAMS
    io: list[SvIO] = IO
    sv: Path | None = None
    neuron_count: int = NEURON_COUNT
    input_value_range:int  = INPUT_VALUE_RANGE
    sparsity: float = 0


class InputLayer(_Layer):
    def __init__(self, interface: InputLayerInterface) -> None:
        super().__init__()
        self.interface = interface

    @staticmethod
    def latency_encode(
        stimulus_intensity: torch.Tensor, time_steps: int
    ) -> torch.Tensor:
        """
        Literally only does this:
        If input value is important (close to 1.0), it should spike early (close to t=0).
        If input value is unimportant (close to 0.0), it should spike late (close to t=time_steps-1).
        Then we get a table of spikes per neuron per timestep, which is what the network expects as input.
        """
        spike_times = (
            ((1.0 - stimulus_intensity) * time_steps).long().clamp(0, time_steps - 1)
        )
        t_indices = torch.arange(time_steps, device=stimulus_intensity.device).view(
            time_steps, 1, 1
        )
        spikes = (spike_times.unsqueeze(0) == t_indices).float()
        return spikes

    def create_layer(self):
        ...

    def instantiate_layer(self):
        string = "\tinput_layer #(\n"
        for i, param in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{param.match()})"
        string += f"\n\t) {self.name} (\n"
        for i, io in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io.match()})"
        string += "\n\t);\n"
        return string