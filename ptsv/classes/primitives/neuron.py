import torch.nn as nn
from abc import abstractmethod
from dataclasses import dataclass
from typing import Any
from ..utils.interface import _Interface 
import torch

@dataclass
class _NeuronInterface(_Interface):
    ...


class _Neuron(nn.Module):
    def __init__(self, interface : _NeuronInterface = _NeuronInterface("", [], [], None)):
        super().__init__()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def __init_subclass__(cls):
        super().__init_subclass__()

    @abstractmethod
    def forward(self, *args, **kwargs) -> Any:
        ...
    
    @abstractmethod
    def instantiate_neuron(self) -> str:
        ...
        