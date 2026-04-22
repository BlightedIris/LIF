import logging
import sys
from math import floor
from typing import Any, Mapping, Literal

#logging library magic
logging.SUCCESS = 21
logging._levelToName[logging.SUCCESS] = "SUCCESS"
logging._nameToLevel["SUCCESS"] = logging.SUCCESS

logging.FAILURE = 22
logging._levelToName[logging.FAILURE] = "FAILURE"
logging._nameToLevel["FAILURE"] = logging.FAILURE

class Formatter(logging.Formatter):
    def __init__(self, fmt: str | None = None, datefmt: str | None = None, style: Literal['%'] | Literal['{'] | Literal['$'] = "%", validate: bool = True, *, defaults: Mapping[str, Any] | None = None) -> None:
        super().__init__(fmt, datefmt, style, validate, defaults=defaults)
        grey = "\x1b[38;20m"
        yellow = "\x1b[33;20m"
        red = "\x1b[31;20m"
        bold_red = "\x1b[31;1m"
        reset = "\x1b[0m"
        green_bg = "\x1b[42m"
        red_bg = "\x1b[41m"
        white = "\x1b[37m"
        format = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"

        self.FORMATS = {
            logging.DEBUG: white + format + reset,
            logging.INFO: grey + format + reset,
            logging.WARNING: yellow + format + reset,
            logging.ERROR: red + format + reset,
            logging.CRITICAL: bold_red + format + reset,
            logging.SUCCESS: green_bg + format + reset,
            logging.FAILURE: red_bg + format + reset
        }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)

class Logger(logging.Logger):
    def __init__(self, name: str, level: int | str = 0) -> None:
        super().__init__(name, level)

    @staticmethod
    def getLogger(name, level=logging.DEBUG):
        return logging.getLogger(name)

    def section(self, header, message: str, width=100, separator="-", decorator="", level=None):
        if not level:
            level = self.level
        padded = floor((width - len(header))/ 2 - 2) * separator
        header = padded + " " + decorator + header + decorator + " " + padded
        self.log(level, header)
        self.log(level, "")
        for m in message.splitlines():
            self.log(level, m)
        self.log(level, "")
        self.log(level, len(header) * separator)

    def title(self, title: str, width=100, separator="-", decorator="", level=logging.INFO):
        padded = floor((width - len(title))/ 2 - 2) * separator
        header = padded + " " + decorator + title + decorator + " " + padded
        self.log(level, header)

    def separator(self, width=100, separator="-", level=logging.INFO):
        self.log(level, width*separator)

    def success(self, message):
        self.log(logging.SUCCESS, message)

    def failure(self, message):
        self.log(logging.FAILURE, message)

def configure_global_logger():
    logging.setLoggerClass(Logger)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(Formatter())

    file_handler = logging.FileHandler(filename="app.log", encoding='utf-8', mode='w+')

    logging.basicConfig(
        encoding='utf-8',
        datefmt="%Y-%m-%d %H:%M:%S",
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        level=logging.DEBUG,
        handlers=[
            stream_handler,
            file_handler
            ]
        )
