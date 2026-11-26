"""Узлы абстрактного синтаксического дерева."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple, Union


@dataclass(frozen=True)
class Number:
    """Целое число."""

    value: int
    line: int
    column: int


@dataclass(frozen=True)
class Array:
    """Массив значений."""

    items: Tuple["Node", ...]
    line: int
    column: int


@dataclass(frozen=True)
class Pair:
    """Пара «имя => значение» внутри словаря."""

    key: str
    value: "Node"
    line: int
    column: int


@dataclass(frozen=True)
class Dictionary:
    """Словарь."""

    pairs: Tuple[Pair, ...]
    line: int
    column: int


@dataclass(frozen=True)
class Reference:
    """Ссылка на константу в константном выражении."""

    name: str
    line: int
    column: int


@dataclass(frozen=True)
class BinaryOp:
    """Бинарная операция: + - * / или функция mod."""

    operator: str
    left: "Node"
    right: "Node"
    line: int
    column: int


@dataclass(frozen=True)
class Define:
    """Объявление константы (define имя значение);"""

    name: str
    value: "Node"
    line: int
    column: int


Node = Union[Number, Array, Dictionary, Reference, BinaryOp]
Statement = Union[Node, Define]
