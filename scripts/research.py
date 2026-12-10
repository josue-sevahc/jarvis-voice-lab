"""Bounded, parallel public metadata collection, persisted before decisions."""
import concurrent.futures
import json
import time
import requests
from voice_lab.paths import ROOT, atomic_json

MODELS=["ResembleAI/Chatterbox-Multilingual-pt-br","onnx-community/chatterbox-multilingual-ONNX",
        "coqui/XTTS-v2","Cataldir/F5-TTS-pt-br","Qwen/Qwen3-TTS-12Hz-0.6B-Base",
        "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign","fishaudio/s2-pro","myshell-ai/OpenVoiceV2",
        "hexgrad/Kokoro-82M","rhasspy/piper-voices"]
def fetch(repo):
    try:
        r=requests.get(f"https://huggingface.co/api/models/{repo}?blobs=true",timeout=40)
        if r.status_code!=200:return {'repo':repo,'status':r.status_code,'measured_inference':False}
        d=r.json();files=[{'name':f['rfilename'],'bytes':f.get('size',f.get('lfs',{}).get('size',0)),'sha256':f.get('lfs',{}).get('sha256')} for f in d.get('siblings',[])]
        out={'repo':repo,'revision':d.get('sha'),'license':d.get('cardData',{}).get('license'),'files':files,'gated':d.get('gated'),
             'total_bytes':sum(f['bytes'] or 0 for f in files),'measured_inference':False,'retrieved':time.time()}
        card=requests.get(f"https://huggingface.co/{repo}/raw/main/README.md",timeout=30)
        p=ROOT/'external/model-cards'/repo.replace('/','--');p.mkdir(parents=True,exist_ok=True)
        if card.status_code==200:(p/'README.md').write_text(card.text)
        return out
    except Exception as e:return {'repo':repo,'error':str(e),'measured_inference':False}

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    rows=list(pool.map(fetch,MODELS))
atomic_json(ROOT/'reports/candidate-research.json',rows)
for r in rows:
    print(r['repo'],r.get('status',200),r.get('license'),round(r.get('total_bytes',0)/2**30,2),'GiB',[(f['name'],round((f['bytes'] or 0)/2**20)) for f in r.get('files',[]) if (f['bytes'] or 0)>100*2**20])
