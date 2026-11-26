"""Лексический анализатор учебного конфигурационного языка."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from confgen.errors import ConfigSyntaxError

EOF_KIND = "EOF"

TOKEN_SPEC = (
    ("NEWLINE", r"\n"),
    ("SPACE", r"[ \t\r]+"),
    ("COMMENT", r"--[^\n]*"),
    ("ARROW", r"=>"),
    ("BADNUM", r"0[0-9]*"),
    ("NUMBER", r"[1-9][0-9]*"),
    ("NAME", r"[a-z][a-z0-9_]*"),
    ("COMMA", r","),
    ("SEMI", r";"),
    ("BANG", r"!"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("LBRACKET", r"\["),
    ("RBRACKET", r"\]"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("PLUS", r"\+"),
    ("MINUS", r"-"),
    ("STAR", r"\*"),
    ("SLASH", r"/"),
)

IGNORED_KINDS = frozenset({"SPACE", "COMMENT"})

MASTER_RE = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
)


@dataclass(frozen=True)
class Token:
    """Токен: тип, исходный текст и позиция (строка и столбец с 1)."""

    kind: str
    value: str
    line: int
    column: int


def tokenize(text: str) -> List[Token]:
    """Разбивает текст на токены; в конец добавляет токен EOF."""
    tokens: List[Token] = []
    pos = 0
    line = 1
    line_start = 0
    while pos < len(text):
        match = MASTER_RE.match(text, pos)
        column = pos - line_start + 1
        if match is None:
            message = f"недопустимый символ {text[pos]!r}"
            raise ConfigSyntaxError(message, line, column)
        kind = match.lastgroup
        value = match.group()
        if kind == "NEWLINE":
            line += 1
            line_start = match.end()
        elif kind == "BADNUM":
            message = f"число '{value}' не соответствует [1-9][0-9]*"
            raise ConfigSyntaxError(message, line, column)
        elif kind not in IGNORED_KINDS:
            tokens.append(Token(kind, value, line, column))
        pos = match.end()
    tokens.append(Token(EOF_KIND, "", line, pos - line_start + 1))
    return tokens
