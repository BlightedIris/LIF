import torch

def latency_encode(stimulus_intensity: torch.Tensor, time_steps: int) -> torch.Tensor:
    """
    Literally only does this:
    If input value is important (close to 1.0), it should spike early (close to t=0).
    If input value is unimportant (close to 0.0), it should spike late (close to t=time_steps-1).
    Then we get a table of spikes per neuron per timestep, which is what the network expects as input.
    """
    spike_times = ((1.0 - stimulus_intensity) * time_steps).long().clamp(0, time_steps - 1)
    t_indices = torch.arange(time_steps, device=stimulus_intensity.device).view(time_steps, 1, 1)
    spikes = (spike_times.unsqueeze(0) == t_indices).float()
    return spikes

def save_network_weights(network, export_dir, weights_only=True):
    if weights_only:
        torch.save(network.state_dict(), export_dir)
    else:
        torch.save(network, export_dir)
