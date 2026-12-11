# JVL-01R1 — Relatório consolidado

**Parecer técnico: TECHNICALLY_COMPLETE. Homologação humana: EM ANDAMENTO; aprovação auditiva final pendente.**

## 1. Resumo executivo

Laboratório local com comparação por frase/modelo, avaliações preservadas, observações e marcadores, diagnóstico de anomalias, pronúncia reversível, Voice Cloning Lab, jornada de corpus e treinamento controlado. Não houve integração, push, deploy, PR ou alteração no JARVIS principal. Não há serviço pago ou inferência remota obrigatória.
O indicador técnico é 100% dos critérios verificáveis da R1, separado de homologação e prontidão de integração. Ele não representa tempo restante nem qualidade de voz aprovada.

## 2. Estado inicial e final

Inicial: main em `ef066d597a145baa7c800a7ff17267874f8a2248`, alterações locais anteriores preservadas, Dashboard 91% desatualizado. Snapshot Git local em `.private/jvl01r1-initial/git-status.txt`. Snapshot de 1.527 metadados e 4.150 WAVs. A fila anterior já havia terminado. Foram encontradas 53 avaliações reais.
Final: 19 configurações instaladas de 26 entradas; 1619 gravações indexadas, sem deduplicação que esconda IDs/avaliações. Pesos retirados para retenção serial continuam discriminados em `retired-artifacts.json`; nenhum áudio original foi retirado.

## 3. Requisitos anteriores concluídos e pendentes

Preservadas 27 configurações consolidadas, com 1320 medições warm selecionadas. Total bruto: 1365 medições em 28 baterias completas. A matriz usa a bateria de maior N por modelo/voz/threads; síntese e conversão têm escopos separados. Matrizes e JSON/CSV preservados. Cadu finalista com 150 amostras warm, variantes Piper/Sherpa/Kokoro, Chatterbox com 45 amostras warm, OpenVoice com 45 conversões separadas, clientes Python/Rust HTTP, contrato real OpenJarvis, exportação Piper e variantes INT8/Sherpa.
Permanecem condicionais: RVC sem modelo de identidade autorizado; F5 PT-BR com checkpoint inacessível; Chatterbox PT-BR V3 e Fish S2-Pro fora do orçamento de armazenamento adicional. A matriz CANDIDATES.md distingue variantes, licenças e estado. O binário Rust nativo anterior aborta antes de gerar áudio; isso é FAIL preservado, não uma medição bem-sucedida. Correção/integração no projeto principal ficou fora do escopo autorizado.

## 4. Alterações funcionais

- Comparison Lab: modo inicial por frase, IDs por hash do texto original normalizado apenas em NFC/espaços; modo por modelo/família; filtros combináveis, ordenação, paginação de 30 cards, texto recolhível, reprodução exclusiva/sequencial e persistência de sessão.
- Avaliações: updates parciais sob flock, gravação atômica, histórico anterior reversível; observações editáveis com estado visual e salvamento no blur, marcadores opcionais. Favoritar ou escrever não cria pontuação.
- Voice Cloning Lab: autorização/importação/validação/escuta, referência condicionada Chatterbox/XTTS, conversão existente, TTS+OpenVoice, DSP e voz de treinamento distinguíveis; Voice Design por descrição com CPU/Vulkan comprovados; configuração reproduzível privada e exportações.
- Metadados novos: texto original/enviado, pronúncia, dicionário aplicado, seed, referência/hash e linhagem da conversão. Legados sem referência registrada são sinalizados; não foram atribuídas referências presumidas.

## 5. Inventário, licenças e offline

