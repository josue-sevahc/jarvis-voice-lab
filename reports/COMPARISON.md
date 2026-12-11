# Matriz computacional provisória

Medidas de inferência dinâmica local. Aprovação auditiva final pendente; pontuações humanas reais em relatórios privados separados. Não há cache de áudio. Primeiro bloco é WAV nativo pronto em disco, não latência até o alto-falante. RTF aquecido exclui load e DSP; OpenVoice mede apenas conversão, com TTS base excluído e fonte explicitamente reaproveitada para isolar esse custo. RSS amostrado do worker e filhos; o supervisor aparece nas métricas mais recentes, separadamente. Host compartilhado, com carga e memória variáveis.

| Motor / voz | Threads | N quente | RTF mediana / p95 | p95 bloco s | Pico worker MiB | WER ASR | Classe provisória |
|---|---:|---:|---:|---:|---:|---:|---|
| piper-cadu / default | 6 | 150 | 0.0335 / 0.0418 | 0.201 | 427 | 0.203 (n=18) | DAILY_CANDIDATE |
| piper-cadu / default | 4 | 45 | 0.0368 / 0.0415 | 0.227 | 391 | 0.203 (n=18) | DAILY_CANDIDATE |
| piper-cadu / default | 2 | 45 | 0.0538 / 0.0646 | 0.330 | 355 | 0.203 (n=18) | DAILY_CANDIDATE |
| piper-faber / default | 2 | 45 | 0.0559 / 0.0670 | 0.291 | 309 | 0.250 (n=15) | DAILY_CANDIDATE |
| piper-jeff / default | 2 | 45 | 0.0563 / 0.0639 | 0.308 | 305 | 0.372 (n=15) | DAILY_CANDIDATE |
| piper-cadu-int8 / default | 2 | 45 | 0.0631 / 0.0658 | 0.416 | 363 | 0.279 (n=15) | DAILY_CANDIDATE |
| piper-miro-int8 / default | 2 | 45 | 0.0637 / 0.0682 | 0.380 | 304 | 0.291 (n=15) | DAILY_CANDIDATE |
| piper-jeff-int8 / default | 2 | 45 | 0.0656 / 0.0707 | 0.433 | 312 | 0.378 (n=15) | DAILY_CANDIDATE |
| piper-cadu / default | 1 | 45 | 0.0826 / 0.0906 | 0.502 | 381 | 0.203 (n=18) | DAILY_CANDIDATE |
| sherpa-cadu-fp32 / default | 2 | 45 | 0.0931 / 0.1097 | 0.493 | 408 | 0.192 (n=15) | DAILY_CANDIDATE |
| sherpa-faber-fp32 / default | 2 | 45 | 0.0987 / 0.1281 | 0.407 | 295 | 0.279 (n=15) | DAILY_CANDIDATE |
| sherpa-jeff-fp32 / default | 2 | 45 | 0.1026 / 0.2110 | 0.477 | 334 | 0.384 (n=15) | DAILY_CANDIDATE |
| sherpa-miro / default | 2 | 45 | 0.2545 / 0.2733 | 1.455 | 290 | 0.250 (n=15) | DAILY_CANDIDATE |
| sherpa-cadu / default | 2 | 45 | 0.2995 / 0.3409 | 1.583 | 354 | 0.203 (n=15) | EXPERIMENTAL |
| sherpa-jeff / default | 2 | 45 | 0.3196 / 0.3655 | 1.555 | 302 | 0.378 (n=15) | EXPERIMENTAL |
| kokoro-onnx-fp32 / pm_alex | 2 | 45 | 0.3982 / 0.4089 | 2.305 | 692 | 0.268 (n=17) | EXPERIMENTAL |
| kokoro-onnx-fp32 / pm_santa | 2 | 45 | 0.3988 / 0.4173 | 2.324 | 697 | 0.198 (n=15) | EXPERIMENTAL |
| openvoice-v2 / authorized-reference (conversion only) | 2 | 45 | 0.4640 / 0.6063 | 11.885 | 1352 | 0.000 (n=2) | EXPERIMENTAL |
| kokoro-native / pf_dora | 2 | 45 | 0.5359 / 0.6188 | 3.147 | 1943 | 0.151 (n=15) | EXPERIMENTAL |
| kokoro-native / pm_alex | 2 | 45 | 0.5453 / 0.6632 | 3.468 | 1649 | 0.084 (n=16) | EXPERIMENTAL |
| kokoro-native / pm_santa | 2 | 45 | 0.5454 / 0.5979 | 3.306 | 1743 | 0.180 (n=15) | EXPERIMENTAL |
| kokoro-onnx-int8 / pm_santa | 2 | 45 | 1.1186 / 1.1447 | 6.492 | 494 | 0.215 (n=15) | EXPERIMENTAL |
| kokoro-onnx-int8 / pm_alex | 2 | 45 | 1.1663 / 1.3662 | 7.197 | 509 | 0.128 (n=15) | EXPERIMENTAL |
| sherpa-kokoro / pm_santa | 2 | 45 | 1.2595 / 1.3853 | 7.361 | 521 | 0.145 (n=15) | EXPERIMENTAL |
| sherpa-kokoro / pf_dora | 2 | 45 | 1.2615 / 1.3786 | 7.117 | 515 | 0.122 (n=15) | EXPERIMENTAL |
| sherpa-kokoro / pm_alex | 2 | 45 | 1.2631 / 1.3760 | 7.185 | 516 | 0.145 (n=15) | EXPERIMENTAL |
| chatterbox-onnx-q4 / default | 2 | 45 | 4.1732 / 6.3381 | 22.905 | 2127 | 0.258 (n=17) | OFFLINE_BATCH |

A tabela seleciona a bateria de maior N por modelo/voz/threads; o total abaixo inclui outras baterias completas da mesma configuração. WER usa Whisper base INT8 em CPU, uma transcrição por modelo/voz/texto. Normaliza caixa e pontuação, não números por extenso. Erros do reconhecedor podem inflar o resultado; não mede naturalidade ou identidade. Falhas e tentativas interrompidas permanecem em reports/raw e logs, não somadas a execuções bem-sucedidas.

Total de amostras aquecidas bem-sucedidas nas execuções completas: 1365. Consulte JSON/CSV por execução para dados frios, dispersão, CPU, swap e versão.
