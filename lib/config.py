"""Reading YAML configuration files.

Two things here that a bare `yaml.safe_load` does not give you:

- **Unknown keys are an error.** A typo in a config file is otherwise silent -
  the value is ignored and the default is used, and you find out when the run
  produces something you did not ask for.
- **Keys are kebab-case in the file and snake_case in Python.** The rest of the
  repo's YAML (`CI/pipelines/*.yaml`, every `tb.yaml`) is kebab-case, so
  configuration reads the same way, but the loaded dictionary can be handed
  straight to argparse or to a constructor.
"""

from pathlib import Path
from typing import Any

import yaml


class ConfigError(Exception):
    """A config file that cannot be used as written."""


def _snake(key: str) -> str:
    return key.replace("-", "_")


def read_yaml(path: Path | str) -> dict:
    """Load a YAML file, or raise ConfigError saying which one and why."""
    path = Path(path)
    try:
        with open(path, "r") as handle:
            loaded = yaml.safe_load(handle)
    except FileNotFoundError:
        raise ConfigError(f"No config file at {path}")
    except yaml.YAMLError as error:
        raise ConfigError(f"{path} is not valid YAML: {error}") from error

    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ConfigError(f"{path} should hold a mapping, not {type(loaded).__name__}")
    return loaded


def load_config(
    path: Path | str,
    known: dict[str, Any],
    paths: set[str] = frozenset(),
) -> dict:
    """Read `path` and return its values keyed the way Python wants them.

    `known` is the full set of settings with their fallbacks; anything in the
    file that is not in it is rejected rather than ignored. `paths` names the
    settings that should come back as `Path` objects - YAML has no path type,
    and argparse only applies its `type=` to strings it took off the command
    line, so the conversion has to happen here.
    """
    loaded = read_yaml(path)

    values: dict[str, Any] = {}
    unknown: list[str] = []

    for key, value in loaded.items():
        name = _snake(str(key))
        if name not in known:
            unknown.append(str(key))
            continue
        values[name] = Path(value) if name in paths and value is not None else value

    if unknown:
        # Suggest the real spelling rather than just refusing: a config file is
        # usually wrong by one character.
        options = ", ".join(sorted(key.replace("_", "-") for key in known))
        raise ConfigError(
            f"{path} sets unknown option(s): {', '.join(sorted(unknown))}.\n"
            f"Known options are: {options}"
        )

    return values