Inventário de arquivos/hashes em artifact-inventory.json e catálogo detalhado em docs/MODEL_REGISTRY.md. Código/pesos/referências têm direitos distintos: Piper GPL com termos individuais dos dados; Sherpa Apache; Kokoro Apache-2.0; OpenVoice MIT; Chatterbox ONNX MIT; Fish1.5 código Apache e pesos CC-BY-NC-SA4; XTTS CPML; Qwen pesos Apache/runtime MIT. Miro tem conflito de termos NC/ND versus NC/SA documentado. Nenhuma licença geral dos pesos autoriza automaticamente uma voz real de terceiros.
As referências pareadas R1 são Alex e Dora sintéticos produzidos localmente com Kokoro, com consentimento técnico, origem, transcrição e SHA registrados. Referências pessoais, datasets, notas humanas e pesos ficam fora do Git.
CPU é baseline. Piper teve trace nativo sem transmissão Internet; OpenVoice e Chatterbox completaram novas inferências com conexões Python negadas. Esse teste não é prova universal de ausência de qualquer syscall em todos os candidatos. Vulkan funcionou no Qwen, sem alegação geral de aceleração ONNX ou redução de memória total da GPU integrada.

## 6. Preservação das avaliações

53/53 avaliações iniciais com valores idênticos; 53 pontuações atuais. 4150/4150 hashes de WAV originais preservados. Auditoria: **PASS**. Backup recuperável `.private/jvl01r1-initial`; histórico `.private/assessment-history`. Nenhuma migração destrutiva ou renumeração.
Navegador e testes utilizam avaliações/jobs isolados. Notas simuladas não são usadas na persistência do titular. A reinicialização verificou a conservação de valores anteriores e de observações novas no armazenamento isolado.

## 7. Anomalias e causa raiz

Quatro streamtests têm ~229,8s. A entrada contém 80 repetições da mesma frase; três têm 80 blocos e um tem 81 blocos (bloco adicional de espaço em branco). A soma dos WAVs e pausas coincide com a saída, diferença de 0 s. A causa demonstrada é entrada repetida de teste de streaming apresentada junto às amostras, sem evidência de degeneração neural ou duplicação na concatenação. Os testes futuros usam 12 repetições. Os quatro arquivos, inclusive a avaliação existente, continuam disponíveis e sinalizados.
O ASR da gravação longa avaliada retornou texto vazio (WER 1). Isso é uma limitação observada do reconhecedor sobre esse áudio e não prova de silêncio: PCM, RMS, blocos e duração são válidos. Não foi substituída por uma transcrição inventada. Consulte anomaly-investigation.json, metadados e asr-r1.json.
Detecção leve em novas gerações e scanner incremental: arquivo inválido/vazio, silêncio, clipping, entrada repetida, duração relativa ao número de palavras/velocidade, divergência ASR e repetição adicional na transcrição. Não existe corte universal que invalide falas longas legítimas. Flags automáticas são separadas dos marcadores humanos.

## 8. Clonagem e conversão executadas

Texto pareado: “Todos os sistemas estão operacionais.”, seed 42, duas referências distintas. RTF OpenVoice mede somente conversão; TTS base é excluído. Chatterbox mede a síntese condicionada, portanto os custos têm escopos distintos. Piper Cadu→OpenVoice (2), Kokoro Alex→OpenVoice (2) e Chatterbox (2): seis WAVs reais. Em 6/6, o embedding do resultado ficou mais próximo da referência selecionada. Cosseno entre as referências: 0,633. É evidência de influência do condicionamento, com possível viés do próprio descritor do conversor, não aprovação humana de identidade.

| Estratégia | Referência | RTF | Cosseno Alex | Cosseno Dora |
|---|---|---:|---:|---:|
| piper-cadu → openvoice-v2 | 017d570f | 0.550 | 0.746 | 0.424 |
| piper-cadu → openvoice-v2 | 24288b61 | 0.477 | 0.367 | 0.669 |
| kokoro-onnx-fp32 → openvoice-v2 | 017d570f | 0.504 | 0.853 | 0.492 |
| kokoro-onnx-fp32 → openvoice-v2 | 24288b61 | 0.490 | 0.407 | 0.718 |
| chatterbox-onnx-q4 → chatterbox-onnx-q4 | 017d570f | 3.546 | 0.553 | 0.484 |
| chatterbox-onnx-q4 → chatterbox-onnx-q4 | 24288b61 | 3.412 | 0.693 | 0.733 |

