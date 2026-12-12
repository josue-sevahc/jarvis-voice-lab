# JVL-01R3 — Workflow Discovery

Data da auditoria: 2026-12-11. Escopo: leitura estática de código, documentação e evidências já existentes. Nenhum teste, inferência, benchmark, treinamento, download ou alteração funcional foi executado nesta missão.

## 1. Baseline analisada

- Repositório: `jarvis-voice-lab`, branch `main`; `git status --short --branch` reportou apenas `## main` (working tree limpo no início).
- Checkpoint: `reports/CHECKPOINT.md` (JVL-01R2, código R2, commits locais `5d528f0`/`5850835`, homologação humana `PENDING`).
- Fontes principais: `src/voice_lab/api.py`, `runtime.py`, `worker.py`, `references.py`, `training.py`, adapters, `studio/index.html`, `studio/r1.js`, `docs/API.md`, `docs/ARCHITECTURE.md`, `docs/MODEL_REGISTRY.md`, `docs/HUMAN_VALIDATION.md` e relatórios R1/R2.
- Não foram tratados como implementação os candidatos descritos apenas em pesquisa, os pesos retirados ou os motores sem artefato instalado.

## 2. Resumo executivo

O laboratório implementa uma cadeia local e reproduzível de importação autorizada, TTS convencional, TTS condicionado por referência em alguns adapters, conversão OpenVoice, DSP, comparação/avaliação, preparação de corpus e treinamento experimental controlado. A API e a UI possuem escopos coerentes e guardas de autorização, integridade, CPU, memória, disco, fila e cancelamento.

O núcleo mais maduro é TTS local + DSP + Comparison Lab + importação/uso de referências + OpenVoice. Evidências R1/R2 registram API/UI/offline funcionais, influência controlada da referência e preservação de dados. Isso não equivale a homologação de identidade vocal ou qualidade percebida. Treinamento é um pipeline de smoke/exportação, não uma voz personalizada homologada.

### Diagrama geral

```mermaid
flowchart LR
  UI[Studio HTML/JS] --> API[FastAPI loopback 127.0.0.1:8765]
  CLI[CLI / clientes Python e Rust] --> API
  API --> Q[Fila persistente de jobs]
  Q --> W[Worker Python isolado]
  W --> TTS[TTS: Piper/Sherpa/Kokoro/eSpeak/XTTS/Chatterbox]
  W --> OV[OpenVoice V2 conversion]
  W --> DSP[FFmpeg DSP]
  REF[Referências autorizadas + SHA + metadados] --> XT[XTTS/Chatterbox conditioning]
  REF --> OV
  REF --> DS[Dataset 22.050 Hz]
  DS --> TR[Training Lab: smoke/export/variants]
  TTS --> OUT[outputs WAV + JSON]
  OV --> OUT
  DSP --> OUT
  OUT --> CMP[Comparison Lab / Reports / ratings]
```

## 3. Inventário dos workflows

Legenda de maturidade: `VERIFIED` = evidência existente de execução funcional; `IMPLEMENTED_UNVERIFIED` = código sem validação suficiente; `PARTIAL` = escopo incompleto; `BLOCKED` = dependência/erro conhecido; `NOT_IMPLEMENTED` = inexistente.

### WF-01 — Importação e preparação de referências vocais — VERIFIED

1. **Finalidade/ponto de entrada:** Voice Studio/Voice Cloning Lab, formulário em `studio/r1.js:function referenceForm/uploadReference`; também `POST /references` e CLI `import-reference`.
2. **Pré-requisitos:** arquivo autorizado, consentimento explícito, origem e direitos; áudio 1–120 s, até 40 MB/8 canais, finito e não silencioso.
3. **Sequência real:** multipart → `reference_authorization()` → `soundfile` valida/decodifica → mono PCM16 WAV → SHA-256 e manifest JSON em `references/`.
4. **Serviços/motores:** FastAPI, `soundfile`, NumPy; não carrega motor neural e não extrai embedding na importação.
5. **Parâmetros:** arquivo, `source_kind`, `rights`, `consent`, `transcript`; normalização NFC/espaços e aliases legados.
6. **Artefatos/reuso:** WAV canônico, JSON com categoria, direitos, consentimento, formato, duração, RMS, clipping, transcrição e SHA; `GET /references`; segmentos derivados via `POST /references/segment`.
7. **Limitações:** licença declarada não é verificada automaticamente; não há edição/remoção de referência, nem perfil independente ou multi-referência.
8. **Evidência/instrução:** R1/R2 e `reports/r2-validation.json` registram importação e validação. Pela UI, importar, revisar transcrição, marcar autorização e só então selecionar a referência em outro workflow.

