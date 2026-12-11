"""A serial dependency barrier, never compete with the matched XTTS worker."""
import time,subprocess,sys
from voice_lab.paths import ROOT
start=time.monotonic();log=ROOT/'reports/logs/xtts-matched-r1.log'
while 'BOUNDARY:' not in (log.read_text()[-1200:] if log.exists() else ''):
    if time.monotonic()-start>420:raise TimeoutError('Matched XTTS still active; no competing inference started')
    time.sleep(1)
for name,script,seconds in [('training-r1','scripts/training_r1_check.py',600),('asr-r1-final','scripts/asr_r1.py',240)]:
    with (ROOT/'reports/logs'/f'{name}.log').open('w') as output:
        proc=subprocess.run([sys.executable,'scripts/bounded.py','--seconds',str(seconds),'--',sys.executable,script],cwd=ROOT,stdout=output,stderr=output)
        if proc.returncode:raise RuntimeError(f'{name} failed; inspect its report/log before continuing')
    print(name,'PASS',flush=True)
