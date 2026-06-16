from dataclasses import dataclass
from ptsv.classes.primitives.neuron import _NeuronInterface
from ....ptsv.classes.primitives.neuron import _Neuron


@dataclass
class InputNeuronInterface(_NeuronInterface):
    ...


class InputNeuron(_Neuron):
    def __init__(self, interface: InputNeuronInterface):
        super().__init__()
        self.interface = interface

    def forward(self, *args, **kwargs):
        pass
    
    def instantiate_neuron(self):
        string = "\tinput_neuron #(\n"
        for i, (param) in enumerate(self.interface.params):
            if i != 0:
                string += ",\n"
            string += f"\t\t{param.match()})"
        string += f"\n\t) {self.name} (\n"
        for i, (io) in enumerate(self.interface.io):
            if i != 0:
                string += ",\n"
            string += f"\t\t.{io.match()}"
        string += "\n\t);\n"
        return string