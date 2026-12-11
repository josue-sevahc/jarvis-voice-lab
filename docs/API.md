# Local voice service contract

Base URL `http://127.0.0.1:8765`. JSON requests, no cloud credentials. Same-origin Host/Origin checks, no public bind, no wildcard CORS. This is a local development service, not a multi-user deployment.

| Endpoint | Implemented behavior |
|---|---|
| GET /health, /hardware | Live worker/resources and persisted hardware preflight |
| GET /models, /voices, /capabilities | Installed configurations, provenance, voices, explicit capability limits |
| POST /models/{id}/prepare | Enqueue deterministic download from catalog; disk and checksum guards |
| POST /models/{id}/load, /unload | Enqueue worker lifecycle operation; one engine globally |
| POST /synthesize | Enqueue text/model/voice/threads/speed/preset/custom/segment/pause_ms/reference |
| POST /batch | Enqueue 1–50 synthesis objects, sequentially |
| POST /convert | Enqueue OpenVoice source outputs WAV + authorized reference + tau/threads |
| POST /benchmark | Enqueue 15-phrase corpus, repeats/threads/voice/reference; optional limit for smoke |
| GET /jobs, /jobs/{id} | Persistent job state and result/error, progress |
| POST /jobs/{id}/cancel | Cancel queued job or terminate only its active worker group |
| GET /jobs/{id}/chunks | Completed native sentence chunks, available before final output; no DSP |
| GET /results, /reports | Audio experiment metadata and structured benchmark/ASR/ranking reports |
| GET /files/{relative-path} | WAV/JSON/CSV only from outputs, references or reports/raw; range playback supported |
| GET/POST /presets/{name} | GET /presets lists; POST validates and saves JSON config; browser exports preset JSON |
| GET/POST /references | Multipart upload: file, rights, consent, transcript; max 40 MB, 1–120 s, ≤8 channels |
| POST /datasets/prepare | Authorized reference paths + transcripts + safe dataset name |
| GET /datasets, /training-state | Prepared corpora, actual training/export state and bounded log tails |
| GET /ratings; POST /ratings/{result-id} | Human score 1–5, favorites, finalists, optional notes |

Synthesis JSON example:

```json
{"text":"Todos os sistemas estão operacionais.","model_id":"piper-cadu","voice":"cadu","threads":2,"speed":1.0,"preset":"original","segment":true,"pause_ms":120}
```

Synthesis/benchmark/convert/model preparation return HTTP 202 `{ "id": "...", "status": "queued" }`. Poll GET /jobs/id until `complete`, `failed`, `cancelled` or `interrupted`. A completed synthesis includes `path`, `raw_path`, `chunks`, duration/sample rate, synthesis/DSP/total times, RTF, first native file-ready latency, cold/load status and worker RSS. Retrieve binary WAV with GET /files/path. This keeps API transport timing distinct from first-file-ready synthesis timing. The included Python/Rust clients demonstrate the complete submit → poll → WAV workflow.

Reference paths are restricted to imported references with a valid consent/integrity manifest. Conversion input is restricted to outputs. API does not accept arbitrary external input paths. Unknown models, traversal, unsupported DSP keys, invalid threads/speed, missing permissions and full queues return clear failures. A worker crash unloads the model; the next job can create a fresh worker.

Benchmarks persist their own rows JSON/CSV and summary, with sample counts and p95. No prerecorded audio cache is used for inference timing. ONNX/Kokoro cache is the loaded model; OpenVoice conditioning cache is measured separately. Energy remains unmeasured when no usable sensor exists.


## JVL-01R1

