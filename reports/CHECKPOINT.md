# JVL-01R2 — checkpoint canônico · 2026-12-11

## Estado atual
- R1 consolidada em commit local `5d528f0`; evidências históricas em `reports/FINAL_REPORT_R1.md` e `r1-validation.json`. Não repetir corpus/benchmarks válidos.
- P0 importação: PASS. Causa reproduzida: `len(rights.strip())<8` rejeitava “Própria” (6 caracteres), mensagem confundia origem e consentimento. FormData/checkbox funcionavam.
- Correção: quatro categorias, detalhes condicionais, consentimento explícito estrito, NFC/espaços/aliases de origem própria, erros PT-BR por campo; compatibilidade API/CLI anterior mantida. Documentação, categoria e integridade persistidas.
- API: PASS 39 testes direcionados, incluindo MP3/WAV e outros 22 contêineres. RAW e SD2 precisam metadados externos/resource fork, já não eram importáveis como upload autônomo.
- Navegador CPU/offline: PASS `reports/r2-validation.json`. Dois MP3 sintéticos autorizados, texto NOVO idêntico, Piper→OpenVoice real, escuta referência/base/resultado, WAV/config, notas/marcadores/pontuação ISOLADOS, filtros frase/modelo, reinício e recuperação pela interface.
- Compatibilidade de estratégia e recuperação de experimentos salvos pela UI: PASS. Modelos convencionais não são oferecidos como clonagem condicionada.
- R1 PASS reutilizado: Comparison Lab, observações/marcadores, anomalias (entrada de streamtest repetida 80x, áudios preservados), pronúncia opcional, Training Lab limitado real/exportações, Reports/rankings. Evidências `r1-validation.json`, `training-r1-validation.json`, `offline-cloning-r1.json`, `cloning-r1.json`, `xtts-matched-reference.json`.
- R2 PASS: análise controlada com PCM base idêntico, referência selecionada preferida 2/2 e WAVs distintos (`r2-influence.json`); regressão integrada 57 PASS; última bateria direcionada 40 PASS; 11 critérios de navegador PASS; JavaScript PASS; preservação 53/53 avaliações e 4150/4150 WAVs.
- Serviço principal reiniciado com código R2 em http://127.0.0.1:8765, ocioso e local; Chromium real confirmou Dashboard R2, formulário próprio condicional, Voice Studio compartilhado e referências/experimentos recuperados (`r2-service.json`).
- Indicadores: 32/32 critérios técnicos verificados, sem atribuir aprovação humana nem sucesso aos candidatos bloqueados. `r2-final-status.json` e `FINAL_REPORT_R2.md`. Código R2 em commit local `5850835`; consolidação R1 `5d528f0`. Evidências/docs em commit final seguinte; consultar `rtk git log -3 --oneline`.

## Preservação / limites
- 53 avaliações iniciais e 4150 WAVs: backup `.private/jvl01r1-initial`; nunca limpar/sobrescrever. Avaliações de navegador em `.private/browser-r2`, nenhum valor artificial em produção.
- Fixtures: Kokoro Alex/Dora autorizadas existentes; derivados MP3 e novos WAVs locais ignorados por Git. Não há referência pessoal importada pela automação.
- Um motor neural por vez; trava `.cache/runtime.lock`, baseline CPU, guardas RAM/disco/timeouts. Principal :8765 ocioso; teste :8766 encerrado. A análise separada atingiu 843MiB em 4,6s. Cinco WAVs novos reais, sem reconstruir corpus/baterias.
- BLOCKED opcionais: F5 checkpoint inacessível; RVC sem modelo de identidade autorizado; variantes grandes sem espaço. Fish/VoiceDesign pesos retirados recuperáveis; não restaurar. Binário Rust externo FAIL histórico, fora do escopo de alteração. Treinamento demonstra pipeline, não voz homologada. Homologação humana PENDING.

## JVL-01R4 — 2026-12-11
- Primeira bateria controlada pronta em `reports/JVL-01R4_CONTROLLED_VALIDATION.md`, estado `HUMAN_VALIDATION_READY`.
- Referência própria autorizada `31f531adb220454a95825ebd78f0e2bc`, SHA `c411f69d...f76c9`, sem clipping.
- Quatro novas saídas: Piper `31be7073...`, XTTS `340b2416...`, Chatterbox `ec8262bc...`, Piper→OpenVoice `9cce2496...` com tau 0,3.
- Nenhuma alteração funcional; avaliações 53/53 preservadas. Segunda bateria somente após seleção humana de até dois finalistas.

