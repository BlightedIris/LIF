from dataclasses import dataclass
import torch

# Layer Design
from ...ptsv.classes.primitives.layer import _Layer, _LayerInterface
from .. neurons.neuron.neuron import Neuron
from ...ptsv.classes.primitives.masked_linear import MaskedLinear

@dataclass
class HiddenLayerInterface(_LayerInterface):
    neuron: Neuron
    linear: MaskedLinear
    inhibition: torch.nn.Parameter
    sv = None
    name: str = "hidden_layer"

class HiddenLayer(_Layer):
    def __init__(self, interface: HiddenLayerInterface) -> None:
        super().__init__()
        self.interface = interface
        
    def forward(self, spikes: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, list[torch.Tensor]]:
        input_currents = self.interface.linear(spikes)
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
        state = state + prev_spikes @ self.interface.inhibition.T


        # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
        spikes, new_membrane_potential = self.interface.neuron(input_currents, state)

        # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
        self.prev_spikes = spikes.detach()

        return spikes, new_membrane_potential