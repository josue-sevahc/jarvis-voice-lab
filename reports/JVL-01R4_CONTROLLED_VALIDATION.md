# JVL-01R4 — Controlled Voice Cloning & Human Validation

Data: 2026-12-11 · estado: `HUMAN_VALIDATION_READY`

## Baseline e recursos reutilizados

Baseline JVL-01R3/R2 preservada. Foram reutilizados Comparison Lab, fila local, manifests, referências, presets, avaliações e modelos já instalados. Não houve download, treinamento, benchmark massivo ou sobrescrita de avaliação/WAV anterior. A matriz operacional tem 25 linhas: 14 `UI_AVAILABLE`, 3 `API_ONLY`, 4 `INTERNAL`, 2 `UNSUPPORTED` e 2 `SUPPORTED_NOT_EXPOSED/UNVERIFIED`. `tau` está disponível na interface do Cloning Lab para OpenVoice e na API; não é parâmetro de XTTS/Chatterbox.

Avaliações históricas do titular permanecem inalteradas: 53/53 preservadas. Melhores grupos históricos: Piper Cadu original (5,00; N=2), Piper Cadu natural (5,00; N=1), Kokoro native pm_santa (5,00; N=1), Piper Faber original (4,50; N=2). OpenVoice histórico teve média 2,93 (N=15) e Chatterbox histórico 1,00 (N=1), com cobertura desigual. Marcadores existentes incluem `Repetição indevida`, ruído, robotização, pronúncia e artefatos; nenhuma extensão foi necessária.

## Referência autorizada

Referência primária: `references/31f531adb220454a95825ebd78f0e2bc.wav`, manifest correspondente, SHA-256 `c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9`, própria (`source_kind=own_voice`), consentimento explícito, 30,8506 s, mono 44,1 kHz, RMS 0,0622, clipping 0. Nenhuma referência de terceiro foi presumida.

## Primeira bateria executada

Texto comum: “Sistemas operacionais disponíveis. Todas as conexões estão estáveis. Estou pronto para executar suas instruções.” Configuração: seed 42, 2 threads, speed 1,0, segmentação ativada, pausa 120 ms, preset `original`, CPU, offline.

| Estratégia | Resultado | Áudio | RTF | Pico worker | Estado |
|---|---|---:|---:|---:|---|
| Baseline Piper Cadu | `31be707305b9424fa5a8180b8373ffe6` | 8,669 s | 0,0718 | 219,6 MB | concluído |
| XTTS V2 CPU + referência | `340b2416955d45c99f6811c5f7c81aa0` | 12,763 s | 2,9180 | 2525,0 MB | concluído |
| Chatterbox ONNX Q4 + referência | `ec8262bc04fa4b89bffc817c05a642d5` | 8,240 s | 8,4128 | 1910,4 MB | concluído |
| Piper Cadu → OpenVoice V2 (`tau=0,3`) | `9cce2496cadc4af7b5ec8d2ba588a638` | 8,661 s | 0,5475 | 905,4 MB | concluído |

WAVs e JSONs estão em `outputs/<id>.wav` e `outputs/<id>.json`. Todos registram texto, referência, seed, threads, segmentação, pausa e métricas. OpenVoice registra o checkpoint `9652c27e92b6b2a91632590ac9962ef7ae2b712e5c5b7f4c34ec55ee2b37ab9e`. Não houve anomalia automática nem clipping significativo. RTF é medida técnica, não julgamento de naturalidade ou similaridade.

## Homologação na interface

1. Inicie com `rtk proxy .venv/bin/python scripts/studio.py start` e abra `http://127.0.0.1:8765`.
2. Abra **Comparison Lab**, filtre pelo texto ou pelos quatro IDs e reproduza referência, baseline e candidatos.
3. Use avaliação cega por frase. Registre score 1–5, observações e marcadores, especialmente `Repetição indevida`, `Pronúncia PT-BR`, `Robotização`, `Ruído` e `Artefatos sonoros`.
4. Não atribua score a partir de RTF, ASR ou clipping. Pesos propostos: similaridade 30%, naturalidade 25%, estabilidade 20%, pronúncia 10%, desempenho 10%, reprodutibilidade 5%.
5. Marque favoritos/finalistas somente após escuta do titular. A segunda bateria fica condicionada a até dois finalistas e não foi executada.

## Segunda bateria, alterações e decisão

Após a seleção humana, executar até dois finalistas com comando curto, pronúncia técnica/multilíngue, resposta conversacional e texto original de 100–150 palavras; comparar também a segunda referência sintética autorizada, se desejado.

Alterações funcionais: nenhuma. Alteração documental: este relatório e o checkpoint. Avaliações 53/53 preservadas. O estado é `HUMAN_VALIDATION_READY`: a sessão funciona, mas a homologação continua dependente da escuta do titular. Próxima decisão: selecionar até dois finalistas; só então executar a bateria complementar.
