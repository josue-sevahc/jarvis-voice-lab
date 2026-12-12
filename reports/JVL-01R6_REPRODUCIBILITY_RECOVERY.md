# JVL-01R6 — Reproducibility & recovery

Date: 2026-12-11. Scope: preservation, public-repository preparation and recovery checks. No new audio generation, training, model installation, push or remote mutation was performed.

## Status

`RECOVERY_PARTIAL`, `PUBLICATION_BLOCKED`, `REMOTE_CLONE_PENDING`. Full recovery is partial because only ~1.1 GiB was free while `outputs/` is ~1.2 GiB and `models/` ~4.0 GiB. The private export contains critical metadata/references and output checksums, not a duplicate of every WAV or model.

## Reconciled state

- Branch `main`, HEAD `45bd902`; R4 `0de0832`; R5B `45bd902`.
- No remote was configured at audit time; no remote was changed.
- One pre-existing untracked report was found: `reports/WORKFLOW_DISCOVERY.md`.
- XTTS reference exists at `references/31f531adb220454a95825ebd78f0e2bc.wav`, 2,721,068 bytes, SHA-256 `c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9`. Classified `HUMAN_PREFERRED_REFERENCE`, not homologated.
- Historical evidence identifies execution `340b2416955d45c99f6811c5f7c81aa0`, XTTS CPU greedy, seed 42, reference-conditioned. Exact UI correspondence is incomplete; see R4/R5B reports and job JSON.
- Historical preservation evidence: 53 evaluations and 4150 WAVs; current private directories remain ignored and were not deleted.

## Backup

Run `python scripts/backup.py` to create a timestamped private export under `.private/`. It records commit, coverage, exclusions, reference hash, copied-file checksums and a manifest of every output file. `python scripts/restore.py BACKUP EMPTY_DESTINATION` verifies checksums and restores only into an absent destination. Models and generated audio require a separately provisioned storage target.

## Publication audit

The ignore rules exclude `.venv`, models, references, datasets, outputs, private reports, jobs, logs and caches. Historical commits were inspected at R4/R5B and contain code/reports only according to the current tracked tree; private material remains outside refs. License attribution remains a human decision; no project license was added. The audit found pre-existing absolute personal paths in tracked historical catalogs/reports; publication is blocked until those paths are sanitized in a separately reviewed commit.

## Verification record

The low-cost checks are `git diff --check`, `git fsck --full`, compileall, dependency import, targeted pytest and isolated backup restore. A no-local clone and isolated service health check are deferred/limited by available disk. No PASS is assigned to unexecuted checks. Do not create the checkpoint tag until the operator reviews this limitation and the staged public content.

## Resume commands

```bash
./scripts/setup.sh
./scripts/doctor.sh
./scripts/start.sh
# future private recovery, into a new directory only:
python scripts/restore.py /absolute/private-export /absolute/new-restore
```
