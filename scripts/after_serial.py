import time,sys,subprocess
from voice_lab.paths import ROOT,read_json
start=time.monotonic()
while True:
 d=read_json(ROOT/'reports/final-stages.json',{})
 if d.get('active') is None and len(d.get('completed',[]))>=3:break
 if time.monotonic()-start>1800:raise TimeoutError('Previous serial queue not complete')
 time.sleep(2)
with (ROOT/'reports/logs/fish-optimized.log').open('w') as f:p=subprocess.run([sys.executable,'scripts/bounded.py','--seconds','300','--',sys.executable,'scripts/fish_smoke.py'],stdout=f,stderr=f)
print('Fish optimized exit',p.returncode)
