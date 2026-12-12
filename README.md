# JARVIS Voice Lab

Recovery and continuity: see `docs/RECOVERY.md`, `docs/CHECKPOINT.md`, and `reports/JVL-01R6_REPRODUCIBILITY_RECOVERY.md`. Run `./scripts/doctor.sh` before resuming experiments; private audio, models and evaluations are never published.

Laboratório independente, offline após preparação, com Studio local, Piper/Sherpa/Kokoro, DSP, comparação A/B, referências autorizadas, benchmarks e experimentos de conversão/clonagem/treinamento. O projeto JARVIS irmão não é modificado. Ranking técnico provisório: ouvir e homologar antes de adoção.

Workspace: `\$PROJECT_ROOT`.

```bash
cd \$PROJECT_ROOT
rtk proxy .venv/bin/python scripts/studio.py start
rtk proxy xdg-open http://127.0.0.1:8765
```

O servidor escuta somente `127.0.0.1:8765`. Studio: Dashboard, Model Manager, Voice Studio, Comparison Lab, Voice Cloning Lab, Training Lab, Reports. Preparar baixa modelos do catálogo; carregar/descarregar controla o worker. Síntese individual e lote geram WAV reais. Modo cego, notas, favoritos e finalistas são persistidos. Não há fallback de nuvem. A fila é limitada e o cancelamento encerra apenas processos do laboratório.

```bash
# Nova síntese dinâmica; o comando informa o caminho do WAV e as métricas.
rtk proxy .venv/bin/voice-lab synthesize 'Às suas ordens, senhor. Todos os sistemas estão operacionais.' --model piper-cadu --threads 2 --preset original

# Ouvir um WAV informado pelo comando anterior ou pela interface.
rtk proxy ffplay -nodisp -autoexit /caminho/absoluto/do/arquivo.wav

# Importar áudio próprio ou licenciado. Substituir pelo arquivo autorizado real.
rtk proxy .venv/bin/voice-lab import-reference /caminho/voz-autorizada.wav --rights 'Autorização do titular para clonagem e conversão neste laboratório' --consent --transcript 'Transcrição exata da referência.'

# Benchmark principal: 15 frases × 3 repetições, mais uma chamada fria.
# Descarregue o motor da interface antes de executar o CLI independente.
rtk proxy .venv/bin/voice-lab benchmark --model piper-cadu --threads 2 --repetitions 3
rtk proxy .venv/bin/voice-lab results

# Preparação de modelo conhecido (uma vez); inferência posterior não usa rede.
rtk proxy .venv/bin/voice-lab prepare piper-cadu

# Encerrar somente o serviço deste laboratório.
rtk proxy .venv/bin/python scripts/studio.py stop
```

O lock informa claramente se outro processo do laboratório já está usando um motor. No Studio, aguarde/cancele o job e clique Descarregar. Nunca encerre processos de outros projetos para liberar recursos.

Reprodução e validação:

```bash
rtk proxy .venv/bin/voice-lab preflight
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/ui_check.py
rtk proxy .venv/bin/python scripts/offline_check.py
rtk proxy .venv/bin/python scripts/runtime_comparison.py
rtk proxy .venv/bin/python scripts/finalist_experiments.py
rtk proxy .venv/bin/python integrations/client.py
rtk proxy bash -c 'CARGO_MANIFEST_DIR="$PWD" rustc --edition 2021 integrations/client.rs -o outputs/integration-rust-client'
rtk proxy outputs/integration-rust-client
```

Os dois clientes requerem Studio iniciado e motor liberado. Exemplo Rust independente de Tauri, sem dependências de Cargo ou escrita no JARVIS. API interativa: http://127.0.0.1:8765/docs. Contrato e limites em `docs/API.md`.

Treinamento e modelos experimentais:

```bash
rtk proxy .venv/bin/python scripts/train_piper.py prepare
rtk proxy .venv/bin/python scripts/bounded.py --seconds 360 -- .venv/bin/python scripts/train_piper.py train --compact
rtk proxy .venv/bin/python scripts/export_training.py
rtk proxy .venv/bin/python scripts/experimental_smokes.py openvoice
rtk proxy .venv/bin/python scripts/experimental_smokes.py chatterbox
rtk proxy .venv/bin/python scripts/prepare_extras.py retired-qwen
rtk proxy .venv/bin/python scripts/experimental_smokes.py qwen
```

Confira o relatório antes de repetir um experimento. Um comando disponível não significa execução bem-sucedida; os estados reais estão nos relatórios. O treinamento de poucas etapas valida gradientes/checkpoint/exportação, sem qualidade final. Recursos ainda não homologados são identificados na interface.

Artefatos: `outputs/` WAV e metadados por execução; `reports/raw/<benchmark>/rows.json`, `rows.csv`, `summary.json`; `reports/` resultados consolidados; `reports/logs/` logs limitados por experimento; `references/` áudio e autorização; `datasets/` corpus preparado. Consulte `reports/CHECKPOINT.md` para retomada e `reports/FINAL_REPORT_R1.md` para a conclusão efetiva.

Setup reproduzível utiliza ambiente local e `requirements.lock`; não instalar globalmente. Dependências de CPU PyTorch vêm de https://download.pytorch.org/whl/cpu. Repositórios externos ficam ignorados em `external/` e as revisões usadas constam nos relatórios. Modelos, datasets e áudios não são versionados nem redistribuídos.