### WF-02 — Extração, armazenamento e reutilização de identidade vocal — PARTIAL

1. Não há tela/entidade de identidade vocal. A extração ocorre sob demanda durante geração/conversão, no adapter, após a referência já autorizada.
2. `XTTS` usa `get_conditioning_latents()` e cache RAM por SHA da referência (`adapters/xtts.py`); `Chatterbox` gera conditioning no ONNX e mantém cache RAM limitado por SHA (`adapters/chatterbox_onnx.py`); `OpenVoice` extrai speaker embedding/SE e persiste `.npy` em `models/OpenVoiceV2/embeddings`, chaveado por áudio + hash do checkpoint (`adapters/openvoice.py`).
3. O runtime encaminha a mesma referência autorizada a cada nova geração (`runtime.py:123-145`, `worker.py:33`). OpenVoice também extrai embedding do source e da referência na conversão.
4. Não existe perfil vocal nomeável, editável, duplicável ou com múltiplas referências. Preset e experimento guardam parâmetros/linhagem, não uma identidade independente.
5. Maturidade: condicionamento XTTS/Chatterbox/OpenVoice tem evidências reais R1/R2; persistência de embedding OpenVoice é comprovada por código, não por uma API de perfil.

### WF-03 — Síntese convencional — VERIFIED

1. **Entrada:** Voice Studio, CLI, clientes, `POST /synthesize`; fila → `runtime.synthesize()` → worker segmenta por sentença → adapter → WAVs de chunks → concatenação e pausas → DSP opcional → JSON.
2. **Motores:** Piper, Sherpa VITS/Kokoro, Kokoro ONNX/native, eSpeak, Chatterbox/XTTS quando selecionados como TTS; registry em `benchmarks/catalog.json` e `docs/MODEL_REGISTRY.md`.
3. **Parâmetros:** texto, modelo, voz, velocidade, threads, segmentação, pausa, preset/custom DSP, pronúncia e seed. `temperature`, CFG, top-p/min-p e repetition penalty não são campos da API/UI.
4. **Artefatos:** WAV final, WAVs de chunks, JSON com texto original/engine, configuração, tempos, RTF, RSS, device CPU e anomalias; `GET /results/files`.
5. **Evidência/instrução:** API/UI/offline e baterias R1/R2 existentes. Selecionar modelo/voz, texto, velocidade/threads/preset, gerar e conferir o WAV e o JSON.

### WF-04 — Clonagem direta por referência — VERIFIED, limitada a adapters compatíveis

1. **Entrada:** estratégia `clone` no Voice Cloning Lab; `POST /synthesize` com `reference` autorizado.
2. **Sequência:** referência validada por `authorized()` → runtime encaminha path → XTTS latentes ou Chatterbox conditioning → síntese do texto novo → WAV/JSON com conditioning.
3. **Motores reais:** `xtts-v2-cpu` e `chatterbox-onnx-q4` têm capability `clone`; Piper/Sherpa/Kokoro/eSpeak não usam a referência durante TTS. A UI filtra essa diferença em `studio/r1.js:76-78`.
4. **Parâmetros:** referência, texto, seed, velocidade (XTTS efetivamente exige 1.0; velocidade pode ser DSP posterior), threads e limites de texto; demais sampling controls não expostos.
5. **Evidência:** `reports/cloning-r1.json`, `offline-cloning-r1.json`, `xtts-matched-reference.json`, `reports/r2-influence.json` e `FINAL_REPORT_R1/R2.md`; evidência de influência, não de aprovação humana.
6. **Limitações:** uma referência por geração; sem perfil persistente/multi-referência; Chatterbox é export multilíngue Q4, não a variante PT-BR V3; modelos convencionais não são clonagem condicionada.

