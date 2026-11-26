"""Тесты интерфейса командной строки."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from confgen.cli import EXIT_ERROR, EXIT_OK, main


def run_cli(source, output_path):
    """Запускает main с подменой stdin; возвращает (код, stderr)."""
    stderr = io.StringIO()
    with mock.patch("sys.stdin", io.StringIO(source)):
        with contextlib.redirect_stderr(stderr):
            code = main(["-o", output_path])
    return code, stderr.getvalue()


class CliTests(unittest.TestCase):
    """Проверки main."""

    def setUp(self):
        """Создаёт временный каталог для выходных файлов."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "out.json")

    def test_success_writes_json(self):
        """Успешная трансляция пишет JSON в файл."""
        code, _ = run_cli("(define x 2); { a => !(x + 1) }", self.path)
        self.assertEqual(code, EXIT_OK)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle), {"a": 3})

    def test_syntax_error(self):
        """Синтаксическая ошибка: код 1, сообщение в stderr, файла нет."""
        code, stderr = run_cli("{ a 1 }", self.path)
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("Ошибка", stderr)
        self.assertFalse(os.path.exists(self.path))

    def test_eval_error(self):
        """Ошибка вычисления сообщается так же."""
        code, stderr = run_cli("!(unknown)", self.path)
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("unknown", stderr)

    def test_unwritable_path(self):
        """Недоступный путь вывода даёт код ошибки."""
        bad_path = os.path.join(self.tmp.name, "no_dir", "out.json")
        code, stderr = run_cli("1", bad_path)
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("записи", stderr)

    def test_output_option_required(self):
        """Без ключа -o программа завершается с ошибкой аргументов."""
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main([])


if __name__ == "__main__":
    unittest.main()
