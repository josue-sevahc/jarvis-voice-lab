# Recovery

This lab is CPU-first and local-only. A public clone contains code, reports, manifests and tests, but not private references, generated audio, models or `.venv`.

```bash
git clone --no-local /path/to/jarvis-voice-lab clone
cd clone
./scripts/setup.sh                 # reuses an existing environment; no model download
./scripts/doctor.sh
python scripts/restore.py /path/to/private-export /tmp/jvl01r6-restore
./scripts/start.sh                 # http://127.0.0.1:8765
```

Restore never overwrites an existing directory. `scripts/backup.py` copies critical private metadata and references and records checksums for all generated outputs; heavy models and WAV snapshots are intentionally separate because of disk capacity and redistribution restrictions. Use `--include-audio` only after implementing an external destination with sufficient space; the current exporter does not copy generated WAVs.

Without private data, the application can start in a clean state after setup. Models are prepared separately from the recorded upstream revisions in `reports/downloads.json` and `reports/artifact-inventory.json`.
