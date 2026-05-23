# This file serves to convert weight and parameter data
# From trained models into a system_verilog module that can be used for inference on an FPGA.

import torch
import torch.nn as nn
from enum import Enum
from network import Network

class ParameterType(Enum):
    WEIGHT = 1
    BIAS = 2
    GATE = 3
    THRESHOLD = 4
    DECAY = 5
    REFRACTORY_POWER = 6

def extract_parameter_values(model: nn.Module):
    for parameter in model.named_parameters():
        print(parameter)

def main():
    return True


if __name__ == '__main__':
    # Parameter ranges for the model. The training loop will randomly sample from these ranges for each layer.
    device = "cuda" if torch.cuda.is_available() else "cpu"
    learning_rate = 1

    MAX_THRESHOLD = 1
    MIN_THRESHOLD = 0.5
    MIN_GATE = 0.1
    MAX_GATE = 0.5
    MIN_DECAY = 8
    MAX_DECAY = 16
    MIN_REFRACTORY_POWER = 2
    MAX_REFRACTORY_POWER = 4
        
    # Network layers
    LAYERS = [1,2,3]

    model = Network(layers=LAYERS, 
                    gate=[MIN_GATE, MAX_GATE], 
                    threshold=[MIN_THRESHOLD, MAX_THRESHOLD], 
                    decay=[MIN_DECAY, MAX_DECAY], 
                    refractory_power=[MIN_REFRACTORY_POWER, MAX_REFRACTORY_POWER]).to(device)

    # --- Optimiser ---
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    optimizer.zero_grad()

    extract_parameter_values(model)

    # Are there some standards that we can obey/make up and follow for the structure of parameters inside of neurons and networks.
    # - We need to create a parser & standards/language common to all networks for the compiler to work.

    # 