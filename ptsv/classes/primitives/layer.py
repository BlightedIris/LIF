from abc import abstractmethod
from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
from typing import Any

import torch
from torch import nn

from ..utils.interface import _Interface

logger = getLogger(__name__)


@dataclass
class _LayerInterface(_Interface):
    sv: Path | None
    sparsity: float
    inhibition: bool
    in_features: int
    neuron_count: int
    linear: Any
    neuron: Any


class _Layer(nn.Module):
    def __init__(self, **kwargs) -> None:
        super().__init__()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.prev_spikes: torch.Tensor | None = None

    @abstractmethod
    def forward(self, *args, **kwargs) -> Any: ...

    @abstractmethod
    def create_weight_file(self, export_path: Path) -> Any: ...

    @abstractmethod
    def instantiate_layer(self, *args, **kwargs) -> str: ...

    @abstractmethod
    def create_layer_file(self, export_path: Path) -> Any: ...