Acompanhamento da missão: Dashboard exibe `reports/progress.json`; o percentual representa entregas técnicas avaliadas, não tempo restante nem aprovação da voz. Matriz: `reports/COMPARISON.md`, JSON e CSV. Homologação: `docs/HUMAN_VALIDATION.md`. Os pesos retirados (áudios sempre preservados) para economizar espaço são discriminados em `reports/retired-artifacts.json`; o Model Manager continua oferecendo preparação dos artefatos de síntese conhecidos.

Experimentos adicionais, somente após consultar os checkpoints e liberar o motor:

```bash
# Fish 1.5 autorizado; pesos diferentes do atual S2-Pro, licença restritiva.
rtk proxy .venv/bin/python scripts/prepare_extras.py fish
rtk proxy .venv/bin/python scripts/bounded.py --seconds 300 -- .venv/bin/python scripts/fish_smoke.py

# Voice Design: CPU e Vulkan geraram WAV completo com EOS confirmado na R1.
# Estes comandos reproduzem a investigação; não representam áudio homologado.
rtk proxy .venv/bin/python scripts/prepare_extras.py voice-design
rtk proxy .venv/bin/python scripts/bounded.py --seconds 260 -- .venv/bin/python scripts/voice_design.py --device CPU
rtk proxy .venv/bin/python scripts/bounded.py --seconds 260 -- .venv/bin/python scripts/voice_design.py --device Vulkan0
```

Os binários Qwen e bibliotecas GGML ficam em `external/qwentts.cpp/build-vulkan`. Shaders/compute não foram alterados; o ajuste de incorporação de constantes evita a compilação C++ de uma tabela enorme. A variante `qwen-tts-context1024` modifica apenas a capacidade do cache de contexto. Fontes/patches reproduzíveis em `scripts/build_qwen.py`, `embed_shader.py`, `patch_shader_rule.py`, `build_qwen_small_context.py`; origem/revisões e hashes nos relatórios. Não reinstale o SDK no sistema. SDK usado foi extraído localmente de pacotes apt, sem sudo.

Para recriar dependências Python em novo checkout, use `rtk proxy bash scripts/bootstrap.sh`, verificando antes RAM/disco. O lock inclui extras experimentais; não é necessário reinstalar o ambiente já validado desta máquina. Checkouts externos e pesos ignorados são preparados separadamente pelas fontes/revisões persistidas. A extensão de alinhamento do treinamento é compilada com `rtk proxy .venv/bin/python scripts/setup_training.py`.


XTTS-v2: consulte o estado atualizado em `reports/xtts-feasibility.json`, `reports/xtts.json` ou `reports/xtts-failure.json`. A R1 reavaliou a viabilidade após aumento real de RAM e retenção serial de pesos. Não repita o download se os arquivos válidos já estiverem presentes.

## Fluxos R1

O Comparison Lab agrupa por IDs estáveis da frase, separando configurações e preservando todas as repetições. Observações e marcadores complementam a pontuação original. Exportações locais: `/export/evaluations?format=json` ou `csv`; nunca versionar esses dados privados. Backup inicial e histórico em `.private/`. Testes utilizam armazenamento de avaliações isolado.

No Voice Cloning Lab importe/escute referência autorizada, selecione TTS+OpenVoice, conversão existente, Chatterbox, DSP, treinamento experimental ou Voice Design. Salve a configuração reproduzível após a geração. As referências não são intercambiáveis entre técnicas: apenas os motores marcados como clonagem condicionam TTS; DSP e vozes predefinidas não usam referência. Qwen/Fish/XTTS adicionais têm scripts e evidências próprios; candidatos pesados podem ser retirados para disco e restaurados por origem/hash registrado.

```bash
rtk proxy .venv/bin/voice-lab synthesize 'Python e PostgreSQL no JARVIS.' --model piper-cadu --pronunciation-mode normalized
rtk proxy .venv/bin/voice-lab convert outputs/ID-DA-AMOSTRA.wav --reference references/ID-DA-REFERENCIA.wav --threads 2
rtk proxy .venv/bin/voice-lab design 'Às suas ordens, senhor.' --style formal --device CPU
rtk proxy .venv/bin/python scripts/preservation_audit.py
rtk proxy .venv/bin/python scripts/ui_r1_check.py
```

Treinamento: Training Lab oferece revisão de transcrição, proposta ASR local, segmento derivado com normalização opcional, preparação não destrutiva de corpus e ações fixas limitadas. Não há executor arbitrário. O botão Retomar faz **warm-start de pesos**, reiniciando otimizador e contador; não é retomada exata do estado de treino. Guardas de RAM/disco podem bloquear novas execuções, sem invalidar checkpoint/exportação/inferência já concluídos. Nenhum smoke é voz pronta.


R1: XTTS-v2 está no catálogo e no Voice Cloning Lab como TTS condicionado por referência, CPU, com guarda de RAM4800MiB e pesos CPML. Escolha a estratégia de TTS condicionado e depois o motor XTTS. OpenVoice e Chatterbox permanecem instalados. O Voice Design gerou WAVs reais em CPU/Vulkan, porém seus pesos foram retirados ao final para priorizar clonagem e treinamento sem esgotar o disco; a opção fica desabilitada até preparação conhecida. Seus áudios permanecem no Comparison Lab.
