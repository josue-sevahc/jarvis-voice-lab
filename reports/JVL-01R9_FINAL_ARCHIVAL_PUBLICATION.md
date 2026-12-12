# JVL-01R9 — Final archival and publication report

Date: 2026-12-12

## Status

- ARCHIVAL_VERIFIED: PASS (reused R8 evidence; original HEAD `4be6868b2a50a0775581f584cc0bdfb19c055f7a` and tag `jvl-archived-r8` preserved in the Backup copy).
- EXTERNAL_BACKUP_PENDING: the mounted `Backup` volume is `/dev/sda5`, on the same physical disk as the workspace (`/dev/sda6`). Copy and direct validation completed, but it is not independent media.
- PUBLICATION_READY: PASS after history sanitization and static audit.
- REMOTE_PUBLICATION_PENDING: awaiting final authorized push gate.
- FULL_RECOVERY_UNVERIFIED: models and removed environments were not reinstalled or functionally tested.

## Backup

The original workspace was copied to the required `Backup/Projetos/jarvis-voice-lab/repository/` tree, with private/recovery/manifests areas beside it. The copy retains Git history, refs, tag `jvl-archived-r8`, reports, datasets, outputs, references, private evidence and experimental files. The copy occupies approximately 1.5 GiB. Three volatile temporary output files were not capturable because they disappeared during copying; this is recorded and the source was not modified.

## Public history

The public repository is a separate history-rewritten copy. Absolute local paths were replaced with `$PROJECT_ROOT`, `$JARVIS_MODEL_ROOT`, `$AUTHORIZED_REFERENCE_DIR`, `$JARVIS_ROOT`, and `$BACKUP_ROOT`. The original repository was not rewritten. No original refs, reflogs, private backup refs, or private evidence refs are included in the public copy. No project license was added.

## Actions and recovery

No GitHub Action was executed. Public workflows, if any, must remain manual-only before publication. Full recovery requires restoring the original copy from the Backup volume, reinstalling dependencies and previously removed models, then running integrity and functional checks. Public installation requires cloning GitHub, running documented setup, provisioning authorized models, and using authorized references; it does not contain the private experiments.
