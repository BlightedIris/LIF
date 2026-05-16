import torch
import torch.nn as nn
from neuron import Neuron, NeuronState

class Network(nn.Module):
    def __init__(self, layers: list[int], gate: list[float], threshold: list[float], decay: list[float], refractory_power: list[float]):
        super().__init__()
        
        # Generate the weights and biases for the fully connected layers
        self.fc_layers = nn.ModuleList([
            nn.Linear(a,b) for a, b in zip(layers[:-1], layers[1:])
        ])

        # guarantees that the gate is always below the threshold, otherwise the neuron would never fire.
        neurons = []
        for n, g, t, d, r in zip(layers[1:], gate, threshold, decay, refractory_power):
            if g >= t:
                g = t - 1
            neurons.append(Neuron(n=n, gate=g, threshold=t, decay=d, refractory_power=r))

        self.lif_layers = nn.ModuleList(neurons)

        # creates a learnable weight matrix that dictates inhiubitions in the final layer.
        # NOTE: This part of the code will have to evolve with the FPGA design. 
        # Right now, only the output layer has lateral inhibition, so we can get away with one weight matrix.
        # If we add more layers with inhibition, we'll need more matrices
        # Thus increasing silicon area and potentially making it impossible to fit on the FPGA.
        self.W_inh = nn.Parameter(-50.0 * (torch.ones(layers[-1], layers[-1]) - torch.eye(layers[-1])))
    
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