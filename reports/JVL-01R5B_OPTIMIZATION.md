# JVL-01R5B — Pronunciation Stability & CPU Inference Optimization

Data: 2026-12-11 · baseline técnica: `6e47d2b` · motor: `chatterbox-onnx-q4` · CPU/CPUExecutionProvider

## Estado e escopo

R5A não foi repetida. A evidência humana foi reconciliada, os controles efetivos foram implementados e seis novas inferências sequenciais foram medidas. Nenhuma nota humana histórica foi alterada; nenhuma qualidade foi inferida por RTF, hash ou ASR.

O diagnóstico humano permanece: `Não`, `Estão`, `Conexão`, `Precisão` e `Concluída`/demais termos conforme os registros R5A, com 4/5 na amostra com sons nasais e 5/5 no controle sem terminação `ÃO`. A amostra problemática já estava em NFC, com idioma `[pt]` e sem `[UNK]`; portanto a causa acústica continua não confirmada.

## Reconciliação das evidências

Os dois registros legados tinham o nome `R5_CB_Pronuncia_02`, mas são experimentos e textos diferentes. A UI agora mostra um rótulo desambiguado sem reescrever os JSONs históricos.

| Experimento | ID do áudio | Rótulo desambiguado | Texto | Evidência humana preservada |
|---|---|---|---|---|
| `07daf70ec172440cb1dc2d1c50366360` | `916a781d2b6f49019640f2bdac3ae861` | controle sem terminação `ÃO` | “Bom dia, senhor. Todos os sistemas operam normalmente. Como posso ajudá-lo hoje?” | 5/5 |
| `8c9e9ec758c04ae89fcc3475a6f241ed` | `779bf26d0f414c59b3d6f7e3034f8d44` | amostra com sons nasais / terminação `ÃO` | “Não há falhas. Os sistemas estão em operação. A conexão está disponível. A execução foi concluída com precisão.” | 4/5; “O não e estão passa bem, mas os demais ão ficam estranhos.” |

Identidade vocal foi registrada separadamente: `voice=authorized-reference`, referência `references/31f531adb220454a95825ebd78f0e2bc.wav`, SHA-256 `c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9`. Os JSONs históricos guardam o caminho/label, mas não `reference_sha256`; o manifest, o áudio medido e R5A/R4 convergem para esse SHA. Naturalidade, inteligibilidade e pronúncia específica continuam sem nota histórica independente; a interface agora permite registrá-las sem alterar a nota geral.

Registro estruturado: [`JVL-01R5B_RECONCILIATION.json`](JVL-01R5B_RECONCILIATION.json).

## Matriz de parâmetros efetivamente suportados

| Parâmetro | Chatterbox Q4 | Implementação efetiva | Baseline |
|---|---|---|---:|
| `threads` | Sim | ORT intra-op; inter-op fixo em 1 | 2 |
| `segment` / `pause_ms` | Sim | divisão no worker e pausa entre chunks | `true` / 120 |
| `seed` | Sim, somente com sampling | RNG NumPy do loop autoregressivo | 42 |
| `temperature` | Sim | `0` preserva argmax; `>0` amostra | 0 |
| `top_p` | Sim | filtro nucleus | 1,0 |
| `top_k` | Sim | filtro top-k; `0` desliga | 0 |
| `repetition_penalty` | Sim | aplicado aos IDs já emitidos | 1,2 |
| `exaggeration` | Sim | entrada `exaggeration` do `embed_tokens` | 0,5 |
| `cfg_weight` / CFG | Não | nenhum input equivalente no grafo exportado | não exposto |

Para outros motores, os controles de sampling não são expostos nem aceitos como se fossem operantes. A UI mostra somente controles suportados pelo motor/estratégia e oferece restauração dos defaults. O dicionário continua opt-in, por palavra/expressão e motor; o modo `original` é o default e não há substituição global de `ÃO` nem remoção de acentos.

## Benchmark direcionado

Texto: “Os sistemas estão em operação. A execução foi concluída com precisão.” Referência autorizada acima. Seis inferências novas, sequenciais, sem concorrência; todas terminaram com EOS. `first chunk` é disponibilidade do arquivo nativo; início efetivo de reprodução no navegador não foi medido.

