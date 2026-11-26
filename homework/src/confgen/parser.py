"""Синтаксический анализатор: токены -> список операторов (AST)."""

from __future__ import annotations

from typing import Callable, Dict, FrozenSet, List

from confgen.ast_nodes import (
    Array,
    BinaryOp,
    Define,
    Dictionary,
    Node,
    Number,
    Pair,
    Reference,
    Statement,
)
from confgen.errors import ConfigSyntaxError
from confgen.keywords import DEFINE_KEYWORD, MOD_FUNCTION, RESERVED_NAMES
from confgen.lexer import EOF_KIND, Token

ADDITIVE_KINDS = frozenset({"PLUS", "MINUS"})
MULTIPLICATIVE_KINDS = frozenset({"STAR", "SLASH"})


def describe(token: Token) -> str:
    """Возвращает человекочитаемое описание токена для сообщений."""
    if token.kind == EOF_KIND:
        return "конец ввода"
    return f"'{token.value}'"


class Parser:
    """Рекурсивный спуск по грамматике учебного языка."""

    def __init__(self, tokens: List[Token]) -> None:
        """Принимает список токенов, оканчивающийся токеном EOF."""
        self._tokens = tokens
        self._pos = 0

    def parse_program(self) -> List[Statement]:
        """Программа: последовательность define и значений."""
        statements: List[Statement] = []
        while self._peek().kind != EOF_KIND:
            if self._peek().kind == "LPAREN":
                statements.append(self._parse_define())
            else:
                statements.append(self._parse_value())
        return statements

    def _peek(self) -> Token:
        """Текущий токен без продвижения."""
        return self._tokens[self._pos]

    def _advance(self) -> Token:
        """Возвращает текущий токен и сдвигается (EOF не покидает)."""
        token = self._tokens[self._pos]
        if token.kind != EOF_KIND:
            self._pos += 1
        return token

    def _unexpected(self, expected: str, token: Token) -> ConfigSyntaxError:
        """Создаёт ошибку «ожидалось X, найдено Y»."""
        message = f"ожидалось {expected}, найдено {describe(token)}"
        return ConfigSyntaxError(message, token.line, token.column)

    def _expect(self, kind: str, expected: str) -> Token:
        """Проверяет тип текущего токена и потребляет его."""
        token = self._peek()
        if token.kind != kind:
            raise self._unexpected(expected, token)
        return self._advance()

    def _parse_define(self) -> Define:
        """Объявление: (define имя значение);"""
        open_token = self._expect("LPAREN", "'('")
        keyword = self._expect("NAME", f"'{DEFINE_KEYWORD}'")
        if keyword.value != DEFINE_KEYWORD:
            raise self._unexpected(f"'{DEFINE_KEYWORD}'", keyword)
        name = self._expect("NAME", "имя константы")
        if name.value in RESERVED_NAMES:
            message = f"имя '{name.value}' зарезервировано"
            raise ConfigSyntaxError(message, name.line, name.column)
        value = self._parse_value()
        self._expect("RPAREN", "')'")
        self._expect("SEMI", "';'")
        return Define(name.value, value, open_token.line, open_token.column)

    def _parse_value(self) -> Node:
        """Значение: число, массив, словарь или !(выражение)."""
        token = self._peek()
        handlers: Dict[str, Callable[[], Node]] = {
            "NUMBER": self._parse_number,
            "LBRACKET": self._parse_array,
            "LBRACE": self._parse_dict,
            "BANG": self._parse_constant_expression,
        }
        handler = handlers.get(token.kind)
        if handler is None:
            raise self._unexpected("значение", token)
        return handler()

    def _parse_number(self) -> Number:
        """Число [1-9][0-9]*."""
        token = self._advance()
        return Number(int(token.value), token.line, token.column)

    def _parse_array(self) -> Array:
        """Массив: [ значение значение ... ]."""
        open_token = self._advance()
        items: List[Node] = []
        while self._peek().kind != "RBRACKET":
            items.append(self._parse_value())
        self._advance()
        return Array(tuple(items), open_token.line, open_token.column)

    def _parse_dict(self) -> Dictionary:
        """Словарь: { имя => значение, имя => значение, ... }."""
        open_token = self._advance()
        pairs: List[Pair] = []
        while self._peek().kind != "RBRACE":
            pairs.append(self._parse_pair())
            if self._peek().kind != "COMMA":
                break
            self._advance()
        self._expect("RBRACE", "',' или '}'")
        return Dictionary(tuple(pairs), open_token.line, open_token.column)

    def _parse_pair(self) -> Pair:
        """Пара словаря: имя => значение."""
        key = self._expect("NAME", "имя ключа")
        self._expect("ARROW", "'=>'")
        value = self._parse_value()
        return Pair(key.value, value, key.line, key.column)

    def _parse_constant_expression(self) -> Node:
        """Константное выражение: !( выражение )."""
        self._advance()
        self._expect("LPAREN", "'('")
        expression = self._parse_expression()
        self._expect("RPAREN", "')'")
        return expression

    def _parse_left_assoc(
        self,
        kinds: FrozenSet[str],
        parse_operand: Callable[[], Node],
    ) -> Node:
        """Левоассоциативная цепочка операций заданных типов."""
        left = parse_operand()
        while self._peek().kind in kinds:
            op_token = self._advance()
            right = parse_operand()
            left = BinaryOp(
                op_token.value, left, right, op_token.line, op_token.column
            )
        return left

    def _parse_expression(self) -> Node:
        """Выражение: слагаемые, разделённые + и -."""
        return self._parse_left_assoc(ADDITIVE_KINDS, self._parse_term)

    def _parse_term(self) -> Node:
        """Слагаемое: множители, разделённые * и /."""
        return self._parse_left_assoc(MULTIPLICATIVE_KINDS, self._parse_factor)

    def _parse_factor(self) -> Node:
        """Множитель: число, имя, mod(a, b) или (выражение)."""
        token = self._peek()
        if token.kind == "NUMBER":
            return self._parse_number()
        if token.kind == "NAME":
            return self._parse_name_or_mod()
        if token.kind == "LPAREN":
            self._advance()
            inner = self._parse_expression()
            self._expect("RPAREN", "')'")
            return inner
        raise self._unexpected("операнд выражения", token)

    def _parse_name_or_mod(self) -> Node:
        """Ссылка на константу либо вызов функции mod(a, b)."""
        token = self._advance()
        is_call = (
            token.value == MOD_FUNCTION and self._peek().kind == "LPAREN"
        )
        if not is_call:
            return Reference(token.value, token.line, token.column)
        self._advance()
        left = self._parse_expression()
        self._expect("COMMA", "','")
        right = self._parse_expression()
        self._expect("RPAREN", "')'")
        return BinaryOp(MOD_FUNCTION, left, right, token.line, token.column)
