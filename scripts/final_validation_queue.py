"""Serialize final gates after the bounded Fish retry; no implicit success."""
import os,subprocess,sys,time,json,shutil
from voice_lab.paths import ROOT,read_json,atomic_json
start=time.monotonic()
while True:
 p=ROOT/'reports/logs/fish-optimized.log'
 if p.exists() and 'BOUNDARY:' in p.read_text()[-1500:]:break
 if time.monotonic()-start>1800:raise TimeoutError('Waiting for serialized Fish attempt')
 time.sleep(2)
rows=[]
def stage(name,args,seconds=300):
 atomic_json(ROOT/'reports/closing-status.json',{'active':name,'completed':rows})
 with (ROOT/'reports/logs'/f'closing-{name}.log').open('w') as f:
  p=subprocess.run([sys.executable,'scripts/bounded.py','--seconds',str(seconds),'--',*args],cwd=ROOT,stdout=f,stderr=f)
 rows.append({'stage':name,'exit_code':p.returncode});atomic_json(ROOT/'reports/closing-status.json',{'active':None,'completed':rows});print(name,p.returncode,flush=True)
 return p.returncode
stage('training-variants',[sys.executable,'scripts/quantize_training.py'])
stage('conversion-corpus',[sys.executable,'scripts/conversion_benchmark.py'])
stage('asr-additional',[sys.executable,'scripts/evaluate_asr.py'],600)
stage('asr-analysis',[sys.executable,'scripts/asr_analysis.py'])
stage('inventory',[sys.executable,'scripts/artifact_inventory.py'])
stage('matrix',[sys.executable,'scripts/final_report.py'])
stage('candidate-matrix',[sys.executable,'scripts/candidate_matrix.py'])
stage('tests',[sys.executable,'-m','pytest','-q'])
stage('studio-stop',[sys.executable,'scripts/studio.py','stop'])
stage('studio-start',[sys.executable,'scripts/studio.py','start'])
stage('ui',[sys.executable,'scripts/ui_check.py'])
stage('api',[sys.executable,'scripts/verify_final_api.py'])
# JVL-01R1: assessments, presets and datasets are user evidence; never bulk-clean them.
sibling=ROOT.parent/'jarvis';env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}
head=subprocess.check_output(['git','-C',str(sibling),'rev-parse','HEAD'],env=env,text=True).strip();status=subprocess.check_output(['git','-C',str(sibling),'status','--porcelain=v1'],env=env,text=True)
original=(ROOT/'reports/jarvis-head-before.txt').read_text().strip();original_status=(ROOT/'reports/jarvis-status-before.txt').read_text()
validation={'tests_passed':next(r['exit_code'] for r in rows if r['stage']=='tests')==0,'ui_passed':read_json(ROOT/'reports/ui-validation.json').get('status')=='PASS' and next(r['exit_code'] for r in rows if r['stage']=='ui')==0,'api_passed':next(r['exit_code'] for r in rows if r['stage']=='api')==0,'jarvis_preserved':head==original and status==original_status,'jarvis_head':head,'python_client_wav_bytes':(ROOT/'outputs/integration-python.wav').stat().st_size,'rust_client_wav_bytes':(ROOT/'outputs/integration-rust.wav').stat().st_size,'stages':rows,'human_validated':False,'timestamp':time.time()}
atomic_json(ROOT/'reports/final-validation.json',validation);print('Validation',validation['tests_passed'],validation['ui_passed'],validation['api_passed'],validation['jarvis_preserved'])
