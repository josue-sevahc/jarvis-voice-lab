# JVL-01R7 checkpoint

## Estado atual

- Estado de arquivamento: `ARCHIVED_LOCAL`; parecer R7: `PARTIAL`.
- R7 removeu `.venv`, snapshots de modelos recuperáveis e caches regeneráveis; preservou referências, avaliações, outputs, checkpoints personalizados, backups privados e histórico Git.
- Espaço livre aproximado: 7,5 GiB; workspace: ~1,4 GiB. Relatório: `reports/JVL-01R7_STORAGE_RECLAMATION.md`.
- Não há tag de recuperação integral. A recuperação permanece parcial por WAVs únicos sem backup independente e por reinstalações não testadas.

As of 2026-12-11, `main` is at `45bd902` (R5B). R4 is `0de0832`. The laboratory remains experimental: no definitive homologated voice exists. The preferred XTTS run is classified `HUMAN_PREFERRED_REFERENCE`.

The last known preservation evidence reports 53 evaluations and 4150 WAVs. Private data remains outside Git. Current disk pressure is material (~1.1 GiB free); model snapshots and generated audio are not duplicated by the portable export.

Next resumption priority: reconcile UI selectors, stored metadata and effective inference parameters before any new generation.
