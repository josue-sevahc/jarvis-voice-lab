# JVL-01R2 — correção e encerramento técnico · 2026-12-11

Parecer: **TECHNICALLY_COMPLETE para o fluxo obrigatório R1/R2**. Homologação auditiva humana permanece pendente. Requisitos opcionais bloqueados abaixo não são apresentados como concluídos. O relatório R1 é histórico e sua alegação de importação completa foi invalidada pelo caso humano, corrigido nesta R2.

## Causa e correção

Reprodução anterior à alteração: multipart com `rights=Própria`, `consent=true`, transcrição e WAV válido retornava 400. `references.import_reference` exigia `len(rights.strip())>=8`; “Própria” tem seis caracteres. A mesma condição tratava falta de consentimento, gerando uma mensagem genérica em inglês antes de ler o áudio. Campos e checkbox eram enviados corretamente. Não era incompatibilidade do MP3: libsndfile 1.2.2 detecta o conteúdo apesar do sufixo temporário WAV.

Origem estruturada em própria/terceiro/licenciada/sintética, documentação adicional apenas nas três últimas, consentimento explícito obrigatório em todas. NFC/espaços e aliases legados próprios aceitos. Descrição antiga documentada continua compatível, inclusive CLI. Valores falsos ou inválidos de consentimento nunca autorizam, nem em registro local adulterado. Origem/direitos/consentimento/formato/transcrição/SHA persistem; segmentos herdam a categoria. Cada falha tem mensagem PT-BR junto ao campo. Arquivo danificado, silêncio, duração, canais e tamanho têm erros próprios. Não há verificação automática da veracidade da declaração de direitos.

Os formulários do Voice Studio e Cloning Lab compartilham o mesmo fluxo. Uma regra CSS garante a ocultação real dos detalhes opcionais. A estratégia condicionada só oferece motores compatíveis. Experimentos salvos podem ser recuperados pela UI após reinício, com seleção da referência, texto, resultados e avaliações atuais. JSON de configuração e WAVs individuais exportáveis.

## Evidência objetiva

- API: 39 testes de importação; MP3/WAV e 22 outros contêineres autodescritivos. RAW sem metadados e SD2 sem resource fork não eram suportados como upload autônomo; a sondagem SD2 não foi convertida em sucesso. Teste adicional de presets isolados: total direcionado final 40 PASS.
- Regressão integrada: **57 PASS**, log `reports/logs/r2-pytest.log`. Últimas alterações locais: 40 testes direcionados PASS em `r2-targeted-final.log` e navegador novamente verificado reutilizando gerações válidas. Sintaxe JavaScript PASS.
- Navegador Chromium real: importação de dois MP3 derivados das fixtures autorizadas Kokoro Alex/Dora; rejeição sem consentimento; referência preparada e reproduzida; duas gerações Piper→OpenVoice com texto novo idêntico; reprodução dos pares; observações/marcadores/pontuação isolados; filtro por frase/modelo e ordenação; JSON/CSV/WAV; reinício e recuperação pela interface. `r2-validation.json` contém IDs e métricas. Teste roda em 127.0.0.1:8766; avaliações em `.private/browser-r2`, jamais em produção.
- Texto novo: “O relatório de diagnóstico está pronto para revisão, senhor.” As referências dizem “Todos os sistemas estão operacionais.” Cinco WAVs novos reais: dois baselines Piper, duas conversões pela UI e uma conversão controlada adicional. Nenhum benchmark/corpus foi regenerado.
- Controle acústico: mesmo PCM base, texto, seed42, tau0,3 e duas referências MP3 distintas. PCM resultante diferente, RMSE0,19266; preferência do descritor pela referência selecionada **2/2**. Cossenos Alex/Dora: saída Alex0,7877/0,5165; saída Dora0,6289/0,6531. O descritor é do próprio conversor, portanto tem viés; a segunda preferência é pequena. Isso demonstra influência, não identidade/naturalidade homologadas. `r2-influence.json`.
- Conversões UI: RTF0,506/0,515; pico worker780/771MiB. A análise acústica separada consumiu843MiB e4,6s. Não são novos benchmarks estatísticos.
- Offline: todos os novos workers da E2E com `JVL_OFFLINE=1`, socket.connect/connect_ex/create_connection Python negados, modelos locais e CPU. O navegador/API usa loopback. Prova delimitada à rede Python do worker; não se alega auditoria universal de syscalls. Evidências Chatterbox/Piper anteriores preservadas.
- Preservação: **53/53 avaliações e4150/4150 WAVs originais**, hashes/valores intactos. O armazenamento real não recebe notas artificiais. `preservation-audit.json`; backup `.private/jvl01r1-initial`.

## Reconciliação R1 e limites

PASS: Comparison Lab por frase/modelo, filtros/ordenação, notas/marcadores persistentes, escuta exclusiva/sequencial, anomalias e gravação repetida preservada (entrada de teste repetida80x, sem degeneração demonstrada), pronúncia opcional, Training Lab com revisão/segmentação/ASR e smoke real limitado, warm-start de pesos, ONNX/INT8/Sherpa, Reports/rankings separados/exportações e Dashboard com32 critérios técnicos verificáveis. Evidências R1 reaproveitadas, sem repetir baterias válidas. Treino smoke não produz voz pronta e não é retomada exata do otimizador.

Motores utilizáveis: OpenVoice V2 (conversão/TTS+conversão, novos WAVs R2); Chatterbox multilingual ONNX Q4 (TTS condicionado, evidências reais pareadas/offline R1); XTTS V2 CPU (TTS condicionado, navegador e pares reais R1). Piper/Sherpa/Kokoro são fontes de síntese, não clonagem por si. DSP é personalização; VoiceDesign é voz fictícia por descrição; treino personalizado é outra jornada.

BLOCKED opcionais: F5 PT-BR checkpoint inacessível; RVC sem modelo de identidade autorizado; Chatterbox PT-BR V3/Fish S2-Pro sem espaço. Fish1.5/Qwen VoiceDesign têm áudios históricos reais, mas pesos retirados e nova geração desabilitada até preparação; não são motores ativos da entrega. FAIL preservado: binário Rust nativo externo aborta, sem alteração do projeto principal. PENDING: homologação humana e treino de identidade com corpus suficiente/qualidade aprovada. Nenhum bloqueio impede OpenVoice/Chatterbox/XTTS instalados.

Reproduzir: `rtk proxy .venv/bin/python scripts/ui_r2_check.py` (retoma evidências sem duplicar inferência); `rtk proxy .venv/bin/python scripts/bounded.py --seconds 120 -- .venv/bin/python scripts/r2_reference_analysis.py`; `rtk proxy .venv/bin/python -m pytest -q --basetemp=.private/pytest-r2-temp`; `rtk proxy .venv/bin/python scripts/preservation_audit.py`; `rtk proxy .venv/bin/python scripts/r2_finalize.py`.
Iniciar: `rtk proxy .venv/bin/python scripts/studio.py start` → http://127.0.0.1:8765. Roteiro humano em `docs/HUMAN_VALIDATION.md`. Código, evidências e commits somente locais; nenhum push/deploy/PR/Actions, nenhum serviço pago, novo modelo, dado pessoal versionado ou alteração do JARVIS.
