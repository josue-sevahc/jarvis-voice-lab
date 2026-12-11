# Decisions

- D01: independent local worker/API; no edits or runtime integration with sibling JARVIS. CPU baseline and host-local interface.
- D02: Sherpa 1.13.8 pinned after 2.0.4 frontend failure. Historical Rust metrics remain separate from Python Sherpa measurements.
- D03: models and audio excluded from Git; downloads record SHA-256, source and whether digest is upstream-pinned or local TOFU.
- D04: preserve WAV native rate, mono PCM16. DSP uses explicit FFmpeg resampling and rubberband formant-preserving pitch/time processing.
- D05: references require explicit consent, rights description and SHA-256 integrity. No extraction or cloning from the aesthetic Fish reference.
- D06: ranking technical and provisional; no inferred human quality score. DAILY requires sustained playback and human validation.
- D07: one persistent engine per runtime; timeout and process termination bound cancellation/crashes. Model cache size is one; audio is never used as inference cache.
- D08: resource guards check current RAM/disk rather than blocking every CPU experiment for lack of dedicated GPU.

- D09: controlled FP32 comparison preserves serialized ONNX graph SHA; only Sherpa metadata and character token table added. Sherpa 1.13.8 rejects multi-scalar legacy diphthong entries; exclude those entries without changing graph weights. Failed attempts remain in raw evidence.
- D10: OpenVoice pinned source forwards an unsupported watermark keyword to its base. Initialize the exact upstream base explicitly, use strict checkpoint compatibility and disable optional watermark download. Six real conversions validate this compatibility shim.
- D11: pre-existing Rust/Sherpa binary aborts `free(): invalid pointer` before samples. No successful current Rust baseline claimed; Python Sherpa and historical native metrics stay distinct. Sibling source/build remain read-only.
- D12: retire only hash-verified downloaded duplicate Qwen Q8 artifacts after its three successful CPU clone smokes, preserving WAV/metrics and re-download source. Reclaim space for alternative Q4 Voice Design/Fish tests. See reports/retired-artifacts.json.
- D13: host memory is shared and varies substantially. Resource guards interrupt experimental training/builds rather than terminating unrelated user applications. One shader/compiler job after a two-job RAM-floor stop; bounded compact training remains an explicit pipeline experiment, never a quality model.
- D14: percentile progress estimates weighted functional deliveries, not time remaining, and excludes later human homologation/integration. Persisted in reports/progress.json and displayed by Studio.


## JVL-01R1 — dados e prioridades

As53pontuações encontradas na retomada são homologação real. Backup inicial imutável em .private/jvl01r1-initial e histórico de produção separado das fixtures. Removida limpeza geral que assumia inexistência de avaliações humanas. Novas observações e marcadores são updates parciais, sem nota default. IDs e WAVs antigos preservados, auditoria SHA individual.

Agrupamento por texto original com NFC/espaços e hash estável; pontuação/palavras diferentes não são fundidas. Normalização fonética é opt-in e tem hash/versionamento, com original/enviado separados. Não deduplicar amostras por voz+texto, pois isso ocultaria referências, variantes e notas. Paginação limita DOM, não a coleção.

Referências sintéticas Alex/Dora autorizadas usadas para verificar influência efetiva em OpenVoice, Chatterbox e XTTS. Similaridade de embedding é proxy com viés, não pontuação humana. Quatro WAVs de teste têm entrada repetida80vezes, concatenação exata e não foram apagados. ASR vazio no longo eSpeak não foi convertido em transcrição inventada.

RAM livre aumentou e contradisse os bloqueios anteriores: VoiceDesign CPU/Vulkan passou; Fish FP32 evitou emulação BF16 lenta; XTTS passou após torchcodec e six locais. Disco exigiu retenção serial. Pesos VoiceDesign/Fish e algumas variantes já medidas foram retirados com origem/SHA/restauração registrados, mantendo todos os WAVs e métricas; XTTS instalado tem prioridade pela missão de clonagem.

Treinamento controlado permite dataset/4–8passos sob allowlist, novo checkpoint por revisão, exportações imutáveis e cadastro privado de modelos. Warm-start é só de pesos, sem retomar otimizador. Treinamento/exportação/INT8/Sherpa foram validados novamente apenas para verificar essa evolução, reaproveitando corpus e checkpoint prévios. Nada foi promovido a qualidade homologada.

Testes de serviço isolam tanto avaliações quanto estados de jobs. Uma execução de suíte sobreposta ao navegador foi rejeitada pela trava neural; execução serial posterior PASS. O indicador de progresso passou a critérios verificáveis, com homologação humana e prontidão para integração separadas.
