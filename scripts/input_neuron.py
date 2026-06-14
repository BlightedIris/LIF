import torch
from pathlib import Path
from ptsv import SvIO, SvParameter
from math import log2, floor
from utils import make_module_header
from dataclasses import dataclass

@dataclass
class InstantiateInputNeuronParams:
    INPUT_VALUE_RANGE: int | str
    B_DEPTH: int | str

@dataclass
class InstantiateInputNeuronIO:
    CLK: int | str
    RST: int | str
    STIMULUS: int | str
    sOUT: int | str

@dataclass
class InputNeuronInterface:
    name: str
    params: InstantiateInputNeuronParams
    io: InstantiateInputNeuronIO

    def instantiate_neuron(self):
        string = "\tinput_neuron #(\n"
        for i, (param) in enumerate(self.params.__dataclass_fields__):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{param}({getattr(self.params, param)})"
        string += f"\n\t) {self.name} (\n"
        for i, (io) in enumerate(self.io.__dataclass_fields__):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io}({getattr(self.io, io)})"
        string += "\n\t);\n"
        return string


class InputLayer:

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


    @staticmethod
    def create_layer(export_dir: Path, input_count, input_range):
        header = make_module_header(
            name="input_layer",
            parameters=[
                SvParameter(
                    type="int",
                    name="N_NEURONS",
                    value=input_count,
                ),
                SvParameter(
                    type="int",
                    name="INPUT_VALUE_RANGE",
                    value=input_range
                ),
            ],
            io=[
                SvIO(
                    io_type="input",
                    name="CLK",
                    size="logic"
                ),
                SvIO(
                    io_type="input",
                    name="RST",
                    size="logic"
                ),
                SvIO(
                    io_type="input",
                    size=f"logic [{floor(log2(input_range))}:0]",
                    name="DATA_IN",
                    unpacked_size="[0:N_NEURONS]"
                ),
                SvIO(
                    io_type="output",
                    size="logic [N_NEURONS-1:0]",
                    name="sOUTs"
                )
            ]
        )

        with open(export_dir / "input_layer.sv", "+w") as f:
            f.write(header)
            for neuron in range(input_count):
                neuron_params = InputNeuronInterface(
                    name=f"input_neuron{neuron}",
                    params=InstantiateInputNeuronParams(
                        B_DEPTH=16,
                        INPUT_VALUE_RANGE="INPUT_VALUE_RANGE"
                    ),
                    io=InstantiateInputNeuronIO(
                        CLK="CLK",
                        RST="RST",
                        STIMULUS=f"DATA_IN[{neuron}]",
                        sOUT=f"sOUTs[{neuron}]"
                    )
                )
                f.write(neuron_params.instantiate_neuron())
            f.write("endmodule")


    @staticmethod
    def instantiate_layer(DATA_IN, sOUTs):
        return (
            "\tinput_layer input_layer_module (\n"\
            "\t\t.CLK(CLK),\n"\
            "\t\t.RST(RST),\n"\
            f"\t\t.DATA_IN({DATA_IN}),\n"\
            f"\t\t.sOUTs({sOUTs})\n"
            "\t);\n"
        )