| Caso | Áudio | Threads | Segmentação | Seed / temp. | Load s | Cond. s | Primeiro chunk s | Geração s | Total s | RTF | RSS MB | Tokens |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline greedy | `4bd669541c2d4974a6e3af1a1a2871d2` | 2 | sim | 42 / 0 | 7,874 | 0,000002 | 21,722 | 43,824 | 51,808 | 9,207 | 1914 | 65 |
| seed control | `fb89086442144fe3a515c7ae6f027ca8` | 2 | sim | 42 / 0,8 | 0 | 0,000002 | 19,839 | 42,073 | 42,093 | 9,308 | 1931 | 66 |
| seed variant | `209186a9863949078192df5d91971ca3` | 2 | sim | 43 / 0,8 | 0 | 0,000001 | 22,097 | 43,802 | 43,819 | 8,760 | 1933 | 60 |
| sem segmentação | `ef5ed58087f548d2bec1fdbb92eb9b36` | 2 | não | 42 / 0 | 0 | 0,000001 | 28,249 | 28,250 | 28,272 | 6,600 | 1978 | 108 |
| greedy 1t | `a6d37da3191946b783a93cae2db8893b` | 1 | sim | 42 / 0 | 7,519 | 0,000001 | 37,968 | 77,255 | 85,128 | 16,230 | 1914 | 65 |
| greedy 6t | `83106247e87d4add8373f94c1d1a72f3` | 6 | sim | 42 / 0 | 7,570 | 0,000003 | 14,854 | 30,266 | 38,163 | 6,358 | 1916 | 65 |

Os pares de seed 42/43 produziram hashes de áudio distintos (`328eb0…` e `430dda…`) e quantidade de tokens distinta; isso confirma uso do seed no modo amostrado, não melhora vocal automaticamente. Os hashes completos e o hash dos parâmetros estão em `reports/JVL-01R5B_BENCHMARK.json` e nos JSONs de saída.

O worker persistente foi reaproveitado entre casos com o mesmo modelo/threads (`cold=false` depois da primeira carga). O cache de condicionamento é deliberadamente limitado a uma referência por engine; casos subsequentes com a mesma referência registraram hit e a troca de referência limpa o cache. Não foi introduzido cache de áudio nem alteração silenciosa de precisão.

## Hardware e espaço

AMD Ryzen 5 4600G, 6 núcleos físicos / 12 threads, 15,3 GiB RAM. Na bateria: RAM disponível 6564 → 6528 MiB, swap usada ~2046 MiB, disco livre 1213 → 1202 MiB. Pico do worker permaneceu ~1,91–1,98 GiB. Ativos grandes identificados: Chatterbox Q4 ~1,5 GiB, XTTS ~1,8 GiB, outputs históricos ~1,1 GiB; `.cache` local medido em escala de KiB/MiB. Não foram excluídos ativos, órfãos ou duplicatas.

## Recomendação operacional

Para estabilidade vocal, usar `temperature=0`, `seed=42`, `top_p=1`, `top_k=0`, `repetition_penalty=1,2`, `exaggeration=0,5`, segmentação ativada, pausa 120 ms e modo de pronúncia `original`. Para lote offline, 6 threads foi o melhor ponto medido (RTF 6,358); para menor pressão de CPU/concorrência, manter 2 threads como baseline reproduzível. Não recomendar sampling para produção antes da homologação auditiva.

Gargalos dominantes: loop autoregressivo Q4 em CPU, decoder após cada segmento e pico de ~1,9 GiB. O cache de referência já elimina o custo de condicionamento repetido; a sessão ONNX já é persistente. A segmentação melhora a disponibilidade do primeiro chunk, mas aumenta o tempo total neste texto; sem segmentação há um único chunk tardio. O gargalo restante exigiria otimização/exportação do loop/decoder, não regra ortográfica.

## Homologação e limitações

IDs disponíveis para escuta A/B: os seis IDs do benchmark, mais os históricos `916a781d2b6f49019640f2bdac3ae861` e `779bf26d0f414c59b3d6f7e3034f8d44`. Avaliar separadamente identidade vocal, naturalidade, inteligibilidade e pronúncia; não copiar a nota geral histórica para esses campos. A aprovação final permanece exclusivamente humana.

V3 PT-BR continua apenas candidato futuro: não houve download, reinstalação, treinamento, quantização ou integração ao JARVIS principal.

## Verificação

- `tests/test_r5b_controls.py` + `tests/test_chatterbox_tokenization.py`: 7 passed.
- `tests/test_core.py` + `tests/test_r1.py`: 16 passed.
- `scripts/check_studio_js.py`: PASS.
- `compileall` de `src` e scripts R5B: PASS.
- Benchmark R5B: 6/6 inferências, EOS em todas, sem execução concorrente.
- Serviço deve ser restaurado em `127.0.0.1:8765` após a verificação final.

