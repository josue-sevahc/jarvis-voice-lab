"""Share one-sentence WAV inode with its own identical chunk after synthesis.

This is storage housekeeping, never audio reuse in inference or benchmark timing.
"""
import hashlib
import os
from voice_lab.paths import ROOT,inside,read_json,atomic_json

saved=0;count=0
for p in (ROOT/'outputs').glob('*.json'):
    r=read_json(p)
    if len(r.get('chunks',[]))!=1 or r.get('preset')!='original':continue
    path=inside(r['raw_path'],'outputs');chunk=inside(r['chunks'][0],'outputs')
    if not path.is_file() or not chunk.is_file() or path.stat().st_ino==chunk.stat().st_ino:continue
    if path.stat().st_size!=chunk.stat().st_size:continue
    if hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(chunk.read_bytes()).digest():continue
    temp=path.with_suffix('.linktmp');os.link(chunk,temp);size=path.stat().st_size;os.replace(temp,path)
    saved+=size;count+=1
atomic_json(ROOT/'reports/storage-dedup.json',{'same_request_single_sentence_pairs':count,'saved_bytes':saved,'synthesis_cache':False})
print(count,round(saved/2**20,1),'MB recovered')
