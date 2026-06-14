import torch.nn as nn
from pathlib import Path
from ptsv import Template, SvIO
from abc import abstractmethod
from dataclasses import dataclass

@dataclass
class _NeuronParams:
    ...

@dataclass
class _NeuronIO:
    ...

    def __post_init__(self):
        for attr in self.__dataclass_fields__:
            if not isinstance(attr, SvIO):
                ... # Raise Exception

@dataclass
class _NeuronInterface:
    name: str
    params: _NeuronParams
    io: _NeuronIO
    sv: Path

    def __post_init__(self):
        t = Template(self.sv)
        if self.params.__dataclass_fields__ != t.params:
            ...# Throw exception
        if self.io.__dataclass_fields__ != t.io:
            ...
    

class _Neuron(nn.Module):
    def __init__(self, interface: _NeuronInterface):
        super().__init__()
        self.template = Template(interface.sv)
        for param in interface.params.__dataclass_fields__:
            setattr(self, param, nn.Parameter(getattr(interface.params,param)))
        self.params = interface.params
        self.io = interface.io

    def __init_subclass__(cls):
        super().__init_subclass__()

    @abstractmethod
    def forward(self):
        ...
    
    @abstractmethod
    def instantiate_neuron(self):
        ...
        