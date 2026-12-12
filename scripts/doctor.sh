#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo "workspace=$PWD"
echo "python=$(.venv/bin/python --version 2>&1 || true)"
echo "git=$(git rev-parse --short HEAD) branch=$(git branch --show-current)"
echo "disk=$(df -h . | tail -1)"
test -x .venv/bin/python || { echo 'ERROR: .venv/bin/python missing; run scripts/setup.sh' >&2; exit 1; }
rtk proxy .venv/bin/python -m compileall -q src scripts
rtk proxy .venv/bin/python -c 'import fastapi,psutil,soundfile; print("python dependencies: PASS")'
rtk proxy .venv/bin/python scripts/studio.py status
test -f references/31f531adb220454a95825ebd78f0e2bc.wav
echo 'XTTS reference: PRESENT (hash checked by backup.py)'
