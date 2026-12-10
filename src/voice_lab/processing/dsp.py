"""Reversible FFmpeg presets; rubberband explicitly preserves formants."""
import subprocess
import time
import numpy as np
import soundfile as sf
from ..paths import ROOT, inside, read_json, atomic_json

PRESETS = {
    "original": {},
    "natural": {"highpass": 65, "normalize": True},
    "deep": {"highpass": 55, "bass_db": 2, "pitch": 0.94, "tempo": 0.98, "compress": True, "normalize": True},
    "formal": {"highpass": 75, "tempo": 0.94, "compress": True, "deess": 0.3, "normalize": True},
    "cinematic": {"highpass": 50, "bass_db": 3, "pitch": 0.92, "compress": True, "normalize": True},
    "assistant": {"highpass": 75, "tempo": 1.03, "compress": True, "deess": 0.2, "normalize": True},
    "custom": {},
}

def presets():
    return {**PRESETS, **read_json(ROOT / "reports/presets.json", {})}

def validate(config):
    bounds = {"highpass": (20, 250), "bass_db": (-6, 6), "pitch": (0.8, 1.2),
              "tempo": (0.7, 1.4), "deess": (0, 1), "sample_rate": (8000, 48000)}
    for k, v in config.items():
        if k in ("normalize", "compress"):
            if not isinstance(v, bool): raise ValueError(k)
        elif k in bounds:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not bounds[k][0] <= v <= bounds[k][1]:
                raise ValueError(f"Invalid DSP parameter {k}")
        else:
            raise ValueError(f"Unknown DSP parameter {k}")
    return config

def save_preset(name, config):
    if not name or len(name) > 40 or not name.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Invalid preset name")
    data = read_json(ROOT / "reports/presets.json", {})
    data[name] = validate(config)
    atomic_json(ROOT / "reports/presets.json", data)

def analyze(path):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    if not len(x): raise ValueError("Empty audio")
    return {"duration_seconds": len(x) / sr, "sample_rate": sr, "channels": x.shape[1],
            "peak": float(np.max(np.abs(x))), "clipping_fraction": float(np.mean(np.abs(x) >= 0.9999)),
            "rms": float(np.sqrt(np.mean(x*x))), "finite": bool(np.isfinite(x).all())}

def process(source, target, preset="natural", custom=None):
    source, target = inside(source), inside(target, "outputs")
    config = validate(custom if custom is not None else presets()[preset])
    filters = []
    if config.get("highpass"): filters.append(f"highpass=f={config['highpass']}")
    if config.get("bass_db"): filters.append(f"bass=g={config['bass_db']}:f=150:w=0.5")
    if config.get("pitch", 1) != 1 or config.get("tempo", 1) != 1:
        filters.append(f"rubberband=tempo={config.get('tempo',1)}:pitch={config.get('pitch',1)}:formant=preserved")
    if config.get("deess"): filters.append(f"deesser=i={config['deess']}")
    if config.get("compress"): filters.append("acompressor=threshold=0.125:ratio=2:attack=10:release=100:makeup=1")
    if config.get("normalize"): filters.append("loudnorm=I=-18:TP=-1.5:LRA=9")
    args = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source)]
    if filters: args += ["-af", ",".join(filters)]
    args += ["-ar", str(int(config.get("sample_rate", sf.info(source).samplerate))), "-ac", "1", "-c:a", "pcm_s16le", str(target)]
    t = time.perf_counter()
    subprocess.run(args, check=True, capture_output=True, timeout=90)
    return {**analyze(target), "dsp_seconds": time.perf_counter()-t, "preset": preset, "config": config}
