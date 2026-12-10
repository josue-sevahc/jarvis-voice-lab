"""Deterministic catalog bootstrap; no model loads and no private scans."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models"
entries = []
installed = Path.home()/".local/share/dev.jarvis.os/tts"
for voice in ["cadu", "miro", "jeff"]:
    quality = "high" if voice == "miro" else "medium"
    folder = f"vits-piper-pt_BR-{voice}-{quality}-int8"
    path = installed/folder if (installed/folder).exists() else ROOT/"models"/folder
    entries.append(dict(id=f"sherpa-{voice}", runtime="sherpa-vits", path=str(path),
        model=f"pt_BR-{voice}-{quality}.onnx", voices={voice: 0}, languages=["pt-BR"],
        format="ONNX INT8", devices=["cpu"], capabilities=["tts"],
        license="CC BY-NC-ND / conversion BY-NC-SA conflict" if voice=="miro" else "See individual model card; redistribution gate",
        source=f"{RELEASE}/{folder}.tar.bz2", archive=True,
        sha256={"cadu":"78f1caf0a74cc6cb8dedaff87affd232ee653d5b0394d4cf4d2e97ecbfa5ff3d",
                "miro":"d6bea7c3e4176feb2fd470958fa9c72cbc4b9ed5ff29d1f7b1c935733ce2c08b",
                "jeff":"21a8883f9662c784dd5653fd9d5cb9aaae2551c70e16854e81ff4a9c96470e6a"}[voice],
        files=[], estimated_mb=100))
for voice, quality in [("cadu","medium"),("faber","medium"),("jeff","medium")]:
    model=f"pt_BR-{voice}-{quality}.onnx"
    base=f"{HF}/pt/pt_BR/{voice}/{quality}"
    entries.append(dict(id=f"piper-{voice}", runtime="piper", path=str(ROOT/"models"/f"piper-{voice}"), model=model,
        voices={voice:0}, languages=["pt-BR"], format="ONNX FP32", devices=["cpu"], capabilities=["tts"],
        license="See individual MODEL_CARD", source=base,
        files=[dict(name=model,url=f"{base}/{model}"),dict(name=model+".json",url=f"{base}/{model}.json"),
               dict(name="MODEL_CARD",url=f"{base}/MODEL_CARD")], estimated_mb=100))
folder="kokoro-int8-multi-lang-v1_0"
entries.append(dict(id="sherpa-kokoro", runtime="sherpa-kokoro", path=str(ROOT/"models"/folder),model="model.int8.onnx",
    voices={"pm_alex":43,"pm_santa":44,"pf_dora":42}, languages=["pt-BR"], format="ONNX INT8",
    devices=["cpu"],capabilities=["tts"],license="Apache-2.0 weights; voice/data attribution review",source=f"{RELEASE}/{folder}.tar.bz2",
    archive=True,sha256="72c347230107ef8a31098ec4d468a605244beef5f1ed00db97efa13518800653",files=[],estimated_mb=350))
for kind, file in [("fp32","kokoro-v1.0.onnx"),("int8","kokoro-v1.0.int8.onnx")]:
    base="https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx"
    # kokoro-onnx distribution has a matching phoneme vocabulary and voices.bin format.
    base="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
    entries.append(dict(id=f"kokoro-onnx-{kind}",runtime="kokoro-onnx",path=str(ROOT/"models"/f"kokoro-onnx-{kind}"),model=file,
        voices={"pm_alex":0,"pm_santa":0,"pf_dora":0},languages=["pt-BR"],format=f"ONNX {kind.upper()}",devices=["cpu"],capabilities=["tts"],
        license="Apache-2.0 weights; MIT wrapper",source=base,
        files=[dict(name=file,url=f"{base}/{file}"),dict(name="voices-v1.0.bin",url=f"{base}/voices-v1.0.bin")], estimated_mb=400 if kind=="fp32" else 150))
entries.append(dict(id="espeak",runtime="espeak",path="/usr/bin/espeak-ng",model="",voices={"pt-br":0},languages=["pt-BR"],
                    format="formant",devices=["cpu"],capabilities=["tts"],license="GPL-3.0",source="https://github.com/espeak-ng/espeak-ng",files=[],estimated_mb=0))
entries.append(dict(id='openvoice-v2',runtime='openvoice',path=str(ROOT/'models/OpenVoiceV2'),model='converter/checkpoint.pth',voices={},languages=['language-independent conversion'],
    format='PyTorch FP32',devices=['cpu'],capabilities=['conversion','conditioning-cache'],license='MIT code and weights; authorized target reference required',
    source='https://huggingface.co/myshell-ai/OpenVoiceV2',estimated_mb=150,
    files=[dict(name=f,url='https://huggingface.co/myshell-ai/OpenVoiceV2/resolve/main/'+f) for f in ['converter/config.json','converter/checkpoint.pth']]))
prior=json.loads((ROOT/'benchmarks/catalog.json').read_text()) if (ROOT/'benchmarks/catalog.json').exists() else []
entries += [m for m in prior if m['id'] not in {x['id'] for x in entries}]
(ROOT/'benchmarks/catalog.json').write_text(json.dumps(entries,indent=2,ensure_ascii=False))
print(f"Catalog: {len(entries)} configurations")
