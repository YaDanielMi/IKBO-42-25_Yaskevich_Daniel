"""Тесты синтаксического анализатора."""

import unittest

from confgen.ast_nodes import Array, BinaryOp, Define, Dictionary, Number
from confgen.errors import ConfigSyntaxError
from confgen.lexer import tokenize
from confgen.parser import Parser


def parse(text):
    """Разбирает текст в список операторов."""
    return Parser(tokenize(text)).parse_program()


class ValueParsingTests(unittest.TestCase):
    """Разбор чисел, массивов и словарей."""

    def test_number(self):
        """Число разбирается в узел Number."""
        node = parse("42")[0]
        self.assertIsInstance(node, Number)
        self.assertEqual(node.value, 42)

    def test_array(self):
        """Элементы массива разделены пробелами."""
        node = parse("[1 2 3]")[0]
        self.assertIsInstance(node, Array)
        self.assertEqual(len(node.items), 3)

    def test_empty_array_and_dict(self):
        """Пустые массив и словарь допустимы."""
        self.assertEqual(len(parse("[]")[0].items), 0)
        self.assertEqual(len(parse("{}")[0].pairs), 0)

    def test_nested_array(self):
        """Массивы могут быть вложены."""
        node = parse("[[1] [2 [3]]]")[0]
        self.assertIsInstance(node.items[1].items[1], Array)

    def test_dict_with_trailing_comma(self):
        """После последней пары допустима запятая."""
        node = parse("{ a => 1, b => 2, }")[0]
        self.assertIsInstance(node, Dictionary)
        self.assertEqual([pair.key for pair in node.pairs], ["a", "b"])

    def test_dict_without_trailing_comma(self):
        """Запятая после последней пары необязательна."""
        self.assertEqual(len(parse("{ a => 1, b => 2 }")[0].pairs), 2)

    def test_nested_dict(self):
        """Словари могут быть вложены в словари и массивы."""
        node = parse("{ a => { b => [ { c => 1 } ] } }")[0]
        self.assertIsInstance(node.pairs[0].value, Dictionary)


class DefineAndExpressionTests(unittest.TestCase):
    """Разбор define и константных выражений."""

    def test_define(self):
        """Объявление константы."""
        node = parse("(define x 5);")[0]
        self.assertIsInstance(node, Define)
        self.assertEqual(node.name, "x")

    def test_precedence(self):
        """Умножение приоритетнее сложения."""
        node = parse("!(1 + 2 * 3)")[0]
        self.assertEqual(node.operator, "+")
        self.assertIsInstance(node.right, BinaryOp)
        self.assertEqual(node.right.operator, "*")

    def test_left_associativity(self):
        """Вычитание левоассоциативно."""
        node = parse("!(10 - 3 - 2)")[0]
        self.assertEqual(node.operator, "-")
        self.assertIsInstance(node.left, BinaryOp)

    def test_parentheses(self):
        """Скобки меняют порядок разбора."""
        node = parse("!((1 + 2) * 3)")[0]
        self.assertEqual(node.operator, "*")

    def test_mod_call(self):
        """Функция mod разбирается как бинарная операция."""
        node = parse("!(mod(7, 3))")[0]
        self.assertEqual(node.operator, "mod")

    def test_nested_mod(self):
        """mod допускает вложенные выражения в аргументах."""
        node = parse("!(mod(mod(10, 4) + 1, 2 * 2))")[0]
        self.assertEqual(node.operator, "mod")
        self.assertEqual(node.left.operator, "+")


class SyntaxErrorTests(unittest.TestCase):
    """Сообщения о синтаксических ошибках."""

    def assert_syntax_error(self, text):
        """Проверяет, что текст вызывает ConfigSyntaxError."""
        with self.assertRaises(ConfigSyntaxError):
            parse(text)

    def test_missing_semicolon(self):
        """После define нужна точка с запятой."""
        self.assert_syntax_error("(define x 1) 2")

    def test_missing_closing_paren(self):
        """В define должна быть закрывающая скобка."""
        self.assert_syntax_error("(define x 1;")

    def test_wrong_keyword(self):
        """Вместо define стоит другое слово."""
        self.assert_syntax_error("(let x 1);")

    def test_reserved_name(self):
        """Нельзя объявить константу mod или define."""
        self.assert_syntax_error("(define mod 1);")

    def test_dict_without_arrow(self):
        """В паре словаря обязателен '=>'."""
        self.assert_syntax_error("{ a 1 }")

    def test_dict_missing_comma(self):
        """Пары словаря разделяются запятой."""
        self.assert_syntax_error("{ a => 1 b => 2 }")

    def test_unclosed_array(self):
        """Массив без закрывающей скобки."""
        self.assert_syntax_error("[1 2")

    def test_unclosed_dict(self):
        """Словарь без закрывающей скобки."""
        self.assert_syntax_error("{ a => 1,")

    def test_bad_operand(self):
        """Выражение без операнда."""
        self.assert_syntax_error("!(+ 1)")

    def test_bang_without_parens(self):
        """После '!' обязательна скобка."""
        self.assert_syntax_error("!5")

    def test_mod_without_comma(self):
        """mod требует два аргумента."""
        self.assert_syntax_error("!(mod(1))")

    def test_error_has_position(self):
        """Ошибка содержит строку и столбец."""
        with self.assertRaises(ConfigSyntaxError) as context:
            parse("[1\n  )")
        self.assertEqual(context.exception.line, 2)
        self.assertIn("строка 2", str(context.exception))


if __name__ == "__main__":
    unittest.main()
