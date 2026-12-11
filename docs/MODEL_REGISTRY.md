# Registry de modelos

| ID | Runtime / formato | Artefato instalado | Capacidades | Licença registrada / gate | Origem |
|---|---|---|---|---|---|
| sherpa-cadu | sherpa-vits / ONNX INT8 | sim | tts | See individual model card; redistribution gate | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-cadu-medium-int8.tar.bz2 |
| sherpa-miro | sherpa-vits / ONNX INT8 | sim | tts | CC BY-NC-ND / conversion BY-NC-SA conflict | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-miro-high-int8.tar.bz2 |
| sherpa-jeff | sherpa-vits / ONNX INT8 | sim | tts | See individual model card; redistribution gate | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-jeff-medium-int8.tar.bz2 |
| piper-cadu | piper / ONNX FP32 | sim | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/cadu/medium |
| piper-faber | piper / ONNX FP32 | não; preparar quando houver espaço | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium |
| piper-jeff | piper / ONNX FP32 | sim | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/jeff/medium |
| sherpa-kokoro | sherpa-kokoro / ONNX INT8 | não; preparar quando houver espaço | tts | Apache-2.0 weights; voice/data attribution review | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-int8-multi-lang-v1_0.tar.bz2 |
| kokoro-onnx-fp32 | kokoro-onnx / ONNX FP32 | sim | tts | Apache-2.0 weights; MIT wrapper | https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1 |
| kokoro-onnx-int8 | kokoro-onnx / ONNX INT8 | não; preparar quando houver espaço | tts | Apache-2.0 weights; MIT wrapper | https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1 |
| espeak | espeak / formant | sim | tts | GPL-3.0 | https://github.com/espeak-ng/espeak-ng |
| openvoice-v2 | openvoice / PyTorch FP32 | sim | conversion, conditioning-cache | MIT code and weights; authorized target reference required | https://huggingface.co/myshell-ai/OpenVoiceV2 |
| piper-cadu-int8 | piper / ONNX INT8 | sim | tts | See individual model card; redistribution gate | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-cadu-medium-int8.tar.bz2 |
| piper-miro-int8 | piper / ONNX INT8 | sim | tts | CC BY-NC-ND / conversion BY-NC-SA conflict | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-miro-high-int8.tar.bz2 |
| piper-jeff-int8 | piper / ONNX INT8 | sim | tts | See individual model card; redistribution gate | https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-jeff-medium-int8.tar.bz2 |
| sherpa-cadu-fp32 | sherpa-vits / ONNX FP32; metadata added, graph unchanged | não; preparar quando houver espaço | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/cadu/medium |
| sherpa-faber-fp32 | sherpa-vits / ONNX FP32; metadata added, graph unchanged | não; preparar quando houver espaço | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium |
| sherpa-jeff-fp32 | sherpa-vits / ONNX FP32; metadata added, graph unchanged | não; preparar quando houver espaço | tts | See individual MODEL_CARD | https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/jeff/medium |
| chatterbox-onnx-q4 | chatterbox-onnx / ONNX mixed FP32/Q4 | sim | tts, clone | MIT; target reference authorization required | https://huggingface.co/onnx-community/chatterbox-multilingual-ONNX/resolve/452d3f434aa592098f1eedac9099f33642ab2da5/ |
| kokoro-native | kokoro-native / PyTorch FP32 | não; preparar quando houver espaço | tts | Apache-2.0 weights; individual voice/data attribution review | https://huggingface.co/hexgrad/Kokoro-82M |
| piper-training-smoke | piper / ONNX FP32 | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |
| piper-training-int8 | piper / ONNX INT8 MatMul/Gemm only; experimental trained smoke | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |
| sherpa-training-smoke | sherpa-vits / ONNX FP32 + Sherpa metadata | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |
| xtts-v2-cpu | xtts / PyTorch FP32 CPU | sim | tts, clone | Coqui Public Model License (CPML) weights; code MPL-2.0; authorized reference required | https://huggingface.co/coqui/XTTS-v2/tree/6c2b0d75eae4b7047358e3b6bd9325f857d43f77 |
| piper-training-smoke-33e8774c | piper / ONNX FP32 | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |
| piper-training-smoke-33e8774c-int8 | piper / ONNX INT8 MatMul/Gemm only; experimental trained smoke | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |
| piper-training-smoke-33e8774c-sherpa | sherpa-vits / ONNX FP32 + Sherpa metadata | sim | tts | Locally trained on licensed synthetic demonstration corpus; NOT quality voice | local experiment reports/piper-training.json |

Artefatos retirados após medição: reports/retired-artifacts.json; métricas/WAV preservados. SHA e origens: reports/downloads.json e reports/artifact-inventory.json. Presença de arquivo não equivale a homologação de qualidade ou licença.
