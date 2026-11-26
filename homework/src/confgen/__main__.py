"""Запуск пакета: python -m confgen -o out.json < input.conf."""

import sys

from confgen.cli import main

if __name__ == "__main__":
    sys.exit(main())
