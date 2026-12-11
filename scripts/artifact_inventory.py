"""Hash local artifacts and reconcile pinned extra-source download manifests."""
import time
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.registry.models import catalog,sha256
import fcntl
manifest=read_json(ROOT/'reports/downloads.json',{})
extras=read_json(ROOT/'reports/additional-candidates.json',[])
for folder,repo in [('fish-speech-1.5','fishaudio/fish-speech-1.5'),('qwen-voicedesign','Serveurperso/Qwen3-TTS-GGUF')]:
 meta=next(r for r in extras if r['repo']==repo)
 for p in (ROOT/'models'/folder).glob('*'):
  if not p.is_file() or p.suffix=='.part':continue
  key=str(p.relative_to(ROOT))
  if key not in manifest:
   assert any(x['name']==p.name and x['bytes']==p.stat().st_size for x in meta['files'])
   manifest[key]={'url':f"https://huggingface.co/{repo}/resolve/{meta['revision']}/{p.name}",'sha256':sha256(p),'bytes':p.stat().st_size,'digest_source':'local TOFU; source revision and expected upstream size reconciled after concurrent downloader manifest race','reconciled':time.time()}
with (ROOT/'reports/downloads.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);current=read_json(ROOT/'reports/downloads.json',{});current.update(manifest);atomic_json(ROOT/'reports/downloads.json',current)
rows=[]
for p in sorted((ROOT/'models').rglob('*')):
 if not p.is_file() or p.suffix=='.part':continue
 if p.name.endswith('.npy') and 'embeddings' in p.parts:continue
 key=str(p.relative_to(ROOT));owners=[m['id'] for m in catalog() if p.is_relative_to(__import__('pathlib').Path(m['path']))]
 rows.append({'path':key,'bytes':p.stat().st_size,'sha256':sha256(p),'catalog_ids':owners,'download_source':manifest.get(key),'external_existing_jarvis':False})
# Include catalogued trained exports under outputs, without scanning private datasets.
known={r['path'] for r in rows}
for m in catalog():
 p=__import__('pathlib').Path(m['path'])/m['model']
 if p.is_file() and p.is_relative_to(ROOT/'outputs') and str(p.relative_to(ROOT)) not in known:
  key=str(p.relative_to(ROOT));rows.append({'path':key,'bytes':p.stat().st_size,'sha256':sha256(p),'catalog_ids':[m['id']],'external_existing_jarvis':False,'source':'local experimental training; see training/export/variant reports'});known.add(key)
# Do not hash the sibling tree or rewrite any installed model; only requested
# read-only reused model files get explicit model hashes.
for m in catalog():
 p=__import__('pathlib').Path(m['path'])/m['model']
 if m['runtime']!='espeak' and p.exists() and not p.is_relative_to(ROOT):rows.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha256(p),'catalog_ids':[m['id']],'external_existing_jarvis':True,'scope':'requested installed voice weights only, read-only'})
atomic_json(ROOT/'reports/artifact-inventory.json',{'created':time.time(),'artifacts':rows,'hash_trust':'Local TOFU unless downloads manifest records upstream pinned SHA; no blanket authenticity claim'})
print('Artifact inventory',len(rows),'files')