### WF-05 — Conversão vocal e TTS seguido de conversão — VERIFIED

1. **Entrada:** botão OpenVoice no Cloning Lab, `POST /convert`; source deve ser WAV em `outputs`, referência deve ser autorizada.
2. **Sequência:** TTS base convencional → resultado salvo → OpenVoice extrai conditioning do source e target → `ToneColorConverter.convert(..., tau)` → WAV e metadata de linhagem.
3. **Parâmetros:** source, reference, threads 1–6, `tau` 0.1–0.5, seed 0–2^31−1. A UI expõe source/reference e strategy; tau é controlável no Lab de clonagem.
4. **Artefatos/reuso:** WAV convertido, JSON com source/result/reference SHA, conditioning/conversion time, tau e seed; embedding cache OpenVoice persistente por hash.
5. **Evidência:** conversões pareadas R1/R2, `reports/openvoice.json`, logs `cloning-r1`/`offline-cloning-r1`; TTS e conversão têm métricas separadas.
6. **Limitações:** OpenVoice não é TTS PT-BR; exige source gerado localmente e checkpoint/dependências instalados; não há conversão arbitrária de arquivo externo pela API.

### WF-06 — Personalização vocal e DSP — VERIFIED para DSP; PARTIAL para identidade

1. **Entrada:** Voice Studio preset/custom JSON e estratégia `dsp`; `processing/dsp.py`.
2. **Sequência:** síntese produz raw WAV → `process()` chama FFmpeg separado → mono PCM16, filtros e análise → final com sufixo de preset.
3. **Controles:** presets original/natural/deep/formal/cinematic/assistant/custom; highpass, bass_db, pitch, tempo, deess, compress, normalize, sample_rate. Presets podem ser salvos via `POST /presets/{name}` e exportados pela UI.
4. **Limitação essencial:** DSP altera timbre/tempo/dinâmica do áudio, mas não cria identidade vocal nem substitui referência/embedding. `gain` e controle explícito de dinâmica não existem como campos; compress/normalize são presets/flags.
5. **Evidência/instrução:** amostras DSP R1 e UI R2. Gerar base, escolher preset ou JSON validado, comparar raw/final; não chamar o resultado de clonagem.

### WF-07 — Comparação, avaliação e ranking — VERIFIED tecnicamente; HUMAN VALIDATION PENDING

1. **Entrada:** Comparison Lab, Reports, `GET /results`, `GET /ratings`, `POST /ratings/{id}`, `/human-reports`, export JSON/CSV.
2. **Sequência:** agrupa por frase/modelo/voz/preset/referência, filtros e ordenação → reprodução exclusiva/sequencial/blind → score 1–5, notas, marcadores, favorite/finalist → relatórios com N/distribuição/cobertura.
3. **Motores/recursos:** usa WAVs e metadata já persistidos; ASR é proxy separado. Não há ranking neural automático de identidade.
4. **Evidência:** 53 avaliações e 4.150 WAVs preservados; R1/R2 registram filtros, playback, anomalias, exportação e isolamento da cópia de browser.
5. **Limitação:** métricas técnicas/ASR não substituem escuta; notas existentes não são aprovação final. Titular deve seguir `docs/HUMAN_VALIDATION.md`.

### WF-08 — Preparação de corpus e datasets — VERIFIED

1. **Entrada:** Training Lab; `POST /references/transcribe`, `/references/segment`, `/datasets/prepare`.
2. **Sequência:** referência autorizada → ASR opcional propõe timestamps → revisão humana → segmento derivado opcional/normalização → validação de transcript → resampling para 22.050 Hz → `audio/`, `metadata.csv`, `manifest.json`.
3. **Parâmetros:** 1–500 clips, nome seguro até 50 caracteres, texto sem pipe/newline, segmento mínimo 1 s, início/fim, normalize; transcript pode vir do manifest.
4. **Persistência:** dataset não destrutivo, preserva referência original e autorização; `GET /datasets`. `training_executed:false` no manifest inicial.
5. **Evidência/instrução:** jornada R1/R2 e arquivos de training reports. Importar/revisar/segmentar, confirmar transcrições e preparar dataset; não presumir que preparação treinou uma voz.

