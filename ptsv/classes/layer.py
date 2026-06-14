from dataclasses import dataclass
from logging import getLogger
import torch
from torch import nn as nn
from abc import abstractmethod
from pathlib import Path

logger = getLogger(__name__)


@dataclass
class Layer:
    neuron_count: int
    inhibition: bool = False
    sparsity: float = 1
    in_features: int = 0


@dataclass
class DefaultHiddenLayer:
    layers: list[Layer]
    sparsity: float
    inhibition: bool

    def decompose(self, in_features: int | None = None) -> list[Layer]:
        layers = []
        for layer in self.layers:
            if in_features:
                layer.in_features = in_features
            in_features = layer.neuron_count
            layer.sparsity = self.sparsity
            layer.inhibition = self.inhibition
            layers.append(layer)
        return layers


def compose_layers(layers: list[Layer | DefaultHiddenLayer]) -> list[Layer]:
    result: list[Layer] = []
    for layer in layers:
        if isinstance(layer, DefaultHiddenLayer):
            result.extend(layer.decompose(result[-1].neuron_count))
        else:
            if result:  # not the input layer
                layer.in_features = result[-1].neuron_count
            result.append(layer)
    return result

class _HiddenLayer(nn.Module):
    def __init__(self, layer_params: Layer, lif: nn.Module, linear: nn.Module) -> None:
        super().__init__()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.neuron_count = layer_params.neuron_count
        self.inhibs = (
            nn.Parameter(
                torch.rand(layer_params.neuron_count, layer_params.neuron_count)
                * (
                    torch.ones(layer_params.neuron_count, layer_params.neuron_count)
                    - torch.eye(layer_params.neuron_count)
                )
            )
            if layer_params.inhibition
            else nn.Parameter(
                torch.zeros(layer_params.neuron_count, layer_params.neuron_count),
                requires_grad=False,
            )
        )
        self.prev_spikes: torch.Tensor | None = None
        self.lif = lif
        self.linear = linear

    def forward(self, spikes: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, list[NeuronState]]:
        input_currents = self.linear(spikes)
        prev_spikes = self.prev_spikes
        if (
            prev_spikes is None
            or prev_spikes.shape != state.shape
            or prev_spikes.device != state.device
            or prev_spikes.dtype != state.dtype
        ):
            prev_spikes = torch.zeros_like(state)
            self.prev_spikes = prev_spikes

        # Apply per-layer recurrent inhibition from previous timestep spikes.
        state = state + prev_spikes @ self.inhibs.T

        # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
        spikes, new_membrane_potential = self.lif(input_currents, state)

        # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential
    
    def create_weight_file(self, weight_file_path: Path) -> None:
        sum = 0
        with open(weight_file_path, "+w") as f:
            tens = torch.cat(tensors=[self.linear.WEIGHTS, self.inhibs], dim=1) if torch.count_nonzero(self.inhibs).item() else self.linear.WEIGHTS
            for neuron in range(self.linear.out_features):
                conn = [
                    str(hex(int(item)))[2:]
                    for item in tens[
                        neuron
                    ]
                    .flatten().tolist()
                ]

                f.write(f"@{sum:04X}\n")
                for val in conn:
                    f.write(val + "\n")
                sum += len(conn)

    @abstractmethod
    def instantiate_layer(self) -> None:
        ...
    
    @abstractmethod
    def create_layer_file(self) -> None:
        ...