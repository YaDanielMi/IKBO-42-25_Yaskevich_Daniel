"""Тесты трёх примеров конфигураций из разных предметных областей."""

import unittest
from pathlib import Path

from confgen import to_python

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def load(name):
    """Читает пример из каталога examples."""
    return (EXAMPLES / name).read_text(encoding="utf-8")


class ExampleTests(unittest.TestCase):
    """Результаты трансляции примеров."""

    def test_server(self):
        """Веб-сервис."""
        self.assertEqual(
            to_python(load("server.conf")),
            {
                "http_port": 8080,
                "https_port": 8443,
                "workers": 4,
                "worker_ports": [8001, 8002, 8003],
                "limits": {
                    "timeout_sec": 60,
                    "max_connections": 1024,
                    "per_worker": 250,
                },
            },
        )

    def test_university(self):
        """Учебный план."""
        self.assertEqual(
            to_python(load("university.conf")),
            {
                "group": 4225,
                "semester": 3,
                "subjects": {
                    "math": {"credits": 5, "total_hours": 180, "weekly": 4},
                    "programming": {
                        "credits": 4,
                        "total_hours": 144,
                        "weekly": 6,
                    },
                },
                "exam_days": [5, 12, 19],
                "lecture_total": 32,
                "rest_hours": 4,
            },
        )

    def test_game(self):
        """Параметры игрового персонажа."""
        self.assertEqual(
            to_python(load("game.conf")),
            {
                "hero": {
                    "level": 7,
                    "hp": 205,
                    "mana": 28,
                    "inventory": [3, [1, 2], {"slots": 2}],
                    "stats": {"strength": 3, "agility": 2},
                    "damage": 25,
                },
                "difficulty_multiplier": 2,
                "respawn_seconds": 15,
            },
        )


if __name__ == "__main__":
    unittest.main()
