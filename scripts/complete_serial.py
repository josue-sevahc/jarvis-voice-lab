"""Final bounded serial inference; checkpoints skip already successful rows."""
import subprocess,sys
from voice_lab.paths import ROOT,read_json,atomic_json
stages=[('fish',300,['scripts/fish_smoke.py']),('native-kokoro',900,['scripts/phase3_bench.py']),('asr',1000,['scripts/evaluate_asr.py'])]
rows=[]
for name,secs,args in stages:
 atomic_json(ROOT/'reports/final-stages.json',{'active':name,'completed':rows})
 with (ROOT/'reports/logs'/f'final-{name}.log').open('w') as f:p=subprocess.run([sys.executable,'scripts/bounded.py','--seconds',str(secs),'--',sys.executable,*args],stdout=f,stderr=f)
 rows.append({'stage':name,'exit_code':p.returncode});atomic_json(ROOT/'reports/final-stages.json',{'active':None,'completed':rows});print(name,p.returncode,flush=True)
