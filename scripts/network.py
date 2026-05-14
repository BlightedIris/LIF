import torch
import torch.nn as nn
from neuron import Neuron

class Network(nn.Module):
    # TODO think about how to pass individual inhibitions to each output neuron, instead of a single inhibition strength for all neurons. 
    # Maybe a matrix of inhibition strengths that is applied to the previous output spikes and added to the input of the output layer.
    # NOTE: the inhibition per synapse corresponds to negative weights. 
    # It is possible that the optimiser will learn to make some of these weights positive, which would correspond to excitatory connections,
    # and some negative, which would correspond to inhibitory connections.
    # This could be an interesting emergent behaviour, but it might also make training unstable. We could try both and see what happens.
    def __init__(self, layers: list[int]):
        super().__init__()
        
        # Linear also generates parameters (weights and biases) that are exposed to the optimiser!
        # A bias in this context is a representation of tonic depolarization — a constant input current that makes the neuron more likely to fire.
        # It might be useful, but we can also try without it (by setting bias=False) and see if the network can learn to work without it.
        self.fc_layers = nn.ModuleList([
            nn.Linear(a, b) for a, b in zip(layers[:-1], layers[1:])
        ])

        self.lif_layers = nn.ModuleList([
            Neuron(threshold=1000, decay=8, gate=200, refractory_power=2) for _ in layers[1:]
        ])

        n_outputs = layers[-1]

        # Inhibitory connections between output neurons: learnable parameter!
        W_inh = -50.0 * (torch.ones(n_outputs, n_outputs) - torch.eye(n_outputs))
        self.W_inh = nn.Parameter(W_inh)
 
        self.output_idx = len(self.lif_layers) - 1

    def forward(self, inp: torch.Tensor, states: list, prev_out: torch.Tensor | None = None) -> tuple[torch.Tensor, list]:
        new_states = []

        for i, (fc, lif, state) in enumerate(zip(self.fc_layers, self.lif_layers, states)):
            inp = fc(inp)

            if i == self.output_idx and prev_out is not None:
                # Add inhibition from previous output spikes to the input of the output layer.
                inp = inp + prev_out @ self.W_inh.T
 
            inp, new_state = lif(inp, state)
            new_states.append(new_state)

        return inp, new_states