### WF-09 — Treinamento, exportação e inferência personalizada — PARTIAL

1. **Entrada:** Training Lab, `POST /training/run` com ações fixas `smoke`, `resume`, `export`, `variants`; `training.py` usa subprocesso bounded.
2. **Sequência:** dataset validado → descarrega runtime → guardas RAM/disco → scripts Piper compactos → checkpoint/exportação ONNX → variantes INT8/Sherpa → registry privado de modelos experimentais.
3. **Parâmetros:** dataset, steps 4–8, ação; threads e demais hiperparâmetros são internos dos scripts. Não há editor geral de arquitetura, learning rate, batch, epochs ou optimizer na UI/API.
4. **Artefatos:** logs, checkpoints/exports em `outputs`, manifests e modelos `piper-training-*`; capability `tts`, `quality_ready:false` e aviso de não homologação.
5. **Evidência:** `reports/TRAINING.md`, `training-r1-validation.json`, `reports/piper-training.json` e logs históricos demonstram pipeline/smoke/exportação. Não demonstram voz personalizada de qualidade.
6. **Limitações:** warm-start não restaura optimizer/contador; depende de espaço/RAM e datasets válidos; inferência personalizada pode usar export instalado, mas não foi homologada humanamente.

### WF-10 — Persistência, reutilização e portabilidade de configurações/perfis — PARTIAL

1. **Implementado:** presets JSON (`reports/presets.json`), exportação de preset pela UI, metadata completa por resultado, experimentos privados em `.private/experiments`, recuperação via `GET /experiments` após reinício e WAV/JSON individuais.
2. **Reprodução:** parâmetros do resultado, modelo/voz, referência path/SHA, seed, DSP, pause/segment, threads e texto ficam registrados; referência original e dependências locais precisam continuar disponíveis.
3. **Não implementado:** perfil vocal independente, pacote autocontido de modelo+embedding+referências, portabilidade entre máquinas, múltiplas referências e edição/duplicação de perfil. Configuração não contém pesos ou dependências.
4. **Evidência:** R2 confirmou recuperação de experimentos e exportação JSON/WAV. Instrução: salvar experimento, exportar JSON e cada WAV, preservar referência autorizada e registry/model checkpoint compatível.

## 4. Matriz de parâmetros efetivamente encontrados

Classificação: `UI_AVAILABLE`, `API_ONLY`, `INTERNAL`, `SUPPORTED_NOT_EXPOSED`, `INEFFECTIVE`, `UNSUPPORTED`, `UNVERIFIED`. Encaminhamento por código não implica efeito comportamental sem teste específico.