- `GET /results`: índice derivado com `phrase_id`, texto original/enviado, backend, precisão, variante, tipo, referência e anomalias. IDs/WAVs originais preservados. Legados sem referência registrada são sinalizados, nunca inventados.
- `GET /phrases`: 15 textos do corpus e IDs estáveis por NFC/espaços. Mudança de pontuação/palavras cria outro ID; texto fonético usa o original para agrupamento.
- `POST /ratings/{id}`: atualização parcial de `score` (1–5), `notes`, `markers`, `favorite`, `finalist`; ausência de score não cria nota. Flock, substituição atômica, cópia anterior privada. `GET /evaluation-markers` lista os marcadores aceitos.
- `GET /export/evaluations?format=json|csv`: todas as amostras com avaliação, observações, marcadores e linhagem; apenas local. `GET /human-reports` apresenta cobertura, N, distribuição e rankings separados.
- `GET|POST /pronunciation`: dicionário `generic` e sobreposições `models`; `POST /pronunciation/preview` recebe text/mode/model_id. `/synthesize` aceita `pronunciation_mode` original/normalized/model e seed. Metadados retêm original_text/engine_text e hash do dicionário aplicado.
- `POST /convert`: source, reference, threads, tau; valida origem e autorização, mantém source_id/source_model_id/reference_sha256 e texto original. Cancelamento fecha o worker próprio.
- `POST /design`: text≤600, style formal/assistant, device CPU/Vulkan0 validado e description opcional≤1000. Processo CLI limitado, EOS obrigatório, latência inclui carga. Não clona referência nem simula worker persistente.
- `POST /experiments`: name e result_ids; configuração privada reproduzível, sem copiar notas automaticamente para novas gerações.
- `POST /references/segment`: reference/start/end/text/normalize; cria derivado autorizado, não edita o WAV original.
- `POST /references/transcribe`: job ASR offline, retorna proposta e timestamps para revisão, não sobrescreve transcrição humana.
- `POST /training/run`: action smoke/resume/export/variants, dataset validado e steps4–8; comandos fixos, subprocesso limitado, logs, guarda de recursos e cancelamento. Resume é warm-start de pesos, não restauro do otimizador.

Os testes de navegador sobem serviço separado em127.0.0.1:8766 com avaliação em `.private/browser-r1/ratings.json`; o serviço do titular segue em8765. Não execute avaliações automatizadas na persistência real.


## JVL-01R2 — importação corrigida

`POST /references` recebe multipart: `file`, `source_kind`, `rights`, `consent` e `transcript`.
`source_kind`: `own_voice` (detalhes opcionais), `third_party` (titular/registro da autorização), `licensed` (origem/licença que autoriza o uso), `synthetic` (gerador/origem/direitos). Para as três últimas, `rights` é obrigatório. Consentimento explícito permanece obrigatório para todas. Não é uma verificação automática da licença declarada.
FormData envia `consent=true|false`; strings falsas nunca concedem autorização. Campos são normalizados em NFC e espaços. O cliente antigo continua aceito: `rights=Própria` identifica voz própria; outras descrições legadas exigem ao menos oito caracteres (erro específico agora comunicado). Novos formulários usam as categorias.

Erros 400 retornam `detail` e `errors` por campo (`file`, `source_kind`, `rights`, `consent`), em PT-BR. Arquivo excedendo o limite HTTP retorna 413 com erro de `file`. A interface mostra cada erro ao lado do controle correspondente.
MP3 é detectado pelo conteúdo, mesmo no arquivo temporário `.wav`. A versão instalada libsndfile 1.2.2 importa MP3/WAV/FLAC/OGG/AIFF/AU/CAF e outros contêineres autodescritivos testados. RAW sem metadados e SD2 sem resource fork não são uploads autônomos compatíveis. Áudio: 1–120 s, ≤40 MB, ≤8 canais, finito e não silencioso; saída mono PCM16 WAV. Registro inclui categoria, direitos, consentimento booleano, formato de entrada, transcrição e SHA-256. Segmentos herdam a categoria.

`GET /experiments` permite recuperação pelo Voice Cloning Lab após reinício. Configuração JSON e WAVs individuais podem ser exportados. `POST /convert` aceita também `seed` (padrão 42); novas saídas registram threads, tau e seed.
