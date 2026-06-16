import torch
from pathlib import Path
import sys
import importlib.util
import inspect
from logging import getLogger
from math import floor
from random import randint
from ptsv.classes import SvIO, SvParameter

logger = getLogger(__name__)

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


def export_model(model, export_dir: Path):
    try:
        location = inspect.getfile(model.__class__)
    except TypeError:
        module = sys.modules.get(model.__class__.__module__)
        if not module:
            raise ModuleNotFoundError(name=model.__class__, path=model.__class__.__module__)
        location = module.__file__
    
    output_dict = {
        "state_dict": model.state_dict(),
        "class_name": model.__class__.__name__,
        "location": location,
        "init_props": vars(model.init_props),
    }

    logger.debug(output_dict)

    torch.save(output_dict, export_dir)


def add_dataclasses_to_safe_globals(root: Path, path: Path | None = None):
    if not path:
        path = root
    elif path and not str(path.absolute()).startswith(str(root.absolute())):
        raise PermissionError(
            "Attempted to add classes that are outside of the PTSV allowed root."
        )
    for module in path.iterdir():
        if module.is_dir():
            add_dataclasses_to_safe_globals(path=module, root=root)
        elif module.suffix != ".py" or module.stem == "__init__":
            continue
        else:
            relative = module.with_suffix("").relative_to(root.parent.parent)
            dotted = ".".join(relative.parts)
            mod = importlib.import_module(dotted)

            for _, obj in inspect.getmembers(mod, inspect.isclass):
                if obj.__module__ == mod.__name__:
                    torch.serialization.add_safe_globals([obj])
                    logger.debug(f"Added {obj} to safe globals.")


def load_model(path):
    root = Path(__file__).parent / "classes"
    sys.path.insert(0, str(root.parent))
    add_dataclasses_to_safe_globals(root=root)
    data = torch.load(path, map_location="cpu", weights_only=True)

    spec = importlib.util.spec_from_file_location(data["class_name"], data["location"])
    if not spec:
        raise Exception("Failed to import spec.\nModel Loading Failed.")
    
    module = importlib.util.module_from_spec(spec)
    sys.modules[data["class_name"]] = module
    
    if not spec.loader:
        raise Exception("Failed to import spec.\nModel Loading Failed.")
    
    spec.loader.exec_module(module)
    cls = getattr(module, data["class_name"])
    model = cls(**data["init_props"])
    model.load_state_dict(data["state_dict"])
    model.eval()

    logger.debug(model)

    return model
