# OpenJarvis selective reuse

Repository: https://github.com/josue-sevahc/OpenJarvis

Pinned commit: `a5d7e75c56eef882298f54b265cb41f2fe0561cf`, exactly matching the mission reference. Sparse checkout in `external/OpenJarvis`, ignored by Git. No installer or whole framework was executed.

| Original | Local use | Changes / reason |
|---|---|---|
| src/openjarvis/speech/tts.py | src/voice_lab/upstream/tts.py | Exact copy of real TTSBackend/TTSResult; enables isolated subclass compatibility test without framework imports. |
| LICENSE | src/voice_lab/upstream/LICENSE | Exact Apache-2.0 license preserved. No root NOTICE existed at the audited commit. |
| kokoro_tts.py, registry.py, discovery | Independent runtime design | Reused concepts: lazy imports, serialized inference, bounded model reuse and voice discovery. No copied implementation or global import hooks. |
| telemetry/instrumented_engine.py and benchmarks docs | Independent benchmark | Inspired lifecycle/telemetry separation; process-tree RSS, JSON/CSV and sample counts implemented in lab. |
| voice_io.py and _voice_chat.py | Independent sentence WAV pipeline | No microphone, LLM, Ollama or private chat state is needed. |
| faster_whisper.py | Optional separate Faster Whisper evaluator | Independent ASR proxy, not linked to voice synthesis runtime. |
| text_to_speech.py | LabBackend + CLI + HTTP | Standalone voice tool without the entire OpenJarvis registry framework. |

Selective audit evidence: `reports/upstream-audit.json`, including all requested paths and speech tests. OpenJarvis authors retain original copyright. The exact interface is exercised by `tests/test_upstream.py` for WAV and MP3. Adaptation: `src/voice_lab/openjarvis_compat.py` implements the upstream default MP3 and explicit WAV correctly.

OpenVoice is called from its pinned external source, not copied; its MIT license stays in that checkout. Piper training uses upstream modules and compiled monotonic alignment inside `external/piper1-gpl`. Qwen C++/GGML builds stay in external. Record their commits in the final experiment report. Model licenses are reviewed separately from repository licenses.

Cloud fallback from OpenJarvis (OpenAI, Cartesia, ElevenLabs) was deliberately not imported. Real JARVIS and remote OpenJarvis repositories were not modified.