| Parâmetro técnico | Workflow/motor | Tipo/unidade e padrão/intervalo | UI | API | Runtime/efeito | Classe |
|---|---|---|---|---|---|---|
| `model_id`, `voice` | WF-03/04 | string; modelo padrão `sherpa-cadu`, voz primeira do registry | sim | sim | seleciona adapter/voz | UI_AVAILABLE |
| `language` | TTS | metadata; `pt-BR`/`pt-br` por modelo | não | indireto | fixo no adapter/registry | INTERNAL |
| `reference` | WF-04/05 | path autorizado; nenhum por padrão | sim | sim | validado por SHA e enviado ao adapter | UI_AVAILABLE |
| `speed` | WF-03/04 | float 0.7–1.4, padrão 1.0 | sim | sim | Piper/Sherpa/Kokoro/eSpeak; XTTS rejeita !=1 | UI_AVAILABLE |
| `threads` | todos os jobs | int 1–6, padrão 2 | sim | sim | env/ONNX/Torch; um worker | UI_AVAILABLE |
| `seed` | síntese/conversão | int 0–2147483647, padrão 42 | não | sim | seeds Python/NumPy/Torch quando carregado | API_ONLY |
| `segment` | WF-03 | bool, padrão true | não | sim | split por sentença no worker | API_ONLY |
| `pause_ms` | WF-03 | int 0–2000, padrão 120 | sim | sim | zeros PCM entre chunks | UI_AVAILABLE |
| `pronunciation_mode` | WF-03 | original/normalized/model | via controle do Studio | sim | transforma texto antes do worker | UI_AVAILABLE |
| `preset`/`custom` | WF-06 | preset ou JSON; bounds em `dsp.py` | sim | sim | FFmpeg após áudio raw | UI_AVAILABLE |
| `highpass` | DSP | Hz 20–250 | JSON custom | sim | filtro FFmpeg | UI_AVAILABLE |
| `bass_db` | DSP | dB −6..6 | JSON custom | sim | filtro FFmpeg | UI_AVAILABLE |
| `pitch` | DSP | fator 0.8–1.2 | JSON custom | sim | rubberband formant-preserved | UI_AVAILABLE |
| `tempo` | DSP | fator 0.7–1.4 | JSON custom | sim | rubberband | UI_AVAILABLE |
| `deess` | DSP | 0–1 | JSON custom | sim | FFmpeg deesser | UI_AVAILABLE |
| `compress`, `normalize` | DSP | bool, falso salvo salvo preset | JSON custom | sim | compressor/loudnorm | UI_AVAILABLE |
| `sample_rate` | DSP | Hz 8.000–48.000 | JSON custom | sim | saída FFmpeg | UI_AVAILABLE |
| `tau` | WF-05 OpenVoice | float 0.1–0.5, padrão .3 | parcialmente no Lab | sim | `ToneColorConverter.convert` | API_ONLY |
| `gpt_cond_len`, `gpt_cond_chunk_len`, `max_ref_length` | XTTS | 3/3/4 s, fixos | não | não | `get_conditioning_latents` | INTERNAL |
| `temperature`, `cfg_weight`, `top_p`, `min_p`, `repetition_penalty` | TTS/cloning | não há campos/encaminhamento | não | não | não identificado na variante integrada | UNSUPPORTED |
| Chatterbox `max_tokens` | WF-04 | interno, loop bounded | não | não | fixo no adapter; timeout 150 s | INTERNAL |
| `steps` | WF-09 | int 4–8, UI/API | sim | sim | scripts de treino compactos | UI_AVAILABLE |
| learning rate/batch/epochs/optimizer | WF-09 | não expostos | não | não | defaults dos scripts/upstream | SUPPORTED_NOT_EXPOSED/UNVERIFIED |
| `backend`, `precision`, `device` | runtime/model | registry; CPU efetivo, ONNX FP32/INT8/PyTorch FP32 | device só Voice Design | indireto | provider CPU; Voice Design CPU/Vulkan condicionado | API_ONLY/INTERNAL |
| `gain`, dinâmica explícita | WF-06 | inexistente como controle | não | não | somente bass/compress/normalize | UNSUPPORTED |

Contagem operacional da matriz: 25 linhas de parâmetros; 14 `UI_AVAILABLE`, 3 `API_ONLY` puros, 4 `INTERNAL`, 2 `UNSUPPORTED`, 2 `SUPPORTED_NOT_EXPOSED/UNVERIFIED` (uma linha combinada de treinamento e uma de runtime). Não há parâmetro identificado como `INEFFECTIVE`; efeito comportamental deve ser separado das evidências de código.

## 5. Matriz de recursos computacionais e motores

