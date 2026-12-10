# Decisions

- D01: independent local worker/API; no edits or runtime integration with sibling JARVIS. CPU baseline and host-local interface.
- D02: Sherpa 1.13.8 pinned after 2.0.4 frontend failure. Historical Rust metrics remain separate from Python Sherpa measurements.
- D03: models and audio excluded from Git; downloads record SHA-256, source and whether digest is upstream-pinned or local TOFU.
- D04: preserve WAV native rate, mono PCM16. DSP uses explicit FFmpeg resampling and rubberband formant-preserving pitch/time processing.
- D05: references require explicit consent, rights description and SHA-256 integrity. No extraction or cloning from the aesthetic Fish reference.
- D06: ranking technical and provisional; no inferred human quality score. DAILY requires sustained playback and human validation.
- D07: one persistent engine per runtime; timeout and process termination bound cancellation/crashes. Model cache size is one; audio is never used as inference cache.
- D08: resource guards check current RAM/disk rather than blocking every CPU experiment for lack of dedicated GPU.
