"""Resumable serial validations after the primary battery."""
import subprocess,sys
from voice_lab.paths import ROOT,read_json,atomic_json
stages=[('training',420,['scripts/train_piper.py','train']),('export',300,['scripts/export_training.py']),('additional-bench',1000,['scripts/phase3_bench.py']),('asr',1500,['scripts/evaluate_asr.py']),('offline',180,['scripts/offline_check.py'])]
rows=read_json(ROOT/'reports/phase3-status.json',{}).get('completed',[])
for name,secs,args in stages:
 if any(r['stage']==name and r['exit_code']==0 for r in rows):continue
 atomic_json(ROOT/'reports/phase3-status.json',{'active':name,'completed':rows})
 log=ROOT/'reports/logs'/f'phase3-{name}.log'
 with log.open('w') as f:p=subprocess.run([sys.executable,'scripts/bounded.py','--seconds',str(secs),'--',sys.executable,*args],stdout=f,stderr=f,cwd=ROOT)
 rows.append({'stage':name,'exit_code':p.returncode,'log':str(log.relative_to(ROOT))})
 atomic_json(ROOT/'reports/phase3-status.json',{'active':None,'completed':rows});print(name,p.returncode,flush=True)