## Arquivos alterados R2
`src/voice_lab/{references,api,runtime}.py`, `studio/{index.html,r1.js}`, `tests/test_reference_import.py`, `scripts/{ui_r1_check,ui_r2_check,r2_reference_analysis,r2_finalize}.py`, isolamento de presets em `tests/test_core.py`; docs e evidências R2, este checkpoint.

## Próxima ação e comandos
- Nenhuma implementação obrigatória pendente. Próxima ação: homologação auditiva pelo titular em `docs/HUMAN_VALIDATION.md`; nova referência pessoal só mediante importação consciente/autorizada na UI. Não gerar pontuações pelo titular.
- Estado/commits: `rtk git status --short`; `rtk git log -3 --oneline`.
- Iniciar: `rtk proxy .venv/bin/python scripts/studio.py start`; abrir http://127.0.0.1:8765. Reiniciar apenas com `... stop` / `... start`.
- Se necessário, retomar E2E sem repetir inferências: `rtk proxy .venv/bin/python scripts/ui_r2_check.py`.
- Análise existente: `rtk proxy .venv/bin/python scripts/bounded.py --seconds 120 -- .venv/bin/python scripts/r2_reference_analysis.py`.
- Regressão quando houver nova alteração: `rtk proxy .venv/bin/python -m pytest -q --basetemp=.private/pytest-r2-temp`.
- Preservação: `rtk proxy .venv/bin/python scripts/preservation_audit.py`. Indicadores: `rtk proxy .venv/bin/python scripts/r2_finalize.py` (não executar apenas r1_progress, que gera visão histórica R1).

## JVL-01R5B — 2026-12-11
- R5A reconciliada sem reauditoria: os experimentos `07daf70e...`/áudio `916a781d...` e `8c9e9ec7...`/áudio `779bf26d...` tinham o mesmo nome legado, mas textos/IDs distintos. Notas 5/5 e 4/5 preservadas; nenhuma dimensão humana foi inferida.
- Implementados controles Chatterbox efetivos: seed condicionado a sampling, temperature, top-p, top-k, repetition penalty, exaggeration, threads/segmentação; CFG explicitamente não suportado. Defaults baseline: seed42, 2t, greedy, top-p1, top-k0, penalty1,2, exaggeration0,5.
- Seis inferências R5B sequenciais concluídas em `reports/JVL-01R5B_BENCHMARK.json`; todos EOS. Melhor medida técnica: 6 threads, RTF 6,358; RSS ~1,91–1,98 GiB. Amostras e parâmetros estão nos JSONs de saída e aguardam escuta humana.
- Relatório: `reports/JVL-01R5B_OPTIMIZATION.md`; reconciliação: `reports/JVL-01R5B_RECONCILIATION.json`. V3 PT-BR permanece candidato futuro; sem downloads/treino/integração JARVIS.
- Verificação: R5B controls/tokenization 7 PASS; core/R1 16 PASS; JS e compileall PASS. Serviço deve terminar saudável em `127.0.0.1:8765`.

## JVL-01R8 — 2026-12-12
- Arquivamento local verificado após correção do manifesto R6: `SHA256SUMS` portátil, `SHA256SUMS.original` preservado, 76/76 checksums verificados por restore em `/tmp`.
- Reconciliados os inventários: 44 referências no backup R6 (30 atuais + 14 privadas/fixtures) versus 30 referências no workspace R7. Preservados 60 assessments, 4.150 WAVs históricos e checkpoints customizados Piper.
- Auditoria pública continua `PUBLICATION_BLOCKED`: 38 caminhos absolutos em 8 arquivos históricos rastreados. Nenhum áudio/peso/referência/banco privado está rastreado; nenhuma licença foi atribuída.
- Estados finais: `ARCHIVAL_VERIFIED`, `EXTERNAL_BACKUP_PENDING`, `FULL_RECOVERY_UNVERIFIED`. Não houve push, Actions, geração, treino ou reinstalação pesada.
