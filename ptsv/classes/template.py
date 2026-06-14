from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
import re
from typing import Any

logger = getLogger(__name__)


@dataclass
class SvParameter:
    type: str
    name: str
    value: Any = None
    size: str = str()
    unpacked_size: str = str()

    def assemble(self):
        return f"parameter {self.type}{" "+self.size if self.size else ""} {self.name}{" "+self.unpacked_size if self.unpacked_size else ""} = {str(self.value)}"

    def match(self, value: str | None):
        return f".{self.name}({value if value else self.name})"


@dataclass
class SvIO:
    io_type: str
    name: str
    size: str
    unpacked_size: str = str()

    def assemble(self):
        return f"{self.io_type} {self.size} {self.name}{" "+self.unpacked_size if self.unpacked_size else ""}"

    def match(self, value: str | None):
        return f".{self.name}({value if value else self.name})"


PARAM_RE = re.compile(
    r"parameter\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)"
)
IO_RE = re.compile(
    r"(input|output)\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)"
)

@dataclass
class Template:
    file: Path

    def __post_init__(self):
        lines = open(self.file).read().splitlines()
        self.module_name = self.file.stem
        self.params: dict[str, SvParameter] = {}
        self.io: dict[str, SvIO] = {}
        for line in lines:
            if "parameter" in line:
                for p in re.finditer(PARAM_RE, line):
                    self.params[p.groups()[-1]] = SvParameter(
                        name=p.groups()[-1], type=p.group(1), size=p.group(2)
                    )

            if "input" in line or "output" in line:
                for io in re.finditer(IO_RE, line):
                    self.io[io.groups()[-1]] = SvIO(
                        io_type=io.group(1),
                        size=io.group(2),
                        name=io.groups()[-1],
                        unpacked_size=io.group(3),
                        )
