import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from neuron import Neuron, NeuronState
from math import floor
from random import randint
from classes import ConnectionTypes
import sys
sys.path.insert(0, "..")
from ptsv import Layer, Props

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
        masked_weight = self.weight * self.mask.to(dtype=self.weight.dtype)
        # Keep one bias value per output neuron; zero it only if the neuron has no incoming synapses.
        masked_bias = self.bias * self.mask.any(dim=1).to(dtype=self.bias.dtype)
        return F.linear(input, masked_weight, masked_bias)

    def extra_repr(self):
        return f"in_features={self.in_features}, out_features={self.out_features}, bias={self.bias is not None}"


class Network(nn.Module):
    def __init__(self, 
                 layers: list[Layer],
                 sparsity: float = -1, connection_type: ConnectionTypes | int = ConnectionTypes.fc ):
        super().__init__()

        if isinstance(connection_type, int):
            connection_type = ConnectionTypes(connection_type)
        
        self.init_props = Props(**{
            "layers": layers,
            "sparsity": sparsity,
            "connection_type": connection_type.value
        })

        if sparsity <= 0 or sparsity == 1 or connection_type == ConnectionTypes.fc:
            # Generate the weights and biases for the fully connected layers
            self.fc_layers = nn.ModuleList([
                nn.Linear(a.neuron_count,b.neuron_count) for a, b in zip(layers[:-1], layers[1:])
            ])
        else:
            match connection_type:
                case ConnectionTypes.sprse_r:
                    masks = [
                        self._build_random_mask(in_layer.neuron_count, out_layer.neuron_count, sparsity)
                        for in_layer, out_layer in zip(layers[:-1], layers[1:])
                    ]
                case ConnectionTypes.sprse_d:
                    masks = [
                        self._build_diagonal_mask(in_layer.neuron_count, out_layer.neuron_count, sparsity)
                        for in_layer, out_layer in zip(layers[:-1], layers[1:])
                    ]
                case ConnectionTypes.sprse_s:
                    masks = masks = [
                        self._build_spaced_mask(in_layer.neuron_count, out_layer.neuron_count, sparsity)
                        for in_layer, out_layer in zip(layers[:-1], layers[1:])
                    ]
            
            self.fc_layers = nn.ModuleList([
                MaskedLinear(in_layer.neuron_count, out_layer.neuron_count, mask)
                for mask, in_layer, out_layer in zip(masks, layers[:-1], layers[1:])
            ])

        neurons = []
        for layer in layers[1:]:
            n = layer.neuron_count
            neurons.append(Neuron(n=n, 
                                  gate=torch.full((n,), 1, dtype=torch.float32) * torch.rand(n), 
                                  threshold=torch.full((n,), 1, dtype=torch.float32) * torch.rand(n), 
                                  decay=torch.full((n,), 1, dtype=torch.float32) * torch.rand(n), 
                                  refractory_power=torch.full((n,), 1, dtype=torch.float32) * torch.rand(n)
                        )
            )

        self.lif_layers = nn.ModuleList(neurons)

        self.W_inh = nn.ParameterList(
                    [nn.Parameter(torch.rand(layer.neuron_count, layer.neuron_count) * (torch.ones(layer.neuron_count, layer.neuron_count) - torch.eye(layer.neuron_count))) if layer.inhibition 
                    else nn.Parameter(torch.zeros(layer.neuron_count, layer.neuron_count) , requires_grad=False)
                    for layer in layers[1:]]
                    )
        
        # Lazily initialized from runtime batch/device in forward.
        self.prev_spikes: list[torch.Tensor | None] = [None for _ in layers[1:]]
        
    @staticmethod
    def _build_random_mask(in_features: int, out_features: int, sparsity: float) -> torch.Tensor:
        # Build binary mask with exactly k active input connections per output neuron.
        k = max(0, min(floor(sparsity*in_features), in_features))
        mask = torch.zeros((out_features, in_features), dtype=torch.float32)
        if k == 0:
            return mask
        for out_idx in range(out_features):
            active_inputs = torch.randperm(in_features)[:k]
            mask[out_idx, active_inputs] = 1.0
        return mask
    
    @staticmethod
    def _build_diagonal_mask(input_features, output_features, sparsity):
        # Absolutely dog shit // DO NOT USE lol
        return torch.tensor([
                ([0] * i + [1] * floor(sparsity*input_features) + [0] * (input_features - floor(sparsity*input_features) - i))[:input_features] for i, _ in enumerate(range(output_features)) 
            ])
    
    @staticmethod
    def _build_spaced_mask(input_features, output_features, sparsity):
        # Worse and less useful than the random mask // DO NOT USE unless for experimentation /
        template = (([1] + [0] * floor(1/sparsity)) * floor(input_features*sparsity) + [0] * (input_features - floor(sparsity*input_features)))[:input_features]
        masks = []
        for _ in range(output_features):
            offset = randint(0, len(template))
            masks.append(template[offset:] + template[:offset] )
    
        return torch.tensor(masks)
    
    def forward(self, spikes: torch.Tensor, states: list) -> tuple[torch.Tensor, list[NeuronState]]:
        if len(states) != len(self.lif_layers):
            raise ValueError(
                f"states length ({len(states)}) must match lif_layers length ({len(self.lif_layers)})"
            )

        new_membrane_potentials = []

        for i, (fc_layer, lif_layer, state, inhb) in enumerate(zip(self.fc_layers, self.lif_layers, states, self.W_inh)):
            # Takes in a spike and returns the actual input to the neuron, which is the weighted sum of the input spikes. This is where the synaptic weights are applied.
            input_currents = fc_layer(spikes)

            prev_spikes = self.prev_spikes[i]
            if (
                prev_spikes is None
                or prev_spikes.shape != state.v.shape
                or prev_spikes.device != state.v.device
                or prev_spikes.dtype != state.v.dtype
            ):
                prev_spikes = torch.zeros_like(state.v)
                self.prev_spikes[i] = prev_spikes

            # Apply per-layer recurrent inhibition from previous timestep spikes.
            state = NeuronState(v=state.v + prev_spikes @ inhb.T)

            # pass the input currents to the LIF layer, which will apply the LIF dynamics and return the new spikes and the new state of the neurons.
            spikes, new_membrane_potential = lif_layer(input_currents , state)
            
            # Keep the recurrence state as a cache of spike values, not a growing autograd graph.
            self.prev_spikes[i] = spikes.detach()
            
            new_membrane_potentials.append(new_membrane_potential)

        return spikes, new_membrane_potentials

    def clear_spikes(self):
        for i in range(len(self.prev_spikes)):
            self.prev_spikes[i] = None

if __name__ == '__main__':
    net = Network([
        Layer(10, False),
        Layer(10, False),
        Layer(10, True),
        Layer(10, True)
        ], sparsity=0.4, connection_type=ConnectionTypes.sprse_s)