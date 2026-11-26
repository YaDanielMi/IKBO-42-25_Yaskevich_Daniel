"""Исключения транслятора учебного конфигурационного языка."""

from __future__ import annotations

from typing import Optional


class ConfigError(Exception):
    """Базовая ошибка: сообщение и необязательная позиция в тексте."""

    def __init__(
        self,
        message: str,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> None:
        """Сохраняет сообщение и позицию (строка и столбец с единицы)."""
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        """Возвращает сообщение вместе с позицией, если она известна."""
        if self.line is None:
            return self.message
        return f"строка {self.line}, столбец {self.column}: {self.message}"


class ConfigSyntaxError(ConfigError):
    """Синтаксическая ошибка (лексер или парсер)."""


class ConfigEvalError(ConfigError):
    """Ошибка вычисления: неизвестная константа, деление на ноль и т. д."""
