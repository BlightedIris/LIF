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

    def set_core_count(self, *args, **kwargs) -> Any: ...

@dataclass
class LayerHookup:
    """How a layer wants to be wired into the network that contains it.

    A layer knows its own widths, its own module name and which extra ports it
    needs brought out to the top level; the network only knows the order the
    layers run in. So rather than the network reaching into a layer to work out
    how to instantiate it, the layer hands back this record and the network
    pastes it in.

    `declarations` and `instantiation` are ready to drop into a module body.
    The signal names are what the network chains together: the next layer's
    `sINs` is this layer's `spikes`.
    """

    index: int
    module: str
    neuron_count: int
    declarations: str
    instantiation: str
    spikes: str
    done: str
    start: str
    # Ports the network has to expose at its own boundary for this layer, as
    # (declaration, comment) pairs. Only the input layer uses this, for the
    # image refresh path.
    top_ports: list[str]
