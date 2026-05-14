"""
GUIDE 1: BUILDING THE NETWORK
==============================

An nn.Module is a container for:
  - Learnable parameters (weights, biases) — registered via nn.Linear, nn.Parameter etc.
  - Non-learnable buffers (fixed tensors) — registered via register_buffer()
  - Forward logic — defined in forward()

PyTorch tracks everything registered to the module. When you call
optimizer = torch.optim.Adam(model.parameters()), it finds all registered
parameters automatically. Buffers (like W_inh below) are NOT included.
"""

import torch
import torch.nn as nn
from norse.torch import LIFCell, LIFState


class SpikingMNIST(nn.Module):
    def __init__(
        self,
        n_inputs: int = 784,    # 28x28 pixels, flattened
        n_hidden: int = 256,    # hidden layer size — a hyperparameter you tune
        n_outputs: int = 10,    # one neuron per digit class
        inh_strength: float = 0.2,  # lateral inhibition weight
    ):
        super().__init__()

        # --- Linear layers ---
        # nn.Linear(in, out) creates a weight matrix [out, in] and bias [out]
        # These are the learnable synaptic weights between layers
        # They have NO temporal dynamics — they just project one vector to another
        self.fc1 = nn.Linear(n_inputs, n_hidden)
        self.fc2 = nn.Linear(n_hidden, n_outputs)

        # --- LIF layers ---
        # LIFCell wraps the LIF dynamics you implemented manually earlier
        # It takes (input, state) -> (spikes, new_state)
        # It does NOT contain weights — fc1/fc2 do that job
        # Think of it as: fc projects, LIF decides whether to spike
        self.lif1 = LIFCell()
        self.lif2 = LIFCell()

        # --- Lateral inhibition matrix ---
        # Fixed (non-learnable) weight matrix for WTA competition at output layer
        # Diagonal = 0 (neuron doesn't inhibit itself)
        # Off-diagonal = -inh_strength (every other neuron gets inhibited)
        #
        # register_buffer() attaches this tensor to the module WITHOUT making it
        # a learnable parameter. It will:
        #   - move with the model when you call .to(device)
        #   - be saved/loaded with state_dict()
        #   - NOT appear in model.parameters()
        W_inh = -inh_strength * (torch.ones(n_outputs, n_outputs) - torch.eye(n_outputs))
        self.register_buffer("W_inh", W_inh)

        self.n_outputs = n_outputs

    def forward(
        self,
        x: torch.Tensor,        # [batch, 784] — one timestep of input spikes
        state1: LIFState | None,  # hidden layer state (None = auto-initialise)
        state2: LIFState | None,  # output layer state (None = auto-initialise)
        prev_out: torch.Tensor | None = None,  # previous timestep output spikes for inhibition
    ) -> tuple[torch.Tensor, LIFState, LIFState]:
        """
        Forward pass for ONE timestep.

        The caller (training loop) is responsible for:
          - iterating over timesteps
          - passing state back in each step
          - collecting output spikes across time

        This module only handles a single step. That separation is intentional —
        it keeps the network definition clean and the loop logic visible.
        """

        # 1. Project input to hidden dimension
        #    x: [batch, 784] -> [batch, 256]
        #    fc1 applies: x @ W.T + b
        x = self.fc1(x)

        # 2. Apply LIF dynamics at hidden layer
        #    spikes1: [batch, 256] — binary (0.0 or 1.0 per neuron)
        #    state1:  updated membrane voltages etc. — passed back next timestep
        spikes1, state1 = self.lif1(x, state1)

        # 3. Project hidden spikes to output dimension
        #    [batch, 256] -> [batch, 10]
        x = self.fc2(spikes1)

        # 4. Apply lateral inhibition from previous timestep's output spikes
        #    prev_out: [batch, 10] — spikes from t-1
        #    prev_out @ W_inh.T: [batch, 10] — negative current injected into each neuron
        #
        #    Why previous timestep and not current?
        #    Because current output spikes don't exist yet — we're computing them now.
        #    Inhibition is causal: a spike at t suppresses neighbours at t+1.
        if prev_out is not None:
            x = x + prev_out @ self.W_inh.T

        # 5. Apply LIF dynamics at output layer
        #    spikes2: [batch, 10] — the actual output of the network at this timestep
        spikes2, state2 = self.lif2(x, state2)

        return spikes2, state1, state2


# =============================================================================
# LATENCY ENCODER
# =============================================================================
# This lives outside the nn.Module because it's a data preprocessing step,
# not a learnable component. It has no parameters and doesn't participate
# in the computation graph (no gradients flow through it).

def latency_encode(x: torch.Tensor, T: int) -> torch.Tensor:
    """
    Convert pixel intensities to spike times.

    x:       [batch, 784], values in [0, 1]
    T:       number of timesteps
    returns: [T, batch, 784] spike tensor

    Encoding rule: bright pixel (x=1.0) -> spike at t=0 (earliest)
                   dark pixel  (x=0.0) -> spike at t=T-1 (latest) or never

    The (1 - x) inversion is the core of latency coding:
    strong input = early spike = more time to charge downstream neurons.
    """
    # spike_times: [batch, 784], integer timestep index per pixel
    spike_times = ((1.0 - x) * T).long().clamp(0, T - 1)

    # Vectorised spike tensor construction — no Python loop
    # t_indices: [T, 1, 1] broadcasts against spike_times: [1, batch, 784]
    # Result: True wherever spike_times == t, for all t simultaneously
    t_indices = torch.arange(T, device=x.device).view(T, 1, 1)
    spikes = (spike_times.unsqueeze(0) == t_indices).float()

    return spikes  # [T, batch, 784]
