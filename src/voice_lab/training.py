"""Fixed, bounded laboratory actions. No arbitrary command executor."""
import os,re,signal,subprocess,sys,time
from .paths import ROOT,inside,read_json
from .hardware import guard

def locations(dataset='synthetic-kokoro'):
    if not isinstance(dataset,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,64}',dataset):raise ValueError('Invalid prepared dataset name')
    data=inside(ROOT/'datasets'/dataset,'datasets')
    if not (data/'manifest.json').exists():raise ValueError('Prepare a validated dataset first')
    out=inside(ROOT/'outputs'/('piper-training' if dataset=='synthetic-kokoro' else 'piper-training-'+dataset),'outputs')
    model_id='piper-training-smoke' if dataset=='synthetic-kokoro' else 'piper-trained-'+dataset
    return data,out,model_id

def run_action(action,cancel,progress,dataset='synthetic-kokoro',steps=4):
    actions={'smoke':['scripts/train_piper.py','train','--compact'],
             'resume':['scripts/train_piper.py','train','--compact','--resume'],
             'export':['scripts/export_training.py'],
             'variants':['scripts/quantize_training.py']}
    if action not in actions:raise ValueError('Unknown training action')
    data,_,_=locations(dataset)
    if type(steps) is not int or not 4<=steps<=8:raise ValueError('Experimental manual optimization steps: 4–8')
    if action in ['smoke','resume'] and len(read_json(data/'manifest.json')['clips'])<4:raise ValueError('Training smoke requires at least four validated clips')
    actions[action]+=['--dataset',dataset]
    if action in ['smoke','resume']:actions[action]+=['--steps',str(steps)]
    from .runtime import runtime
    runtime.unload();guard(ram_mb=1800,disk_mb=650 if action in ['smoke','resume'] else 150)
    logfile=ROOT/'reports/logs'/f'training-ui-{action}.log'
    args=[sys.executable,'scripts/bounded.py','--seconds','300','--',sys.executable,*actions[action]]
    with logfile.open('w') as log:
        proc=subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=log,start_new_session=True)
        started=time.monotonic()
        try:
            while proc.poll() is None:
                if cancel.is_set():raise InterruptedError('Training action cancelled')
                progress(0,1)  # Indeterminate until the bounded subprocess finishes; no time-as-training progress.
                if time.monotonic()-started>330:raise TimeoutError('Training action timed out')
                time.sleep(.25)
            if proc.returncode:raise RuntimeError(f'Action exit {proc.returncode}; see {logfile.relative_to(ROOT)}')
            return {'status':'EXECUTED','action':action,'log':str(logfile.relative_to(ROOT)),'quality_homologated':False}
        finally:
            if proc.poll() is None:
                import psutil
                children=psutil.Process(proc.pid).children(recursive=True)
                for child in reversed(children):
                    try:child.terminate()
                    except psutil.NoSuchProcess:pass
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
