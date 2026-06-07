from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
import re

logger = getLogger(__name__)

@dataclass
class SvParameter:
    sv_type: str
    sv_size: str
    sv_name: str = ""

    def assemble(self):
        return f"{self.sv_type} {self.sv_size} {self.sv_name}"

@dataclass
class SvIO:
    io_type: str
    sv_param: SvParameter

    def assemble(self):
        return f"{self.io_type} {self.sv_param.assemble()}"

PARAM_RE = re.compile(r'parameter\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)')
IO_RE    = re.compile(r'(input|output)\s+([a-z_]+(?:\s+[a-z_]+)*)\s+(?:((?:\[.*?])+)\s+)?(\w+)')

@dataclass
class Template:
    file: Path
    
    def __post_init__(self):
        lines = open(self.file).read().splitlines()
        self.module_name = self.file.stem
        self.params: dict[str, SvIO|SvParameter] = {}
        self.io = {}
        for line in lines:
            if "parameter" in line:
                for p in re.finditer(PARAM_RE,line):
                    self.params[p.groups()[-1]] = SvParameter(sv_name=p.groups()[-1],sv_type=p.group(1), sv_size=p.group(2))

            if "input" in line or "output" in line:
                for io in re.finditer(IO_RE, line):
                    self.io[io.groups()[-1]] = SvIO(
                        io_type=io.group(1),
                        sv_param=SvParameter(
                            sv_name=io.groups()[-1],
                            sv_type=io.group(2),
                            sv_size=io.group(3)
                        )
                    )
    
    def generate_module(self, **kwargs):
        indentation = kwargs["indentation"]
        name = kwargs["module_name"]
        io_match = kwargs["io_match"]
        parameter_match = kwargs["parameter_match"]

        tab = "    "
        string = tab*indentation + f"{self.module_name} #(\n"
        for param_name, parameter in self.params.items():
            string += tab*(indentation+1) + f".{param_name}({param_name if param_name in parameter_match.keys() else "ERROR"})" + "\n"
        string += tab*indentation + ") " + name + " (\n"
        for io_name, io in self.io.items():
            string += tab*(indentation+1) + f".{io_name}({io_name if (io_name in io_match.keys() and io.sv_param.sv_size is None) else "ERROR"})" + "\n"
        string += tab*indentation+");\n"
        
        return string