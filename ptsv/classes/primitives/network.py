from typing import Any
import torch.nn as nn
from abc import abstractmethod
from dataclasses import dataclass
from .layer import _Layer
from ..utils.interface import _Interface
import torch


@dataclass
class _NetworkInterface(_Interface):
    layers: list[_Layer]

class _Network(nn.Module):
    def __init__(self, interface: _NetworkInterface = _NetworkInterface("", [], [], None, [])) -> None:
        super().__init__()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    @abstractmethod
    def forward(self, *args, **kwargs) -> Any:
        ...

    @abstractmethod
    def generate_network(self, *args, **kwargs) -> Any:
        ...