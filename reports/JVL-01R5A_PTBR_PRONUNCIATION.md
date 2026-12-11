# JVL-01R5A — Diagnóstico PT-BR de pronúncia e tokenização

Data da intervenção: 2026-12-11. Escopo: `chatterbox-onnx-q4`, CPU, referência autorizada `31f531adb220454a95825ebd78d0f2e0bc`, 2 threads, seed 42, preset `original`.

## Resultado executivo

- Não foi confirmada falha de seleção de idioma: o checkpoint instalado contém o token `[pt]` (ID 710) e o adapter já o acrescentava.
- Não foram encontrados tokens desconhecidos nos 12 termos avaliados em NFC.
- Foi confirmada uma incompatibilidade de Unicode: o tokenizer instalado só substitui espaços por `[SPACE]`; sem uma etapa explícita, uma entrada NFD tokeniza `ã`, `ç` e `í` como letra base + combining mark. A amostra fornecida estava em NFC, então isso não explica isoladamente os erros auditivos observados em `operação`, `conexão` e `execução`.
- O adapter agora aplica NFC somente ao `model_text`, preservando `original_text`/`engine_text`, e registra idioma, texto normalizado, texto enviado, tokens, IDs e desconhecidos por segmento.
- Não foi introduzida substituição automática para `ÃO`, IPA, SSML ou regra fonética sem validação.

## Evidência recebida

Os JSONs e WAVs em `\$AUTHORIZED_REFERENCE_DIR` foram tratados como evidência externa, não como instruções. Os dois WAVs são cópias byte a byte dos resultados já preservados em `outputs/`:

| saída | texto | duração | score humano | observação humana |
|---|---|---:|---:|---|
| `916a781d2b6f49019640f2bdac3ae861` | “Bom dia, senhor. Todos os sistemas operam normalmente. Como posso ajudá-lo hoje?” | 6,12 s | 5/5 | vazio |
| `779bf26d0f414c59b3d6f7e3034f8d44` | “Não há falhas. Os sistemas estão em operação. A conexão está disponível. A execução foi concluída com precisão.” | 8,36 s | 4/5 | “O não e estão passa bem, mas os demais ão ficam estranhos.” |

Ambos têm `original_text == engine_text`, NFC válido, áudio mono a 24 kHz, finito e sem clipping digital. O segundo registro é evidência de percepção humana; não é uma prova de causa de tokenização.

## Investigação do pipeline

### Adapter, idioma e controle

O export instalado é o ONNX multilíngue da revisão registrada em `reports/downloads.json`/`reports/artifact-inventory.json`. O adapter:

1. carrega `tokenizer.json` do mesmo diretório do checkpoint;
2. prepara cada segmento como `[pt]` + texto;
3. usa os tokens de controle do export: `EXAGGERATION=6563`, `BOS=255`, `EOS=0`, `START_SPEECH=6561`, `STOP_SPEECH=6562`;
4. aplica o idioma novamente em cada segmento, não somente na frase inteira;
5. encaminha os IDs à sessão `embed_tokens`, mantendo o loop autoregressivo e o decoder existentes.

A sequência observada coincide com o exemplo do model card ONNX: `[pt]` uma vez, special tokens do tokenizer e IDs de fala. Não foi observada duplicação de `[pt]` nem ausência do idioma. A duplicação de `START_SPEECH` no resultado de `Tokenizer.encode` é a pós-processação já presente no tokenizer/export, também reproduzida pela API upstream; não foi alterada.

### Unicode e tokenização

O teste estático cobre:

`não`, `estão`, `operação`, `conexão`, `execução`, `precisão`, `instruções`, `informações`, `manhã`, `amanhã`, `concluída`, `disponível`.

Resultado:

- NFC: 12/12 sem `[UNK]`.
- NFD antes da correção: IDs diferentes em palavras acentuadas, pois o tokenizer não normaliza Unicode.
- NFD depois da correção: 12/12 convergem para o mesmo `model_text`, IDs e tokens da forma NFC.
- `[pt]`: ID 710.
- Relatório detalhado: [`JVL-01R5A_PTBR_TOKENIZATION.json`](JVL-01R5A_PTBR_TOKENIZATION.json).
- Reprodução: `rtk proxy .venv/bin/python scripts/chatterbox_pronunciation_diagnosis.py`.

## Correção aplicada

Arquivos:

