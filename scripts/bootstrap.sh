#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export UV_CACHE_DIR="$PWD/.cache/uv"
rtk proxy uv venv .venv --python 3.12
rtk proxy uv pip install --python .venv/bin/python --no-cache -r requirements.lock --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
rtk proxy uv pip install --python .venv/bin/python --no-deps -e .
rtk proxy .venv/bin/voice-lab preflight
