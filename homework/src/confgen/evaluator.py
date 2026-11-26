"""Вычисление AST: подстановка констант и расчёт выражений."""

from __future__ import annotations

import copy
import operator
from typing import Any, Dict, List, Tuple

from confgen.ast_nodes import (
    Array,
    BinaryOp,
    Define,
    Dictionary,
    Node,
    Number,
    Reference,
    Statement,
)
from confgen.errors import ConfigEvalError

OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.floordiv,
    "mod": operator.mod,
}
DIVISION_OPERATORS = frozenset({"/", "mod"})


def type_name(value: Any) -> str:
    """Название типа значения для сообщений об ошибках."""
    if isinstance(value, list):
        return "массив"
    if isinstance(value, dict):
        return "словарь"
    return "число"


class Evaluator:
    """Вычисляет программу и хранит таблицу констант."""

    def __init__(self) -> None:
        """Создаёт пустую таблицу констант и таблицу диспетчеризации."""
        self._constants: Dict[str, Any] = {}
        self._dispatch = {
            Number: self._eval_number,
            Array: self._eval_array,
            Dictionary: self._eval_dictionary,
            Reference: self._eval_reference,
            BinaryOp: self._eval_binary,
        }

    def run(self, statements: List[Statement]) -> Any:
        """Выполняет операторы и возвращает единственное значение."""
        results: List[Tuple[Node, Any]] = []
        for statement in statements:
            if isinstance(statement, Define):
                self._define(statement)
            else:
                results.append((statement, self._eval(statement)))
        return self._single_result(results)

    def _single_result(self, results: List[Tuple[Node, Any]]) -> Any:
        """Проверяет, что значение верхнего уровня ровно одно."""
        if not results:
            raise ConfigEvalError("в программе нет значения верхнего уровня")
        _, *extra = results
        if extra:
            node = extra[0][0]
            message = "значение верхнего уровня должно быть одно"
            raise ConfigEvalError(message, node.line, node.column)
        return results[0][1]

    def _define(self, statement: Define) -> None:
        """Объявляет константу; повторное объявление запрещено."""
        if statement.name in self._constants:
            message = f"константа '{statement.name}' уже объявлена"
            raise ConfigEvalError(message, statement.line, statement.column)
        self._constants[statement.name] = self._eval(statement.value)

    def _eval(self, node: Node) -> Any:
        """Вычисляет узел по его типу."""
        return self._dispatch[type(node)](node)

    def _eval_number(self, node: Number) -> int:
        """Число вычисляется в само себя."""
        return node.value

    def _eval_array(self, node: Array) -> List[Any]:
        """Массив: вычисляет каждый элемент."""
        return [self._eval(item) for item in node.items]

    def _eval_dictionary(self, node: Dictionary) -> Dict[str, Any]:
        """Словарь: вычисляет значения, запрещает повтор ключей."""
        result: Dict[str, Any] = {}
        for pair in node.pairs:
            if pair.key in result:
                message = f"повторяющийся ключ '{pair.key}'"
                raise ConfigEvalError(message, pair.line, pair.column)
            result[pair.key] = self._eval(pair.value)
        return result

    def _eval_reference(self, node: Reference) -> Any:
        """Подставляет значение константы (копию)."""
        if node.name not in self._constants:
            message = f"неизвестная константа '{node.name}'"
            raise ConfigEvalError(message, node.line, node.column)
        return copy.deepcopy(self._constants[node.name])

    def _eval_number_operand(self, node: Node) -> int:
        """Вычисляет операнд и требует, чтобы он был числом."""
        value = self._eval(node)
        if not isinstance(value, int):
            kind = type_name(value)
            message = f"операнд должен быть числом, получен {kind}"
            raise ConfigEvalError(message, node.line, node.column)
        return value

    def _eval_binary(self, node: BinaryOp) -> int:
        """Бинарная операция над целыми числами."""
        left = self._eval_number_operand(node.left)
        right = self._eval_number_operand(node.right)
        if node.operator in DIVISION_OPERATORS and not right:
            message = f"деление на ноль в операции '{node.operator}'"
            raise ConfigEvalError(message, node.line, node.column)
        return OPERATIONS[node.operator](left, right)
