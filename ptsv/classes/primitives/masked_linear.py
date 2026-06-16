import torch
import torch.nn as nn
import math
import torch.nn.functional as F


class MaskedLinear(nn.Module):
    """
    Drop-in linear layer with a fixed binary connection mask.
    mask shape must be (out_features, in_features).
    """

    def __init__(self, in_features, out_features, mask, dtype=None):
        super().__init__()
        factory_kwargs = {
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "dtype": dtype,
        }

        self.in_features = in_features
        self.out_features = out_features

        if mask.shape != (out_features, in_features):
            raise ValueError(f"mask must have shape ({out_features}, {in_features}), got {tuple(mask.shape)}")

        # Stored as buffer so it moves with .to(device) but is not trainable.
        self.mask: torch.Tensor
        self.register_buffer("mask", (mask != 0).to(dtype=torch.float32))

        self.weights = nn.Parameter(
            torch.empty((out_features, in_features), **factory_kwargs)
        )
        self.biases = nn.Parameter(torch.empty(out_features, in_features, **factory_kwargs))
        self.reset_parameters()

    def reset_parameters(self):
        # Same init style as nn.Linear
        nn.init.kaiming_uniform_(self.weights, a=math.sqrt(5))
        if self.BIAS is not None:
            fan_in = self.in_features
            bound = 1 / math.sqrt(fan_in) if fan_in > 0 else 0
            nn.init.uniform_(self.biases, -bound, bound)

    def forward(self, input):
        masked_weight = self.weights * self.mask.to(dtype=self.weights.dtype)
        masked_bias = self.biases * self.mask.to(dtype=self.biases.dtype)
        return F.linear(input, masked_weight, masked_bias)

    def extra_repr(self):
        return f"in_features={self.in_features}, out_features={self.out_features}, bias={self.biases is not None}"

