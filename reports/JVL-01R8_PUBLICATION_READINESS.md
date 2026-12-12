# JVL-01R8 — Publicação e arquivamento final

Data: 2026-12-12 (America/Bahia)

## Classificação

- `ARCHIVAL_VERIFIED`
- `PUBLICATION_BLOCKED`
- `EXTERNAL_BACKUP_PENDING`
- `FULL_RECOVERY_UNVERIFIED`

## Evidências executadas

- O backup R6 `.private/jvl01r6-20261211T234153-0300` tem 10,723,557 bytes.
- `scripts/repair_backup_manifest.py` preservou o manifesto original em `SHA256SUMS.original` e regravou `SHA256SUMS` com caminhos relativos portáteis, sem alterar os hashes.
- Restore em diretório independente `/tmp` verificou 76/76 checksums.
- O inventário do backup registra 44 referências; a auditoria R7 registra 30 arquivos de referência no workspace. A diferença de 14 é o conjunto privado/fixtures incluído no backup, não uma perda: ambos os inventários são preservados.
- `reports/preservation-audit.json`: 60 avaliações atuais, 53 históricas inalteradas e 4.150 WAVs históricos com hashes preservados.
- `outputs/piper-training/` permanece preservado, com 19 arquivos; nenhum checkpoint personalizado foi removido.
- `git diff --check` passou. `git fsck --full` não encontrou corrupção; os três dangling trees já documentados permanecem.
- Auditoria estática pública encontrou 38 ocorrências de caminhos absolutos em 8 arquivos rastreados. Não foram encontrados áudios, pesos, referências ou bancos privados rastreadados pelo Git.
- Não existe licença de projeto adicionada; a decisão de licença continua com o titular.

## Limitações e pendências

- Não há destino externo disponível; não foi criada cópia redundante no mesmo disco. O backup independente de `outputs/` e checkpoints permanece pendente.
- O backup R6 é parcial: representa outputs por manifestos e exclui WAVs e modelos. A recuperação integral não foi verificada.
- `.venv` foi removido em R7; nenhum ambiente pesado foi reinstalado.
- A publicação Git permanece bloqueada até preparar e revisar uma cópia pública sanitizada separada. `main` e seu histórico original não foram reescritos.

## Procedimento futuro

Para publicar somente após a revisão da cópia sanitizada:

```bash
git clone --no-local /caminho/para/jarvis-voice-lab /tmp/jvl-public-review
cd /tmp/jvl-public-review
git remote remove origin
git remote add origin https://github.com/josue-sevahc/jarvis-voice-lab.git
git push --force-with-lease origin <ref-publica>:main
```

Esse procedimento exige substituir `<ref-publica>` pela ref sanitizada revisada; não publicar `main` diretamente enquanto a auditoria estiver bloqueada.

Para recuperação futura do backup parcial:

```bash
python3 scripts/restore.py /absolute/path/to/.private/jvl01r6-20261211T234153-0300 /absolute/new-restore
```

