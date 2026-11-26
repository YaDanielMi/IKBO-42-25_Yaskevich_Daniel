"""Высокоуровневый интерфейс: текст языка -> Python-значение / JSON."""

from __future__ import annotations

import json
from typing import Any

from confgen.evaluator import Evaluator
from confgen.lexer import tokenize
from confgen.parser import Parser

JSON_INDENT = 2


def to_python(text: str) -> Any:
    """Транслирует текст в Python-значение (int, list или dict)."""
    statements = Parser(tokenize(text)).parse_program()
    return Evaluator().run(statements)


def to_json(text: str) -> str:
    """Транслирует текст в строку JSON."""
    return json.dumps(to_python(text), ensure_ascii=False, indent=JSON_INDENT)
