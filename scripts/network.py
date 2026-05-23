import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from neuron import Neuron, NeuronState
from random import random

class MaskedLinear(nn.Module):
    """
    Drop-in linear layer with a fixed binary connection mask.
    mask shape must be (out_features, in_features).
    """

    def __init__(self, in_features, out_features, mask, bias=True, device=None, dtype=None):
        super().__init__()
        factory_kwargs = {"device": device, "dtype": dtype}

        self.in_features = in_features
        self.out_features = out_features

        if mask.shape != (out_features, in_features):
            raise ValueError(
                f"mask must have shape ({out_features}, {in_features}), got {tuple(mask.shape)}"
            )

        # Stored as buffer so it moves with .to(device) but is not trainable.
        self.register_buffer("mask", (mask != 0).to(dtype=torch.float32))

        self.weight = nn.Parameter(torch.empty((out_features, in_features), **factory_kwargs))
        if bias:
            self.bias = nn.Parameter(torch.empty(out_features, **factory_kwargs))
        else:
            self.register_parameter("bias", None)

        self.reset_parameters()

    def reset_parameters(self):
        # Same init style as nn.Linear
        nn.init.kaiming_uniform_(self.weight, a=math.sqrt(5))
        if self.bias is not None:
            fan_in = self.in_features
            bound = 1 / math.sqrt(fan_in) if fan_in > 0 else 0
            nn.init.uniform_(self.bias, -bound, bound)

    def forward(self, input):
        # Enforce sparsity pattern every forward pass
        masked_weight = self.weight * self.mask.to(self.weight.dtype)
        return F.linear(input, masked_weight, self.bias)

    def extra_repr(self):
        return f"in_features={self.in_features}, out_features={self.out_features}, bias={self.bias is not None}"
    



class Network(nn.Module):
    def __init__(self, layers: list[int], gate: list[float], threshold: list[float], decay: list[float], refractory_power: list[float], sparsity: int = -1 ):
        super().__init__()
        
        if sparsity == -1:
            # Generate the weights and biases for the fully connected layers
            self.fc_layers = nn.ModuleList([
                nn.Linear(a,b) for a, b in zip(layers[:-1], layers[1:])
            ])
        else:
            masks = [
                self._build_random_mask(in_features, out_features, sparsity)
                for in_features, out_features in zip(layers[:-1], layers[1:])
            ]
            self.fc_layers = nn.ModuleList([
                MaskedLinear(in_features, out_features, mask)
                for mask, in_features, out_features in zip(masks, layers[:-1], layers[1:])
            ])

        # guarantees that the gate is always below the threshold, otherwise the neuron would never fire.
        neurons = []
        for n, g, t, d, r in zip(layers[1:], gate, threshold, decay, refractory_power): 
            if g >= t:
                g = t - 1
            neurons.append(Neuron(n=n, 
                                  gate=torch.full((n,),g,dtype=torch.float32) * torch.rand(n), 
                                  threshold=torch.full((n,),t,dtype=torch.float32) * torch.rand(n), 
                                  decay=torch.full((n,),d,dtype=torch.float32) * torch.rand(n), 
                                  refractory_power=torch.full((n,),r,dtype=torch.float32) * torch.rand(n)
                        )
            )

        self.lif_layers = nn.ModuleList(neurons)

        self.W_inh = nn.Parameter(torch.rand(layers[-1], layers[-1]) * (torch.ones(layers[-1], layers[-1]) - torch.eye(layers[-1])))

    @staticmethod
    def _build_random_mask(in_features: int, out_features: int, sparsity: int) -> torch.Tensor:
        # Build binary mask with exactly k active input connections per output neuron.
        k = max(0, min(sparsity, in_features))
        mask = torch.zeros((out_features, in_features), dtype=torch.float32)
        if k == 0:
            return mask
        for out_idx in range(out_features):
            active_inputs = torch.randperm(in_features)[:k]
            mask[out_idx, active_inputs] = 1.0
        return mask
    
    def forward(self, spikes: torch.Tensor, states: list, prev_output: torch.Tensor | None) -> tuple[torch.Tensor, list[NeuronState]]:
        new_membrane_potentials = []

        for i, (fc_layer, lif_layer, state) in enumerate(zip(self.fc_layers, self.lif_layers, states)):
            # Takes in a spike and returns the actual input to the neuron, which is the weighted sum of the input spikes. This is where the synaptic weights are applied.
            input_currents = fc_layer(spikes)

            if i == len(self.fc_layers) - 1 and prev_output is not None:
                # Apply inhibitory connections to the output layer
                state = NeuronState(v=state.v + prev_output @ self.W_inh.T)

            # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
            spikes, new_membrane_potential = lif_layer(input_currents , state)
            new_membrane_potentials.append(new_membrane_potential)

        return spikes, new_membrane_potentials

if __name__ == '__main__':
    net = Network([10, 10, 10, 10, 10], [0,0.3],[0.3, 1], [2,16], [1,4], sparsity=5)