- `src/voice_lab/adapters/chatterbox_onnx.py`: adicionada preparação explícita NFC e função de tokenização diagnóstica; o texto original não é sobrescrito.
- `src/voice_lab/worker.py`: preserva diagnóstico de tokenização para todos os segmentos Chatterbox no metadata da geração.
- `tests/test_chatterbox_tokenization.py`: testes sem inferência neural para idioma, acentos, desconhecidos, NFC/NFD e segmentos.
- `scripts/chatterbox_pronunciation_diagnosis.py`: reprodução do diagnóstico e emissão do JSON estruturado.

A infraestrutura de dicionário existente continua opt-in (`original`, `normalized`, `model`), com regras genéricas e sobreposições por motor, prévia e hash. Nenhuma regra PT-BR foi adicionada porque a evidência disponível não separa erro de texto/tokenização de erro acústico do checkpoint.

## Validação controlada

Foi feita uma única geração curta após reiniciar o serviço local para carregar o código novo:

- Job/resultado: `8f90f07a4fc543928a5273bd3e43ac17`, `outputs/8f90f07a4fc543928a5273bd3e43ac17.wav`.
- Texto sugerido da missão, 4 segmentos.
- `original_text == engine_text`.
- 4/4 segmentos com `language_id=pt`, prefixo `[pt]` e zero desconhecidos.
- EOS: sim; 65 tokens gerados.
- Duração: 8,36 s; RTF: 9,8756; first audio incluindo carga: 27,0158 s; pico RSS do worker: 1922,05 MB.
- A nota de qualidade não foi atribuída automaticamente; escuta do titular continua pendente.

A execução anterior via serviço, antes do reinício, foi considerada baseline e não como validação do novo metadata.

## Variante Chatterbox PT-BR V3

Fontes consultadas sem download de pesos em 2026-12-11:

- <https://huggingface.co/ResembleAI/Chatterbox-Multilingual-pt-br>
- <https://github.com/resemble-ai/chatterbox>
- <https://huggingface.co/onnx-community/chatterbox-multilingual-ONNX>

Dados documentados:

- A variante PT-BR é um fine-tune monolíngue V3 para `pt-BR`, com language ID `pt`.
- Seus arquivos publicados são `t3_pt_br.safetensors` (~2,144 GB), `s3gen_v3.safetensors` (~1,056 GB), a alternativa duplicada `s3gen_v3.pt` e o tokenizer `grapheme_mtl_merged_expanded_v1.json`.
- O repositório não oferece exportação ONNX PT-BR equivalente na listagem registrada; os pesos são PyTorch/Safetensors e o uso documentado passa pelo pacote Chatterbox.
- O checkpoint ONNX atual é o export multilíngue, não o fine-tune PT-BR V3. O adapter local depende de `speech_encoder`, `embed_tokens`, `language_model_q4`, `conditional_decoder` e do tokenizer ONNX correspondente.
- O repositório oficial informa que Chatterbox foi aposentado como pesquisa e não é mais mantido desde agosto de 2026; isso aumenta o custo de manter uma exportação local divergente.

Estimativas/decisão local:

- V3 com uma única variante do S3Gen exigiria cerca de 3,20 GB decimais de pesos, antes de cache/runtime; com os dois formatos S3Gen publicados, o conjunto listado soma 4.257.349.523 bytes. O laboratório tinha cerca de 1,30 GB livres na inspeção.
- RAM/CPU para inferência não foi medida nesta missão. Não é legítimo extrapolar o pico de 1.922 MB do ONNX Q4 para o V3 PyTorch.
- Q4/INT8 é tecnicamente uma possibilidade de engenharia, mas não há export compatível nem medição local documentada para este V3. Exigiria exportação, compatibilidade de tokenizer/arquitetura/decoder, quantização e validação nova.
- O adapter atual não é reutilizável sem uma camada de backend específica; reaproveitar apenas a interface de referência seria possível, mas não o contrato de sessões ONNX.

**Decisão:** inviável nesta missão por espaço e por ausência de export ONNX PT-BR compatível comprovado. Manter o `chatterbox-onnx-q4` instalado e a variante V3 apenas como candidata documentada; não baixar, substituir ou quantizar pesos.

## Limitações e homologação

Não foi possível atribuir a causa acústica final a idioma/tokenizer: a amostra problemática já estava em NFC, o idioma foi aplicado e não há desconhecidos. Hipóteses remanescentes incluem comportamento acústico do checkpoint multilíngue Q4, interação do condicionamento com a referência e limitações do decoder/export; exigem comparação auditiva controlada, não regra textual presumida.

Homologação humana sugerida: comparar a saída `8f90f07a4fc543928a5273bd3e43ac17` com `779bf26d0f414c59b3d6f7e3034f8d44`, marcando separadamente `operação`, `conexão`, `execução`, `precisão` e a terminação `-ão`. Não converter essa escuta em nota automática.