| Workflow | Runtime/modelos | Precisão/dispositivo | Carga/cache/concorrência | Offline e medições existentes |
|---|---|---|---|---|
| WF-03 | Piper/Sherpa/Kokoro/eSpeak; Chatterbox/XTTS como adapters TTS | ONNX INT8/FP32, PyTorch FP32, CPU | um worker/motor; threads 1–6; unload na troca; cache é modelo carregado | offline local; R1/R2 têm RTF/RSS/latência por baterias existentes |
| WF-04 | XTTS-v2 CPU, Chatterbox ONNX Q4 | PyTorch FP32 / ONNX mixed Q4, CPU | conditioning RAM por referência; uma referência; Chatterbox limpa cache anterior | offline; influência R2 e clonagem R1 existentes |
| WF-05 | OpenVoice V2 + source Piper/Kokoro | PyTorch FP32 CPU | embeddings `.npy` por source/reference+checkpoint hash; conversão sequencial | offline; métricas de conditioning/conversion e 6 conversões existentes |
| WF-06 | FFmpeg/rubberband, sem pesos | PCM16 mono, CPU subprocess | pós-processamento sequencial, timeout 90 s; sem cache de áudio | local; amostras DSP existentes, sem novo benchmark |
| WF-07 | WAV/JSON/ASR proxy/reporting | CPU para serviço/UI; humano para julgamento | persistência em JSON, flock/cópia privada; reprodução no browser | local; 53/4.150 preservados; homologação não concluída |
| WF-08 | soundfile/NumPy/SciPy, ASR opcional | PCM16 22.050 Hz | dataset sequencial, não destrutivo | local; pipeline verificado historicamente |
| WF-09 | Piper upstream + export ONNX/INT8/Sherpa | CPU, compact smoke, guardas RAM/disco | subprocesso bounded até 300 s; runtime descarregado; sem treino concorrente | local; smoke/export histórico, não qualidade homologada |
| WF-10 | JSON privado, WAV, registry local | depende do modelo; referência/weights não empacotados | persistência por arquivo, recuperação após reinício | local; portabilidade entre instalações não comprovada |

Medições válidas não foram recalculadas: a análise separada do checkpoint registrou 843 MiB/4,6 s; os demais números devem ser consultados nos relatórios citados por bateria/modelo. Não há base para afirmar RAM/latência universal por workflow.

## 6. Diagnóstico específico da clonagem

- **Após importar:** o arquivo é validado, decodificado, convertido para mono PCM16, recebe SHA e manifest; nenhum motor neural é carregado e nenhum embedding é extraído nessa etapa.
- **Extração:** acontece na primeira geração/conversão que usa a referência: latentes XTTS, conditioning Chatterbox ou speaker embedding OpenVoice. OpenVoice persiste `.npy`; XTTS/Chatterbox usam cache no processo.
- **Reutilização:** sim, enquanto o cache é válido e a referência/checkpoint correspondem; a API continua exigindo a referência autorizada. Não existe `VoiceProfile` independente.
- **Nomear/editar/duplicar/múltiplas referências:** não como perfil. É possível nomear experimento/preset; referência pode ser segmentada em derivado, mas não agregada numa identidade multi-referência.
- **Estratégias:** clonagem direta XTTS/Chatterbox; TTS seguido de conversão OpenVoice; DSP; Voice Design por descrição não usa referência; treinamento cria modelo experimental separado, não perfil de clonagem.
- **Evidências reais:** R1/R2 registram Piper/Kokoro→OpenVoice, Chatterbox, XTTS e influência controlada da referência. Nenhuma dessas evidências é homologação auditiva final.
- **Ajuste sem reimportar:** sim para texto, preset/DSP, velocidade, threads, seed e tau conforme estratégia, desde que a referência permaneça armazenada/autorizada; não há edição de identidade/embedding.
- **Configuração reproduzível:** sim, por metadata de resultado, preset exportável e experimento privado; dependem de pesos/model registry, versões/dependências, referência original íntegra e caminhos locais. O JSON não inclui pesos nem torna o pacote portátil.
- **Autorização:** o erro anterior foi corrigido. Evidências: checkpoint R2, código `reference_authorization()`/FormData estrito, erros por campo, compatibilidade `Própria`, e validações documentadas em `reports/r2-validation.json`/`FINAL_REPORT_R2.md`. Isso comprova correção do fluxo de autorização, não autorização real de uma gravação pessoal.

## 7. Lacunas priorizadas

