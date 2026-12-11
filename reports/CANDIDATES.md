# Candidatos: execução e limites

| Candidato | Estado | Evidência | Observação |
|---|---|---|---|
| Piper Cadu/Jeff/Faber | BENCHMARK_PASS | reports/raw; finalist-experiments.json | 15 phrases x3; finalist Cadu x10. Graph-matched runtime comparisons distinct from converted INT8. |
| Sherpa Cadu/Miro/Jeff | BENCHMARK_PASS | reports/raw | Latest2.0.4 frontend failed and was pinned back; historical Rust separate. Miro license gate. |
| Kokoro Sherpa/direct ONNX/native | BENCHMARK_PASS | reports/raw | Alex/Santa/Dora native and Sherpa x45; direct ONNX Alex/Santa x45. Different representations not equivalent weights. |
| DSP presets | PASS | reports/finalist-experiments.json | Six non-original presets x3 measured DSP transforms; source reused only to isolate DSP. No fake TTS speedup. |
| OpenVoice V2 | PASS | reports/openvoice.json; conversion-benchmark.json | Six initial conversions plus principal corpus when available; conditioning cache measured, source TTS excluded from conversion RTF. |
| RVC / Applio | NOT_EXECUTED_REQUIRED_ARTIFACT | reports/candidate-research.json | RVC is not zero-shot; did not execute unknown community voice pickle or claim no-CPU incompatibility. |
| Chatterbox multilingual ONNX | BENCHMARK_PASS | reports/chatterbox.json | 3 real smokes +45 warm corpus samples. No equivalence to PT-BR V3 fine-tune. |
| Chatterbox PT-BR V3 | NOT_EXECUTED_RESOURCE_BUDGET | reports/candidate-research.json | Retained prepared Chatterbox multilingual ONNX and tested real reference conditioning. Additional PT-BR V3 weights~3GB do not fit the remaining serial storage budget; not equivalent variants. |
| Fish Speech1.5 | SMOKE_PASS | reports/fish-attempts.json; logs/final-fish.log; logs/fish-optimized.log | Three BF16 smokes RTF42–59; R1 FP32 CPU three smokes RTF7.7–8.1, no compile. Valid audio and metadata preserved; weights retired/recoverable to admit serial XTTS. Not S2-Pro. |
| Fish S2-Pro/current | INVIABLE_CURRENT_STORAGE | reports/candidate-research.json | Weights alone exceed initial8.2GiB free disk; older1.5 alternative evaluated instead. |
| XTTS v2 | SMOKE_PASS | reports/xtts-feasibility.json | Three actual CPU smokes after torchcodec/six preparation. Persistent worker adapter and matched authorized references in R1; CPML is a separate license gate. Prior disk/RAM failures retained as history. |
| F5-TTS Cataldir PT-BR | NOT_EXECUTED_INACCESSIBLE_WEIGHTS | reports/candidate-research.json | Source and README do not replace accessible trained weights; no fabricated result. |
| Qwen3-TTS0.6B Q8 GGUF | SMOKE_PASS | reports/qwen.json | Three authorized-reference clones. Cold CLI totals include load, not a warm persistent benchmark; weights retired/recoverable. |
| Qwen VoiceDesign1.7B Q4 | SMOKE_PASS | reports/voice-design-feasibility.json | R1 CPU and Vulkan real complete WAV with confirmed EOS after increased RAM; weights retired to prioritize installed reference cloning. Original fictional voice by description; local context1024+codec streaming. Cold CLI load included; no persistent warm or GPU speedup claim. |
| Piper custom training | PIPELINE_SMOKE_PASS | reports/piper-training.json; piper-export.json; piper-variants.json | Real G/D steps, checkpoint, ONNX export and inference. Not quality voice, not convergence, excluded from ranking/ASR. |
| Existing JARVIS native Rust baseline | FAILED_BINARY_ABORT | reports/native-baseline.json | free(): invalid pointer before samples. No new native baseline metric; source/build unchanged. |
