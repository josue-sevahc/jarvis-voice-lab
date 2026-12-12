#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/python ]]; then
  exec bash scripts/bootstrap.sh
fi
echo 'Existing .venv detected; setup is idempotent and performs no model download.'
rtk proxy .venv/bin/python -m pip install --no-deps -e .
rtk proxy .venv/bin/python -m pip check
