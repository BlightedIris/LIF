from dataclasses import dataclass
from logging import getLogger

logger = getLogger(__name__)

@dataclass
class Layer:
    neuron_count: int
    inhibition  : bool
    sv          : str = ""

@dataclass
class DefaultHiddenLayer:
    layers      :  list[Layer]
    sv          :  str

    def decompose(self) -> list[Layer]:
        layers = []
        for layer in self.layers:
            layer.sv = self.sv
            layers.append(layer)
        return layers
    
def compose_layers(layers: list[Layer|DefaultHiddenLayer]) -> list[Layer]:
    result: list[Layer] = []
    for layer in layers:
        if isinstance(layer, DefaultHiddenLayer):
            result.extend(layer.decompose())
        else:
            if not layer.sv:
                raise AttributeError("Layer does not have template associated.")
            result.append(layer)
        
    return result

        

