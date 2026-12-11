# Licenças, proveniência e limites de redistribuição

Este documento registra evidências e gates técnicos de adoção. Não substitui a análise dos termos do checkpoint escolhido para o uso concreto. Código e pesos são tratados separadamente; arquivos de áudio, referências, datasets e modelos ficam fora do Git.

| Família | Código | Pesos/dados e situação observada |
|---|---|---|
| Piper atual | piper1-gpl / piper-tts GPL-3.0 | Model cards locais Cadu/Jeff: corpus CC0, base rdh CC0; Cadu/Jeff atuais requerem Piper≥1.5. Faber: corpus CC0 e base Hi-Fi TTS leitor92, cuja cadeia de termos deve ser verificada. Não inferir licença dos pesos apenas pela licença do corpus. |
| Piper convertido Sherpa | Sherpa Apache-2.0; frontend e dependências têm termos próprios | Releases INT8 com hash fornecido pelo catálogo. Miro original CC BY-NC-ND4 vs conversão declarada BY-NC-SA4: gate explícito, não recomendar redistribuição/adaptação/comercialização sem resolver a cadeia. Cadu/Jeff INT8 não são equivalentes aos novos FP32. |
| Kokoro | wrapper kokoro-onnx MIT, Sherpa Apache2, runtime nativo Apache2; eSpeak GPL | Kokoro-82M Apache2 no card. Revisar atribuições específicas de vozes/datasets. Referências do experimento foram geradas localmente com Kokoro Alex e têm manifesto explícito; nenhum áudio de pessoa foi importado sem autorização. |
| OpenVoice V2 | MIT | Checkpoint oficial MIT conforme fonte pesquisada. Identidade alvo depende dos direitos da referência autorizada. Não baixamos pesos opcionais de watermark. |
| Chatterbox ONNX | Resemble MIT / exportação do model card | Variante multilíngue ONNX Q4, distinta do fine-tune especializado PT-BR V3. Não atribuir o resultado medido ao V3. |
| Qwen3-TTS | fontes originais e runtimes C++ MIT/Apache conforme checkout | Qwen e GGUF pesquisados Apache2. Conversões de TeALO e Serveurperso são artefatos diferentes e exigem runtimes compatíveis; não misturar formatos. |
| Fish 1.5 | Código Apache2 no tag v1.5.1 | Pesos CC-BY-NC-SA4, portanto alternativa experimental com restrição de uso. Não confundir com licença/modelo S2-Pro atual. |
| XTTS v2 | runtime Coqui sujeito a sua licença | Pesos CPML (licença própria), não Apache/MIT. Gate separado de uso e distribuição. |
| F5 Cataldir | fonte pública consultada | Pesos referenciados retornaram HTTP401; sem checkpoint acessível não há prova de inferência PT-BR desta variante. |
| RVC / Applio | implementação selecionada MIT | Precisa de modelo de identidade alvo treinado/autorizado; pesos comunitários desconhecidos não foram executados como pickle. Licença de código não concede direitos de voz. |
| OpenJarvis | Apache-2.0 | TTSBackend/TTSResult e LICENSE copiados exatamente do commit auditado; nenhuma distribuição do framework ou fallback de nuvem. |
| Faster Whisper | código MIT, CTranslate2 e dependências com seus termos | Checkpoint Systran base pesquisado para avaliação local; não participa da produção vocal. |

Fontes efetivas por artefato: `reports/downloads.json`, `reports/artifact-inventory.json`, `reports/candidate-research.json`, `reports/additional-candidates.json`, `reports/upstream-audit.json`. URLs sem hash upstream são identificadas como TOFU local: a SHA calculada prova integridade posterior, não autenticidade anterior. Onde o upstream disponibiliza SHA, a comparação é obrigatória no download. Revisões de repositórios e modelos são persistidas no relatório. Download de revisão main é registrado como tal, sem alegar imutabilidade.

Os artefatos retirados para recuperar espaço têm hash, motivo e caminho de restauração em `reports/retired-artifacts.json`. A remoção de cópias derivadas não apaga os pesos originais nem as medições. A identidade estética pública Fish/Jarvis foi apenas referência de estilo; nenhum áudio dela foi extraído ou clonado.

Distribuir um processo separado não resolve automaticamente obrigações de licença. A recomendação arquitetural mantém os gates de licença, direitos de dados/voz e homologação humana antes da futura integração ao JARVIS.
