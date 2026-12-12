#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec rtk proxy .venv/bin/python scripts/studio.py start
