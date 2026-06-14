from math import floor
import torch
from random import randint
from ptsv import SvIO, SvParameter


def build_random_mask(
    in_features: int, out_features: int, sparsity: float
) -> torch.Tensor:
    k = max(0, min(floor(sparsity * in_features), in_features))
    mask = torch.zeros((out_features, in_features), dtype=torch.float32)
    if k == 0:
        return mask
    for out_idx in range(out_features):
        active_inputs = torch.randperm(in_features)[:k]
        mask[out_idx, active_inputs] = 1.0
    return mask


def build_diagonal_mask(input_features, output_features, sparsity):
    # Absolutely dog shit // DO NOT USE lol
    return torch.tensor(
        [
            (
                [0] * i
                + [1] * floor(sparsity * input_features)
                + [0] * (input_features - floor(sparsity * input_features) - i)
            )[:input_features]
            for i, _ in enumerate(range(output_features))
        ]
    )


def build_spaced_mask(input_features, output_features, sparsity):
    # Worse and less useful than the random mask // DO NOT USE unless for experimentation /
    template = (
        ([1] + [0] * floor(1 / sparsity)) * floor(input_features * sparsity)
        + [0] * (input_features - floor(sparsity * input_features))
    )[:input_features]
    masks = []
    for _ in range(output_features):
        offset = randint(0, len(template))
        masks.append(template[offset:] + template[:offset])

    return torch.tensor(masks)


def make_module_header(name, parameters: list[SvParameter], io: list[SvIO]):
    if parameters:
        string = f"module {name} " + "#(\n"
        for parameter in parameters[:-1]:
            string += f"\t{parameter.assemble()},\n"
        string += f"\t{parameters[-1].assemble()}\n)(\n"
    else:
        string = f"module {name}" + "(\n"

    for i in io[:-1]:
        string += f"\t{i.assemble()},\n"
    string += f"\t{io[-1].assemble()}\n);\n"

    return string
