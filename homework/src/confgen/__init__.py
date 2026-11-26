"""Транслятор учебного конфигурационного языка (вариант 31) в JSON."""

from confgen.errors import ConfigError, ConfigEvalError, ConfigSyntaxError
from confgen.translator import to_json, to_python

__all__ = [
    "ConfigError",
    "ConfigEvalError",
    "ConfigSyntaxError",
    "to_json",
    "to_python",
]
