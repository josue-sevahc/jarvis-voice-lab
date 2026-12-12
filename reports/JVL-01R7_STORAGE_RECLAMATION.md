# JVL-01R7 — Storage reclamation & archival

Date: 2026-12-11 (America/Bahia)  
State: `ARCHIVED_LOCAL`  
Verdict: `PARTIAL`

## Summary

- Workspace: `\$PROJECT_ROOT`; branch `main`.
- HEAD before/after: `1c16f4f` (no functional code changes).
- Filesystem `/dev/sda6`: about 1.1 GiB free before, 7.5 GiB after; about 6.4 GiB released.
- Workspace: about 7.9 GiB before and 1.4 GiB after (about 82% reduction; `du` rounded).
- Commit created: pending until final validation (`chore: archive voice lab and reclaim local storage`). No push, deploy, PR or GitHub Action.
- Publication remains `PUBLICATION_BLOCKED`: historical tracked reports contain personal absolute paths; no history rewrite was attempted.

## Removed

| Category | Item | Approx. released | Reason / recovery |
|---|---|---:|---|
| `REINSTALLABLE` | `.venv` | 2.5 GiB | Exclusive environment; manifests and setup scripts remain. Recreate with `./scripts/setup.sh`; not tested in R7. |
| `REDOWNLOADABLE` | `models/xtts-v2` | 1.8 GiB | Original XTTS weights, no local fine-tuning; origin recorded in `reports/artifact-inventory.json`. |
| `REDOWNLOADABLE` | `models/chatterbox-onnx-q4` | 1.5 GiB | Official ONNX snapshot, no local modification identified. |
| `REDOWNLOADABLE` | remaining local model snapshots | ~0.7 GiB | OpenVoice, Whisper, Kokoro, Piper, Fish and empty Qwen candidates; origins/versions are recorded. |
| `SAFE_DELETE` | `.cache`, `.pytest_cache`, R2–R6 pytest temp dirs, `__pycache__`, `.pyc` | <1 MiB | Regenerable/intermediate data; no active process held them. |

No output WAV, reference, evaluation, database, private backup or custom training checkpoint was removed.

## Preserved

- 30 reference files; mandatory reference hash: `c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9`.
- 60 current assessments, including the 53 historical assessments; preservation audit: PASS, values unchanged and 4,150 historical audio hashes preserved.
- `outputs/` (~1.2 GiB), including unique recordings and metadata; the 6,322-output manifest is not treated as an audio backup.
- `outputs/piper-training/` (~483 MiB), custom training/checkpoint artifacts.
- `.private/jvl01r6-20261211T234153-0300` (~11 MiB), R6 export; it covers metadata/references/checksums but not all WAVs/models and is on the same physical disk.
- Git history and tracked reports. `git fsck --full` found no corrupt objects; three dangling trees remain and were not pruned.

## Inventory classification

`KEEP_CRITICAL`: references, evaluations, databases/metadata, unique outputs, custom training artifacts, recovery scripts, lockfiles, Git history.  
`SAFE_DELETE`: caches, bytecode and completed pytest temp directories.  
`REINSTALLABLE`: `.venv`.  
`REDOWNLOADABLE`: removed official model snapshots.  
`SHARED_RESOURCE`: global user caches (Hugging Face and other caches) were inspected but not removed.  
`UNIQUE_UNBACKED`: generated recordings and custom training artifacts retained.  
`DUPLICATE`: no destructive output deduplication performed; exact-hash preservation is safer while no independent audio backup exists.  
`UNKNOWN`: Docker/Conda resources were not removed because ownership could not be proven.

## Validation and limitations

- R6 evidence reused: 32/32 technical criteria, 64 automated tests, isolated restore coverage, and prior preservation checks.
- R7 executed: reference SHA-256, `preservation_audit.py`, `r2_finalize.py`, `git fsck --full`, storage measurements, process check, and final manifest/path checks.
- The R6 `SHA256SUMS` file is not portable as invoked from the backup directory (its paths are relative to the workspace parent); tracked/reference entries validated, but the backup export is not assigned a full PASS from that command alone.
- Model availability at recorded upstream sources is documented; reinstallability was not tested in R7. No PASS is assigned to a future model download.
- No independent physical backup exists. Full recovery remains unproven while unique WAVs are only on this disk.

## Recovery procedure

```bash
git clone https://github.com/josue-sevahc/jarvis-voice-lab.git
cd jarvis-voice-lab
python scripts/restore.py /absolute/path/to/.private/jvl01r6-20261211T234153-0300 /absolute/new-restore
./scripts/setup.sh
./scripts/doctor.sh
# provision recorded model snapshots into models/ (download procedure in reports/artifact-inventory.json)
./scripts/start.sh
```

The clone/restore/model-download steps are documented, not tested in R7. The next resumption activity is to provision external storage for `outputs/` and custom training artifacts, then restore dependencies/models and run the existing low-cost doctor checks; do not regenerate audio before that review.
