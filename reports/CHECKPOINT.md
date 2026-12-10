# JVL-01 checkpoint — 2026-12-10

Workspace began empty. CPU Ryzen 4600G / 12 threads, Mint 22.3, RAM 14.9 GiB, Radeon Renoir, Mesa 25.2.8 and Vulkan available. ONNX CPU baseline; no ROCm installation. Initial disk free 8.2 GiB. No changes authorized outside this laboratory.

Implemented: isolated persistent JSON-lines synthesis worker, catalog with provenance, guarded deterministic downloads, one active engine per runtime, lifecycle/reload/cancel/crash recovery, sentence WAV segments, configurable FFmpeg DSP with rubberband formants, explicit reference consent + integrity, dataset preparation, JSON/CSV benchmarks, localhost FastAPI and six-screen functional Studio, CLI, automated tests. Initial 8 tests passed, including real eSpeak, FFmpeg and API jobs.

Evidence: `reports/hardware.json`, `reports/downloads.json`, `reports/raw/`, `outputs/*.json` and WAV, `reports/logs/`. These are generated/ignored as appropriate. Research metadata persisted in `reports/candidate-research.json`.

Critical decision: latest Sherpa 2.0.4 wheel loads models but has no applicable frontend (`phoneme_codepoints is empty`), producing empty output. Pinned 1.13.8 matches JARVIS and synthesizes Cadu, Miro, Jeff. Initial short smoke RTF 0.29–0.39, 136–143 MB worker RSS, not final benchmark.

Reused Cadu and Miro installed under `~/.local/share/dev.jarvis.os/tts/` READ ONLY. Other artifacts only in laboratory. OpenJarvis sparse checkout equals expected commit a5d7e75c56eef882298f54b265cb41f2fe0561cf. No upstream installer or cloud fallback.

Active work: principal benchmark (3 repeats × 15 phrases) for six Piper configurations; Kokoro INT8/FP32 downloads, conversion/zero-shot feasibility, ASR, native runtime reproduction, UI validation and training smoke. Original bad kokoro release URL gave 404; corrected to official model-files-v1.1. Do not retry original URL.

Model feasibility metadata: Fish s2-pro exceeds initial free disk (10.26 GiB weights), F5 Cataldir HF returns HTTP 401 (README claims training benchmarks pending); Qwen VoiceDesign needs 4.21 GiB weights plus runtime; Qwen Base 0.6B 2.34 GiB, Chatterbox PT-BR V3 ~3 GiB minimum shared assets extra, Chatterbox ONNX q4 subset potentially viable. No inference success claimed from metadata.

Studio development server: localhost:8765. It is a lab-owned process. Only terminate lab-owned PID when restarting. Never stop user processes. Check `reports/logs/studio.log`.

Next: finish benchmarks, validate Kokoro and OpenVoice with licensed synthetic references, bounded heavy model tests, meaningful UI and offline checks, report actual limitations and commit results. Mission remains incomplete until final report.

## Latest evidence

Piper principal complete: six configurations × 45 warm samples; no failures. FP32 Piper Cadu/Jeff/Faber median RTF ~0.054–0.056, p95 first native sentence <331 ms; Sherpa INT8 Cadu/Miro/Jeff ~0.299/0.255/0.320. Matched graph/weight variants prepared by runtime_comparison.py. Kokoro Sherpa Alex/Santa each n=45, median RTF ~1.26; Dora and direct ONNX variants still running. Tests now 10 PASS, including streaming-before-completion and cross-runtime lease. Real Chromium UI PASS, screenshots reports/ui-*.png. Python/Rust integration files exist, Rust compiled but HTTP execution still pending. Piper Cython monotonic alignment compiled; authorized Kokoro 10-clip demo prepared; actual gradient smoke not run yet. Qwen3-tts.cpp CPU built successfully; Vulkan dev SDK/compiler absent. Qwen GGUF Q8 download in progress. Chatterbox mixed ONNX Q4 artifacts complete.

Server now managed by scripts/studio.py, PID in reports/server.pid; localhost:8765. Latest source changes require a controlled restart after experiments before final UI tests. Restored tests caught and fixed a trailing-whitespace extra sentence. Generated benchmark results remain immutable.
