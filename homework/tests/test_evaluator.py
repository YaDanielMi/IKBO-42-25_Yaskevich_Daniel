"""Тесты вычисления и трансляции в Python/JSON."""

import json
import unittest

from confgen import ConfigEvalError, to_json, to_python


class ValueTests(unittest.TestCase):
    """Значения без выражений."""

    def test_number(self):
        """Число."""
        self.assertEqual(to_python("17"), 17)

    def test_array(self):
        """Массив."""
        self.assertEqual(to_python("[1 2 3]"), [1, 2, 3])

    def test_dict(self):
        """Словарь."""
        self.assertEqual(to_python("{ a => 1, b_2 => 2, }"),
                         {"a": 1, "b_2": 2})

    def test_deep_nesting(self):
        """Глубокая вложенность массивов и словарей."""
        text = "{ a => [ 1 { b => [ [ 2 ] ] } ] }"
        self.assertEqual(to_python(text), {"a": [1, {"b": [[2]]}]})

    def test_comments_everywhere(self):
        """Комментарии допустимы в любом месте между токенами."""
        text = "-- начало\n{ -- внутри\n a => 1, -- пара\n}\n-- конец"
        self.assertEqual(to_python(text), {"a": 1})


class ConstantTests(unittest.TestCase):
    """define и подстановка констант."""

    def test_define_number(self):
        """Константа-число."""
        self.assertEqual(to_python("(define x 5); !(x)"), 5)

    def test_define_array_and_dict(self):
        """Константы-массивы и константы-словари."""
        text = "(define a [1 2]); (define d { k => 3 }); [ !(a) !(d) ]"
        self.assertEqual(to_python(text), [[1, 2], {"k": 3}])

    def test_define_uses_earlier_constant(self):
        """Константа может использовать ранее объявленную."""
        text = "(define a 2); (define b !(a * 5)); !(b)"
        self.assertEqual(to_python(text), 10)

    def test_define_inside_nested_value(self):
        """Константа внутри define-значения с вложенностью."""
        text = "(define c { x => [ 1 2 ] }); { y => !(c) }"
        self.assertEqual(to_python(text), {"y": {"x": [1, 2]}})

    def test_constant_copies_are_independent(self):
        """Подстановки одной константы не разделяют объект."""
        result = to_python("(define a [1]); [ !(a) !(a) ]")
        result[0].append(2)
        self.assertEqual(result[1], [1])

    def test_define_after_value_not_visible_before(self):
        """Константа видна только после объявления."""
        with self.assertRaises(ConfigEvalError):
            to_python("[ !(late) ] (define late 1);")


class ExpressionTests(unittest.TestCase):
    """Вычисление константных выражений."""

    def test_addition(self):
        """Сложение."""
        self.assertEqual(to_python("!(2 + 3)"), 5)

    def test_subtraction(self):
        """Вычитание, в том числе с отрицательным результатом."""
        self.assertEqual(to_python("!(2 - 5)"), -3)

    def test_multiplication(self):
        """Умножение."""
        self.assertEqual(to_python("!(4 * 6)"), 24)

    def test_division_is_integer(self):
        """Деление целочисленное."""
        self.assertEqual(to_python("!(7 / 2)"), 3)

    def test_mod(self):
        """Функция mod."""
        self.assertEqual(to_python("!(mod(7, 3))"), 1)

    def test_precedence_and_parentheses(self):
        """Приоритет операций и скобки."""
        self.assertEqual(to_python("!(1 + 2 * 3)"), 7)
        self.assertEqual(to_python("!((1 + 2) * 3)"), 9)

    def test_nested_expression_with_mod(self):
        """Вложенные выражения с mod."""
        self.assertEqual(to_python("!(mod(10 + 5, 4) * (8 / 2 - 1))"), 9)

    def test_expression_with_constants(self):
        """Константы в выражениях."""
        text = "(define n 6); (define m 4); !(n * m - mod(n, m))"
        self.assertEqual(to_python(text), 22)

    def test_expression_inside_containers(self):
        """Выражения как элементы массива и значения словаря."""
        text = "(define n 3); { a => [ !(n + 1) !(n * n) ], b => !(n) }"
        self.assertEqual(to_python(text), {"a": [4, 9], "b": 3})


class EvaluationErrorTests(unittest.TestCase):
    """Ошибки времени трансляции."""

    def assert_eval_error(self, text):
        """Проверяет, что текст вызывает ConfigEvalError."""
        with self.assertRaises(ConfigEvalError):
            to_python(text)

    def test_unknown_constant(self):
        """Неизвестная константа."""
        self.assert_eval_error("!(nothing + 1)")

    def test_mod_name_without_call(self):
        """Имя mod без вызова — неизвестная константа."""
        self.assert_eval_error("!(mod)")

    def test_redefinition(self):
        """Повторное объявление константы."""
        self.assert_eval_error("(define x 1); (define x 2); !(x)")

    def test_division_by_zero(self):
        """Деление на ноль."""
        self.assert_eval_error("(define z !(1 - 1)); !(5 / z)")

    def test_mod_by_zero(self):
        """mod по нулю."""
        self.assert_eval_error("(define z !(2 - 2)); !(mod(5, z))")

    def test_array_in_arithmetic(self):
        """Массив нельзя использовать в арифметике."""
        self.assert_eval_error("(define a [1]); !(a + 1)")

    def test_dict_in_arithmetic(self):
        """Словарь нельзя использовать в арифметике."""
        self.assert_eval_error("(define d { k => 1 }); !(d * 2)")

    def test_duplicate_key(self):
        """Повторяющийся ключ словаря."""
        self.assert_eval_error("{ a => 1, a => 2 }")

    def test_two_top_level_values(self):
        """Значение верхнего уровня должно быть одно."""
        self.assert_eval_error("1 2")

    def test_no_top_level_value(self):
        """Программа без значения."""
        self.assert_eval_error("(define x 1);")

    def test_error_position(self):
        """Ошибка вычисления содержит позицию."""
        with self.assertRaises(ConfigEvalError) as context:
            to_python("[\n !(oops) ]")
        self.assertEqual(context.exception.line, 2)


class JsonTests(unittest.TestCase):
    """Формат JSON."""

    def test_json_roundtrip(self):
        """Результат to_json разбирается обратно в то же значение."""
        text = "(define x 2); { a => [ 1 !(x * 3) ], b => { c => 4 } }"
        self.assertEqual(json.loads(to_json(text)), to_python(text))

    def test_json_number(self):
        """Число верхнего уровня."""
        self.assertEqual(to_json("5"), "5")


if __name__ == "__main__":
    unittest.main()