Fish FP32: 3 smokes, RTFs [8.08, 7.81, 7.73], contra 42–59 em BF16 emulado nesta CPU AVX2. Qwen 0.6B Q8 teve 3 clones anteriores. Qwen VoiceDesignQ4: 6 gerações completas em CPU/Vulkan, EOS confirmado; CLI frio inclui carregamento; pesos retirados ao final para priorizar XTTS instalado, com restauração conhecida e interface desabilitada. Nenhuma comparação de velocidade GPU é inferida de poucos smokes.
XTTS: SMOKE_PASS; 3 WAVs. Evidência detalhada xtts.json/xtts-failure.json e xtts-feasibility.json, sem converter bloqueios anteriores em sucesso. Adaptador instalado no fluxo TTS condicionado do Voice Cloning Lab; duas referências adicionais estão em xtts-matched-reference.json.

## 9. Treinamento experimental

Pipeline inicial: VITS compacto 96/384/4 camadas, batch 1, CPU com 2 threads, quatro passos manuais G/D em duas batches inicialmente; discriminador de escala ativo e cinco de período congelados/pulados. Checkpoint real e ONNX~14MiB. INT8 só MatMul/Gemm (convoluções float), sem redução de tamanho/velocidade presumida. Piper e Sherpa geraram WAV finito; fala não homologada, potencialmente ininteligível. Esses modelos são excluídos de ranking/ASR e da síntese normal.
Jornada R1: importação/autorização, proposta ASR local, revisão, segmento derivado, normalização opcional, validação, manifest e estatísticas, dataset não destrutivo. Ações fixas smoke/resume/export/variants, seleção de dataset preparado, 4–8 passos e limites. Não há executor arbitrário. Warm-start restaura somente pesos, reinicia otimizador/contador; não é retomada exata. Novos checkpoints/configs/exports têm revisão, preservando os anteriores; cadastro personalizado fica privado.
Último treino: `TRAINING_SMOKE_PASS`, global_step=4, resumed_from=outputs/piper-training/smoke.ckpt. Logs e estados no Training Lab e reports/TRAINING.md.

## 10. Métricas e rankings

Rankings percebidos, eficiência, clonagem/conversão, equilíbrio diário e evolução personalizada são separados. Pontuações, observações, N, distribuição e cobertura por configuração estão no **HUMAN_RESULTS.md privado**, human-summary.json e human-samples.json/CSV, disponíveis também em Reports. Médias com coberturas distintas não estabelecem vencedor universal. Amostras novas ficam pendentes.
Eficiência warm existente (carga/DSP fora do RTF; bloco WAV disponível, não latência no alto-falante):

| Modelo / voz / threads | N warm | RTF mediano | p95 primeiro bloco(s) | Pico worker MiB |
|---|---:|---:|---:|---:|
| piper-cadu / default / 6 | 150 | 0.0335 | 0.201 | 427 |
| piper-cadu / default / 4 | 45 | 0.0368 | 0.227 | 391 |
| piper-cadu / default / 2 | 45 | 0.0538 | 0.330 | 355 |
| piper-faber / default / 2 | 45 | 0.0559 | 0.291 | 309 |
| piper-jeff / default / 2 | 45 | 0.0563 | 0.308 | 305 |
| piper-cadu-int8 / default / 2 | 45 | 0.0631 | 0.416 | 363 |
| piper-miro-int8 / default / 2 | 45 | 0.0637 | 0.380 | 304 |
| piper-jeff-int8 / default / 2 | 45 | 0.0656 | 0.433 | 312 |

Dicionário experimental: lista de 13 termos, n=1 lista por modo/motor; WER Piper 0,769→0,385, Kokoro 0,692→0,231. ASR pode errar termos estrangeiros; resultado não atribui nota humana nem comprova naturalidade. Texto original permanece registrado e a transformação é opcional por modelo.

## 11. Testes PASS, FAIL, SKIP e BLOCKED

