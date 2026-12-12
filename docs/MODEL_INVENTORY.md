# Model inventory

The effective catalog and provenance are recorded in `docs/MODEL_REGISTRY.md`, `docs/LICENSING_AND_PROVENANCE.md`, `reports/downloads.json`, and `reports/artifact-inventory.json`. Known local backends include Piper, Sherpa/Kokoro, OpenVoice conversion, XTTS-v2 CPU, and Chatterbox ONNX Q4. Fish, VoiceDesign, Qwen and training artifacts are experimental or retired as documented; no weights are published by this repository.

XTTS is PyTorch FP32 CPU, reference-conditioned, with the recorded Coqui model revision and CPML licensing caveat. Verify local weights against the manifests before use.
