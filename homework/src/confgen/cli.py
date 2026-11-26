"""Интерфейс командной строки."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from confgen.errors import ConfigError
from confgen.translator import to_json

EXIT_OK = 0
EXIT_ERROR = 1


def build_arg_parser() -> argparse.ArgumentParser:
    """Создаёт разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="confgen",
        description="Преобразует учебный конфигурационный язык в JSON.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="путь к выходному JSON-файлу",
    )
    return parser


def write_output(path: str, text: str) -> int:
    """Записывает результат в файл; возвращает код завершения."""
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except OSError as error:
        print(f"Ошибка записи файла: {error}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    """Точка входа: читает stdin, пишет JSON в файл из ключа -o."""
    args = build_arg_parser().parse_args(argv)
    source = sys.stdin.read()
    try:
        result = to_json(source)
    except ConfigError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    except RecursionError:
        print("Ошибка: слишком глубокая вложенность", file=sys.stderr)
        return EXIT_ERROR
    return write_output(args.output, result)