- PASS: suíte automatizada final e navegador funcional conforme r1-validation.json; preservação de 53 avaliações/4.150 WAVs; notas/marcadores e exportação; filtros/associação; áudio exclusivo/sequencial; importação/validação; conversão/clonagem pareadas; reinicialização/recuperação; offline local.
- FAIL preservado: binário Rust nativo anterior aborta; tentativas de compilação/RAM históricas antes das correções; uma suíte lançada durante o navegador teve 5 rejeições da trava, seguida de execução serial. Tentativas UI identificaram condições de espera do teste, corrigidas sem editar avaliações reais. Logs e histórico R1 permanecem.
- SKIP justificado: não repetir as baterias/áudios/exports anteriores válidos; nenhuma integração/push/deploy/PR/Actions; não usar vozes desconhecidas de terceiros.
- BLOCKED/condicional: checkpoints F5 inacessíveis, RVC sem modelo autorizado, variantes adicionais maiores que o disco. Guardas continuam podendo bloquear treino/download; nenhuma execução bloqueada é apresentada como qualidade homologada.

## 12. Arquivos relevantes

Código: src/voice_lab/{evaluations,recordings,anomalies,pronunciation,reporting,training,transcription,design}.py; api/runtime/worker/registry; studio/index.html e r1.js. Validação: tests/test_r1.py, scripts/ui_r1_check.py, preservation_audit.py, cloning_r1.py, offline_cloning_r1.py, asr_r1.py. Matrizes: COMPARISON.md, CANDIDATES.md, comparison-matrix.json/CSV, candidate-matrix.json. Corpus e arquivos de voz ficam nas áreas locais ignoradas.

## 13. Commits e Git

Entregas em commits locais coerentes, sem push. Estado inicial preservado em `.private/jvl01r1-initial`. O arquivo local `reports/final-git-state.json` registra HEAD, branch, log e árvore finais após os commits, sem autorreferência do commit. Não inclui dados privados de homologação.

## 14. Iniciar e utilizar

```bash
cd \$PROJECT_ROOT
rtk proxy .venv/bin/python scripts/studio.py start
rtk proxy xdg-open http://127.0.0.1:8765
rtk proxy .venv/bin/voice-lab synthesize 'Às suas ordens, senhor.' --model piper-cadu --threads 6
rtk proxy .venv/bin/voice-lab synthesize 'Python e PostgreSQL no JARVIS.' --model piper-cadu --pronunciation-mode normalized
rtk proxy .venv/bin/voice-lab convert outputs/ID.wav --reference references/REF.wav
rtk proxy .venv/bin/python scripts/preservation_audit.py
rtk proxy .venv/bin/python scripts/studio.py stop
```
Voice Design requer preparar novamente os pesos retirados, conforme README. Substitua IDs pelos arquivos reais exibidos no Studio. A importação autorizada e demais comandos estão no README; API local em /docs. Descarregue o motor da interface antes de usar CLI separado.

## 15. Roteiro de homologação

docs/HUMAN_VALIDATION.md: comparar por frase; escutar referência/base/conversão; avaliar duas referências no mesmo texto; anotar ruído/robô/pronúncia/repetição/entonação; comparar dicionário original/normalizado; escutar textos longos e novos; verificar sessão contínua; escolher finalistas sem apagar defeitos; exportar e aprovar explicitamente voz/direitos.

## 16. Recomendação futura

Cadu Piper FP32 CPU com 6 threads é baseline de eficiência medido: RTF 0,0335, p95 do bloco 0,201 s, pico~427MiB, n150. Para identidade personalizada, comparar Piper/Kokoro+OpenVoice, Chatterbox e XTTS com referência própria autorizada. Escolher a base pelo ranking humano com N/cobertura, sem converter throughput em qualidade. Voice Design oferece alternativa fictícia sem referência. Fish/XTTS/Qwen cloning continuam candidatos de lote, condicionais a licenças e custo real.
A próxima missão de integração deve começar somente após escolha/homologação do titular e revisão das licenças; corrigir/validar o caminho nativo do JARVIS em escopo próprio, implementar contrato de lifecycle/fallback local e medir latência percebida na aplicação real. Nenhuma dessas mudanças foi aplicada ao repositório principal nesta missão.
