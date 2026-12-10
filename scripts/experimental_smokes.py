"""Isolated real tests; official weights and a licensed synthetic reference only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time
import uuid
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.hardware import guard
from voice_lab.runtime import runtime
from voice_lab.references import authorized
from voice_lab.processing.dsp import analyze

def reference():
    data=read_json(ROOT/'datasets/synthetic-kokoro/manifest.json')
    row=next((r for r in data['clips'] if r['seconds']>=4),data['clips'][0])
    ref=row['authorization']['path'];authorized(ref)
    return ref,row['text']

def openvoice():
    guard(ram_mb=2000);ref,_=reference();rows=[]
    sources={}
    for p in (ROOT/'outputs').glob('*.json'):
        r=read_json(p)
        if r.get('model_id') in ['piper-cadu','sherpa-kokoro'] and 3<r.get('duration_seconds',0)<7 and r.get('preset')=='original':
            sources.setdefault(r['model_id'],r)
    for model,source in sources.items():
        for i in range(3):
            r=runtime.convert(source['path'],ref);rows.append(r)
            atomic_json(ROOT/'reports/openvoice.json',{'status':'PASS','reference':ref,'sources':list(sources),'rows':rows,'human_validated':False})
            print('OPENVOICE',model,i,r['rtf'],r['conditioning_seconds'],r['worker_peak_rss_mb'],flush=True)
    runtime.unload()

def chatterbox():
    guard(ram_mb=3200);ref,_=reference()
    rows=[]
    for i in range(3):
        r=runtime.synthesize('Às suas ordens, senhor.','chatterbox-onnx-q4',reference=ref)
        rows.append(r);atomic_json(ROOT/'reports/chatterbox.json',{'status':'SMOKE_PASS','variant':'multilingual ONNX Q4, NOT PT-BR V3','reference':ref,'rows':rows,'human_validated':False})
        print('CHATTERBOX',i,r['rtf'],r['worker_peak_rss_mb'],flush=True)
    from voice_lab.bench import run
    # Bounded principal corpus; individual overlong generations reject truncation.
    result=run('chatterbox-onnx-q4',repetitions=3,reference=ref)
    d=read_json(ROOT/'reports/chatterbox.json');d['benchmark']=result;atomic_json(ROOT/'reports/chatterbox.json',d)
    runtime.unload()

def qwen():
    guard(ram_mb=3000,disk_mb=350);ref,transcript=reference();rows=[]
    binary=ROOT/'external/qwen3-tts.cpp/build/qwen3-tts-cli';models=ROOT/'models/qwen3-tts-gguf'
    for i in range(3):
        path=ROOT/'outputs'/f'qwen-{uuid.uuid4().hex}.wav';log=ROOT/'reports/logs'/f'qwen-{i}.log';t=time.perf_counter()
        args=[str(binary),'-m',str(models),'-t','Às suas ordens, senhor.','-l','pt','-j','2','--temperature','0','--max-tokens','180','-r',str(ROOT/ref),'-o',str(path)]
        with log.open('w') as f:
            p=subprocess.run(args,env={**os.environ,'QWEN3_TTS_BACKEND':'cpu','QWEN3_TTS_LOW_MEM':'1'},cwd=ROOT,stdout=f,stderr=f,timeout=240)
        if p.returncode or not path.exists():raise RuntimeError(f'Qwen exit {p.returncode}; see {log.relative_to(ROOT)}')
        audio=analyze(path);elapsed=time.perf_counter()-t
        row={**audio,'id':path.stem,'path':str(path.relative_to(ROOT)),'model_id':'qwen3-tts-cpp-q8','voice':'authorized-reference','reference':ref,
             'text':'Às suas ordens, senhor.','preset':'original','total_seconds':elapsed,'rtf':elapsed/audio['duration_seconds'],
             'cold':True,'load_included':True,'timestamp':time.time(),'notes':'CLI cold invocation; no warm-worker claim','audio_cache':False}
        rows.append(row);atomic_json(path.with_suffix('.json'),row)
        atomic_json(ROOT/'reports/qwen.json',{'status':'SMOKE_PASS','variant':'TeALO 0.6B Q8 GGUF via predict-woo C++ CPU','rows':rows,'human_validated':False})
        print('QWEN',i,elapsed,row['rtf'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',choices=['openvoice','chatterbox','qwen']);a=p.parse_args()
    try:globals()[a.candidate]()
    except Exception as e:
        path=ROOT/'reports'/f'{a.candidate}-failure.json';atomic_json(path,{'status':'FAILED_ATTEMPT','error':str(e),'timestamp':time.time()});raise
    finally:runtime.unload()