| Prioridade | Problema | Impacto | Intervenção mínima | Dependências | Esforço |
|---|---|---|---|---|---|
| P0 | Não há perfil vocal independente; identidade depende de referência local e caches de adapter | impede portabilidade/reuso como produto de perfil | definir schema/API de perfil com linhagem, consentimento e referências | decisão de modelo/privacidade | alto |
| P0 | Homologação humana final pendente | impede afirmar voz escolhida/qualidade/identidade | executar roteiro de `docs/HUMAN_VALIDATION.md` com titular e referências autorizadas | titular, áudio autorizado | médio |
| P1 | Configuração exportada não inclui dependências/pesos nem pacote portátil | reprodução em outra máquina é frágil | manifesto lockado de versões, pesos e referências, sem embutir dados proibidos | licenças e armazenamento | médio |
| P1 | Sampling avançado (temperature/CFG/top-p/min-p/repetition) não é exposto nem confirmado na variante integrada | controle/reprodutibilidade limitada | documentar por motor ou conectar somente campos suportados | adapters/versões | médio |
| P1 | API/UI têm controles assimétricos: seed e tau essencialmente API; gain/dinâmica não existem | operador não reproduz todos os experimentos pela UI | alinhar formulário ao contrato efetivo | decisão UX | baixo |
| P1 | Treinamento é smoke/export e sem hiperparâmetros completos | não permite personalização homologável | definir escopo de treino e critérios de qualidade antes de ampliar | corpus, recursos, avaliação humana | alto |
| P2 | Não há CRUD de referência (editar metadados, revogar, remover) | manutenção e governança manual | adicionar operações auditáveis sem sobrescrever WAV | política de retenção | médio |
| P2 | Segmentação/ASR exigem revisão e operação manual | custo operacional e risco de transcript incorreto | melhorar fila/revisão e diff de transcript | UI/ASR | médio |
| P3 | Voice Design/Qwen não está disponível como capacidade estável quando pesos são retirados | exploração futura interrompida | só reativar com espaço, artefatos e validação formal | armazenamento/modelo | alto |

## 8. Roteiro de utilização e homologação humana

1. No Dashboard, confirmar serviço local, modelos instalados e recursos; não preparar/download de modelos nesta auditoria.
2. No Voice Studio, gerar baselines convencionais com texto novo, comparar presets/DSP e guardar WAV/JSON.
3. Importar somente áudio próprio/autorizado pela UI; fornecer categoria, direitos, consentimento e transcrição. Conferir referência registrada e reproduzi-la.
4. No Voice Cloning Lab, executar apenas estratégias mostradas como compatíveis: XTTS/Chatterbox para clonagem direta; TTS→OpenVoice para conversão; comparar referência, base e resultado no mesmo texto.
5. Salvar experimento, exportar JSON/WAV, reiniciar o serviço e recuperar o experimento; verificar que dependências/referência continuam locais.
6. No Training Lab, revisar/segmentar, preparar corpus e consultar estado. As ações de treino são opcionais e experimentais; dataset preparado não é voz homologada.
7. No Comparison Lab, fazer avaliação cega por frase/modelo, registrar score 1–5, notas e marcadores; depois consultar Reports com N, cobertura e distribuição.
8. Bloqueios explícitos: não há perfil multi-referência/portátil; não afirmar identidade vocal final sem escuta do titular; Voice Design e candidatos com pesos retirados não devem ser usados como motores disponíveis; treinamento não deve ser tratado como aprovação.

## 9. Parecer e próximos passos

O laboratório está apto para uma rodada de homologação humana controlada das capacidades existentes, mas não para declarar uma identidade vocal final ou portabilidade de perfil. A decisão recomendada é `TEST_READY` para homologação auditiva restrita, com os bloqueios e limitações acima registrados. Se o titular exigir perfis vocais portáteis, multi-referência ou controles avançados antes de testar, o parecer muda para `ADJUST_BEFORE_TEST`; não há evidência de um bloqueio técnico geral ao uso dos workflows já implementados.

Situação consolidada: WF-01, WF-03, WF-04, WF-05, WF-06, WF-07 técnico e WF-08 `VERIFIED`; WF-02, WF-10 `PARTIAL`; WF-09 `PARTIAL`; Voice Design `BLOCKED/conditional` conforme disponibilidade dos pesos. Homologação humana: `PENDING`.

