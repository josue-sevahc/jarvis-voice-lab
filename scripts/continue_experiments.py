"""Stage sequencing: wait for ongoing Kokoro battery, then never overlap neural jobs."""
import os
from pathlib import Path
import subprocess
import sys
import time
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.bench import summaries

expected={('sherpa-kokoro',v) for v in ['pm_alex','pm_santa','pf_dora']}|{(m,v) for m in ['kokoro-onnx-int8','kokoro-onnx-fp32'] for v in ['pm_alex','pm_santa']}
start=time.monotonic()
while not expected.issubset({(r['model_id'],r['voice']) for r in summaries()}):
    if time.monotonic()-start>3600:raise TimeoutError('Kokoro battery not complete after one hour')
    time.sleep(2)
time.sleep(2)
stages=[('finalists',900,['scripts/finalist_experiments.py']),('native',400,['scripts/reproduce_native.py']),
        ('openvoice',300,['scripts/experimental_smokes.py','openvoice']),('chatterbox',1500,['scripts/experimental_smokes.py','chatterbox']),
        ('qwen',750,['scripts/experimental_smokes.py','qwen']),('piper-training',360,['scripts/train_piper.py','train'])]
records=[]
for name,seconds,args in stages:
    atomic_json(ROOT/'reports/stage2-status.json',{'active':name,'completed':records})
    log=ROOT/'reports/logs'/f'stage2-{name}.log'
    with log.open('w') as f:
        p=subprocess.run([sys.executable,'scripts/bounded.py','--seconds',str(seconds),'--',sys.executable,*args],cwd=ROOT,stdout=f,stderr=f)
    records.append({'stage':name,'exit_code':p.returncode,'log':str(log.relative_to(ROOT))})
    print(name,p.returncode,flush=True)
    atomic_json(ROOT/'reports/stage2-status.json',{'active':None,'completed':records})
print('STAGE2 COMPLETE',flush=True)
