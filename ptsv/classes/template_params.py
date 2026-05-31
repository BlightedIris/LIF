from dataclasses import dataclass, field
from pathlib import Path
from ..exceptions import NoTemplateFile
import re

@dataclass
class TemplateParams:
    template_file: Path | None = None
    params: dict = field(default_factory=dict)

    def _get_line_param(self, line):
        m = [ma for ma in re.findall(r'[A-Z_]*\b', line) if ma]
        if m:
            return m[0]

    def render_template(self, path: Path):
        in_param_section = False
        if not self.template_file:
            raise NoTemplateFile
        lines = self.template_file.open().read().splitlines()
        module_title_changed = False
        with open(path, "w+") as f:
            if self.params:
                for i, line in enumerate(lines):
                    if f"module {self.template_file.stem}" in line and not module_title_changed:
                        line = line.replace(f"module {self.template_file.stem}", f"module {path.stem}")
                        module_title_changed = True
                    if "parameter" in line:
                        in_param_section = True
                        param = self._get_line_param(line)
                        trailing_comma = "," if line.rstrip()[-1] == "," else ""
                        line = line.rstrip(",").rstrip() + " = " + str(self.params[param]) + trailing_comma
                    elif in_param_section and "parameter" not in line and line:
                        break
                    lines[i] = line
            for line in lines:
                f.write(line + "\n") 