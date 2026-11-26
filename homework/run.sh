#!/usr/bin/env bash
# Запуск: ./run.sh -o out.json < input.conf
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHONPATH="$ROOT/src" exec python3 -m confgen "$@"
