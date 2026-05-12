import torch

def latency_encode(inp: torch.Tensor, T: int) -> torch.Tensor:
    # Takes in pixel intensities in [0, 1] and encodes them as spike times over T time steps.
    # Used only as input encoding for the first layer of the network.
    spike_times = ((1.0 - inp) * T).long().clamp(0, T - 1)
    t_indices = torch.arange(T, device=inp.device).view(T, 1, 1)
    spikes = (spike_times.unsqueeze(0) == t_indices).float()
    return spikes