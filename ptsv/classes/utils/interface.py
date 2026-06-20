from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
import re

logger = getLogger(__name__)

PARAM_RE = re.compile(
    r"parameter\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)"
)
IO_RE = re.compile(
    r"(input|output)\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)"
)

@dataclass
class SvParameter:
    type: str
    name: str
    size: str = str()
    unpacked_size: str = str()
    value: str | int | None = None 

    def assemble(self):
        return f"parameter {self.type}{" "+self.size if self.size else ""} {self.name}{" "+self.unpacked_size if self.unpacked_size else ""} = {str(self.value)}"

    def match(self):
        return f".{self.name}({self.value if self.value else self.name})"

@dataclass
class SvParameters:
    type: list[str] | str = str()
    name: list[str] | str = str()
    size: list[str] | str = str()
    unpacked_size: list[str] | str = str()
    value: list[str] | str = str()

    def parse(self):
        params: list[SvParameter] = []
        count = max([len(getattr(self, param)) for param in self.__dataclass_fields__ if isinstance(getattr(self, param), list)])
        for i in range(count):
            params.append(SvParameter(
                type=self.type[i] if isinstance(self.type, list) else self.type,
                name=self.name[i] if isinstance(self.name, list) else self.name,
                size=self.size[i] if isinstance(self.size, list) else self.size,
                unpacked_size=self.unpacked_size[i] if isinstance(self.unpacked_size, list) else self.unpacked_size,
                value=self.value[i] if isinstance(self.value, list) else self.value
            ))
        return params

@dataclass
class SvIO:
    io_type: str
    name: str
    size: str
    unpacked_size: str = str()
    value: str | None = None

    def assemble(self):
        return f"{self.io_type} {self.size} {self.name}{" "+self.unpacked_size if self.unpacked_size else ""}"

    def match(self):
        return f".{self.name}({self.value if self.value else self.name})"

class InterfaceMismatch(Exception):
    def __init__(self, expected_interface, actual_interface) -> None:
        msg = "Python Interface doesn't match SV Interface.\n"\
                "Check your Python code against your System Verilog."
        print(f"EXPECTED: {expected_interface}")
        print(f"RECEIVED: {actual_interface}")
        super().__init__(msg)

@dataclass
class _Interface:
    name: str
    io: list[SvIO]
    params: list[SvParameter]
    sv: Path | None
    
    def read_file(self):
        sv_params: dict[str, SvParameter] = {}
        sv_io: dict[str, SvIO] = {}
        module_name: str = ""

        if self.sv:
            lines = open(self.sv).read().splitlines()
            module_name = self.sv.stem
            for line in lines:
                if "parameter" in line:
                    for p in re.finditer(PARAM_RE, line):
                        sv_params[p.group(3)] = SvParameter(
                            name=p.group(3), type=p.group(1), size=p.group(2), unpacked_size=p.group(4) if len(p.groups()) == 5 else ""
                        )

                if "input" in line or "output" in line:
                    for io in re.finditer(IO_RE, line):
                        sv_io[io.groups()[-1]] = SvIO(
                            io_type=io.group(1),
                            size=io.group(2),
                            name=io.groups()[-1],
                            unpacked_size=io.group(3),
                            )
        return (module_name, sv_params, sv_io)

    def __post_init__(self):
        if self.sv:
            (name, params, io) = self.read_file()
            actual_interface = [self.name, self.params, self.io]
            expected_interface = [name, params, io]
            if actual_interface != expected_interface:
                raise InterfaceMismatch(expected_interface, actual_interface)


