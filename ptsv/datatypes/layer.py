from dataclasses import dataclass
from logging import getLogger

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
