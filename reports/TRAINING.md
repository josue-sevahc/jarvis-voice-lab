# Treinamento experimental Piper

Pipeline executado: dez frases sintéticas de Kokoro Alex com autorização/proveniência → PCM mono22.050Hz e metadata.csv → fonemização e cache upstream Piper → VITS compacto, batch1, CPU2 → duas batches com atualizações G/D reais (global_step4) → checkpoint Lightning → exportador ONNX oficial → inferência Piper real e WAV finito/não vazio.

Configuração efetiva e perdas: `reports/piper-training.json`. Checkpoint: `outputs/piper-training/smoke.ckpt`. Exportação e SHA: `reports/piper-export.json`; ONNX `outputs/piper-training/pt_BR-lab-smoke.onnx`. O exportador upstream é usado sem alteração no grafo de inferência. Cython monotonic alignment foi compilado no checkout autorizado. O caminho de módulos externos tem precedência sobre o pacote train incompleto do wheel.

A configuração medium com discriminadores completos não coube no orçamento de RAM compartilhada disponível durante as tentativas. O smoke usa hidden/inter96, filter384, quatro camadas, decoder128; o discriminador de escala recebe gradientes e os cinco de período ficam congelados e são ignorados no forward. Todas as chaves do checkpoint são preservadas, permitindo exportação pelo carregador oficial. Esse ajuste altera o experimento de treinamento, não os modelos Piper comerciais comparados.

Não é fine-tuning, nem voz customizada pronta. O dataset de demonstração é pequeno, sintético e não substitui um corpus de horas com autorização, cobertura fonética, segmentação e revisão humanas. O áudio exportado não é usado no ranking/ASR: pode ser ruído e saturar. O teste prova gradientes, checkpoint, exportação e compatibilidade de inferência.

```bash
rtk proxy .venv/bin/python scripts/train_piper.py prepare
rtk proxy .venv/bin/python scripts/bounded.py --seconds 300 -- .venv/bin/python scripts/train_piper.py train --compact
rtk proxy .venv/bin/python scripts/export_training.py
```

Com RAM livre≥3.2GiB, retirar `--compact` testa a arquitetura medium padrão (não representa autorização para treinamento de grande escala fora dos limites do laboratório). Todas as execuções possuem watchdog, piso de RAM e limite de disco. O Training Lab prepara dados e mostra resultado/export/logs; o treinamento controlado é lançado pelo script, sem botão genérico que execute comandos arbitrários do navegador.

Estimativa: as duas batches compactas levam o tempo medido no JSON, além de imports e inicialização registrados no log bounded. Não extrapolar diretamente para convergência. Treino de voz utilizável exige corpus substancial e tipicamente muitas épocas; o próprio upstream alerta para pelo menos cerca de150 passagens de vocoder. Em CPU compartilhada, medir100batches reais do dataset final antes de estimar horas/dias e qualidade. GPU alugada/gratuita só será uma opção posterior, sem serviços pagos iniciados nesta missão. Ajustar licença, corpus e objetivo antes de fine-tuning.


## Evolução R1 validada

O Training Lab permite selecionar dataset preparado, revisar a transcrição, obter proposta ASR local, criar segmento derivado com normalização opcional e preparar manifest sem sobrescrever corpus existente. As ações fixas aceitam4ou8passos manuais, batch1 e CPU2threads; não há executor arbitrário. Pelo menos4clips validados são exigidos para o smoke.

`reports/training-r1-validation.json` registra execução real pelo endpoint controlado: warm-start dos pesos anteriores,4novos passos, novo checkpoint, ONNX revisado e inferências Piper/INT8/Sherpa. O teste verificou hashes de todos os checkpoints, ONNXs e configurações originais. Os pesos revisados ficam em novos arquivos; catálogo de modelos pessoais em `.private/trained-models.json`, nunca no Git.

A retomada é **weights-only warm-start**: reinicia otimizador e contador, portanto não é retomada exata de Lightning. Não há convergência ou qualidade vocal demonstrada. Uma quantidade pequena de passos serve para validar execução e exportabilidade; os modelos continuam marcados quality_ready:false e fora da síntese normal e dos rankings de voz.

Comandos (consulte os checkpoints antes de repetir):

```bash
rtk proxy .venv/bin/python scripts/train_piper.py train --compact --resume --dataset synthetic-kokoro --steps 4
rtk proxy .venv/bin/python scripts/export_training.py --dataset synthetic-kokoro
rtk proxy .venv/bin/python scripts/quantize_training.py --dataset synthetic-kokoro
```

O exportador reaproveita exportação válida com SHA compatível. Novos checkpoints têm configuração/ONNX versionados, mantendo os anteriores. Variantes preservam tokens próprios por revisão. Faltas de RAM/disco retornam erro explícito no job; cancelamento termina apenas a árvore do experimento.
