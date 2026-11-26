"""Тесты лексического анализатора."""

import unittest

from confgen.errors import ConfigSyntaxError
from confgen.lexer import tokenize


def kinds(text):
    """Типы токенов без завершающего EOF."""
    return [token.kind for token in tokenize(text)][:-1]


class TokenizeTests(unittest.TestCase):
    """Проверки tokenize."""

    def test_basic_tokens(self):
        """Распознаются числа, имена и знаки."""
        self.assertEqual(
            kinds("a_1 12 => , ; !"),
            ["NAME", "NUMBER", "ARROW", "COMMA", "SEMI", "BANG"],
        )

    def test_brackets_and_operators(self):
        """Распознаются скобки и арифметические знаки."""
        self.assertEqual(
            kinds("()[]{}+-*/"),
            ["LPAREN", "RPAREN", "LBRACKET", "RBRACKET", "LBRACE",
             "RBRACE", "PLUS", "MINUS", "STAR", "SLASH"],
        )

    def test_comment_is_ignored(self):
        """Однострочный комментарий пропускается до конца строки."""
        self.assertEqual(kinds("-- комментарий\n7"), ["NUMBER"])

    def test_comment_at_end_without_newline(self):
        """Комментарий в последней строке без перевода строки."""
        self.assertEqual(kinds("7 -- конец"), ["NUMBER"])

    def test_single_minus_is_operator(self):
        """Одиночный минус — это операция, а не комментарий."""
        self.assertEqual(kinds("1 - 2"), ["NUMBER", "MINUS", "NUMBER"])

    def test_eof_token_added(self):
        """Последний токен — EOF."""
        self.assertEqual(tokenize("")[-1].kind, "EOF")

    def test_positions(self):
        """Позиции токенов: строка и столбец с единицы."""
        tokens = tokenize("a\n  bb")
        self.assertEqual((tokens[1].line, tokens[1].column), (2, 3))

    def test_zero_is_rejected(self):
        """Ноль не соответствует [1-9][0-9]*."""
        with self.assertRaises(ConfigSyntaxError):
            tokenize("0")

    def test_leading_zero_is_rejected(self):
        """Число с ведущим нулём недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            tokenize("007")

    def test_uppercase_name_is_rejected(self):
        """Имена содержат только строчные латинские буквы."""
        with self.assertRaises(ConfigSyntaxError):
            tokenize("Abc")

    def test_unknown_symbol(self):
        """Неизвестный символ приводит к ошибке с позицией."""
        with self.assertRaises(ConfigSyntaxError) as context:
            tokenize("1 @")
        self.assertEqual(context.exception.column, 3)


if __name__ == "__main__":
    unittest.main()
