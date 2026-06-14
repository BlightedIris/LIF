import torch
from pathlib import Path
import sys
import importlib.util
import inspect
from logging import getLogger

logger = getLogger(__name__)


def export_model(model, export_dir: Path):
    try:
        location = inspect.getfile(model.__class__)
    except TypeError:
        module = sys.modules.get(model.__class__.__module__)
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
    root = Path(__file__).parent / "datatypes"
    sys.path.insert(0, str(root.parent))
    add_dataclasses_to_safe_globals(root=root)
    data = torch.load(path, map_location="cpu", weights_only=True)

    spec = importlib.util.spec_from_file_location(data["class_name"], data["location"])
    module = importlib.util.module_from_spec(spec)
    sys.modules[data["class_name"]] = module
    spec.loader.exec_module(module)

    cls = getattr(module, data["class_name"])
    model = cls(**data["init_props"])
    model.load_state_dict(data["state_dict"])
    model.eval()

    logger.debug(model)

    return model
