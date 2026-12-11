"""Reclaim only reproducible local build intermediates after successful linkage."""
from pathlib import Path
import shutil,time
from voice_lab.paths import ROOT,atomic_json
from voice_lab.registry.models import sha256
base=ROOT/'external/qwentts.cpp/build-vulkan'
if not (base/'qwen-tts').exists() or not (base/'libggml-vulkan.so').exists():raise RuntimeError('Successful final binaries required before cleanup')
kept=[];retired=[]
for p in base.iterdir():
 if p.is_file() and (p.name=='qwen-tts' or (p.name.startswith('lib') and '.so' in p.name)):
  kept.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha256(p)});continue
 size=sum(x.stat().st_size for x in p.rglob('*') if x.is_file()) if p.is_dir() else p.stat().st_size
 retired.append({'path':str(p.relative_to(ROOT)),'bytes':size})
 if p.is_dir():shutil.rmtree(p)
 else:p.unlink()
atomic_json(ROOT/'reports/build-artifacts.json',{'kept':kept,'removed_reproducible_intermediates':retired,'recovered_bytes':sum(r['bytes'] for r in retired),'reason':'Disk budget for final Fish codec; source and build scripts retained, compute binaries unchanged'})
print('Recovered',round(sum(r['bytes'] for r in retired)/2**20),'MiB')
