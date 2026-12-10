import atexit
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import threading
import time
import uuid
import psutil
from .hardware import guard, snapshot
from .paths import ROOT, inside, atomic_json
from .registry.models import get, installed
from .processing.dsp import process

class Cancelled(RuntimeError): pass

class Runtime:
    def __init__(self):
        self.lock=threading.RLock();self.process=None;self.key=None;self.log=None
        self.load_seconds=0;self.cancelled=threading.Event();self.last_rss=0
        atexit.register(self.unload)

    def unload(self):
        p=self.process
        self.process=None;self.key=None
        if p:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=3)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
            for pipe in [p.stdin,p.stdout]:
                if pipe:pipe.close()
        if self.log:self.log.close();self.log=None

    def cancel(self):
        self.cancelled.set()
        p=self.process
        if p and p.poll() is None:p.terminate()

    def request(self,msg,timeout=180):
        p=self.process
        if self.cancelled.is_set():raise Cancelled('Cancelled')
        p.stdin.write(json.dumps(msg,ensure_ascii=False)+'\n');p.stdin.flush()
        deadline=time.monotonic()+timeout
        peak=0;cpu=0;start=time.monotonic();swap0=psutil.swap_memory().used
        while time.monotonic()<deadline:
            if self.cancelled.is_set():raise Cancelled('Cancelled')
            try:
                proc=psutil.Process(p.pid);family=[proc]+proc.children(recursive=True)
                peak=max(peak,sum(x.memory_info().rss for x in family))
                cpu=max(cpu,sum(x.cpu_times().user+x.cpu_times().system for x in family))
            except psutil.Error:pass
            if select.select([p.stdout],[],[],0.04)[0]:
                line=p.stdout.readline()
                if not line:raise RuntimeError(f'Worker exited ({p.poll()}); see reports/logs')
                response=json.loads(line)
                if not response['ok']:raise RuntimeError(response['error'])
                self.last_rss=peak/2**20
                return {**response['result'],'worker_peak_rss_mb':peak/2**20,'worker_cpu_lifetime_seconds':cpu,
                        'swap_delta_mb':(psutil.swap_memory().used-swap0)/2**20,'request_seconds':time.monotonic()-start}
            if psutil.virtual_memory().available < 300*2**20:
                self.cancel();raise RuntimeError('Worker stopped: dynamic RAM floor 300 MB')
        self.cancel();raise TimeoutError('Worker timeout')

    def ensure(self,model_id,threads=2):
        if not 1<=threads<=6: raise ValueError('Threads must be between 1 and 6')
        m=get(model_id)
        if not installed(m):raise ValueError('Model is not installed; prepare it first')
        key=(model_id,threads)
        if self.key==key and self.process and self.process.poll() is None:return False
        self.unload();guard();self.cancelled.clear()
        env={**os.environ,'OMP_NUM_THREADS':str(threads),'MKL_NUM_THREADS':str(threads),
             'OPENBLAS_NUM_THREADS':str(threads),'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1',
             'HF_HOME':str(ROOT/'.cache/huggingface'),'TORCH_HOME':str(ROOT/'.cache/torch')}
        if os.environ.get('JVL_OFFLINE')=='1':env['PYTHONPATH']=str(ROOT/'scripts/offline')+os.pathsep+env.get('PYTHONPATH','')
        (ROOT/'reports/logs').mkdir(parents=True,exist_ok=True)
        self.log=(ROOT/'reports/logs'/f'worker-{model_id}.log').open('a')
        self.process=subprocess.Popen([sys.executable,'-m','voice_lab.worker'],cwd=ROOT,env=env,
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True,bufsize=1)
        self.key=key
        try:self.load_seconds=self.request({'op':'load','model':m,'threads':threads})['load_seconds']
        except Exception:self.unload();raise
        return True

    def synthesize(self,text,model_id='sherpa-cadu',voice='',threads=2,speed=1,preset='original',custom=None,segment=True,pause_ms=120,request_id=None):
        if not isinstance(text,str) or not text.strip() or len(text)>12000:raise ValueError('Text must contain 1–12000 characters')
        if not 0.7<=speed<=1.4:raise ValueError('Speed must be between 0.7 and 1.4')
        if not 0<=pause_ms<=2000:raise ValueError('Invalid pause duration')
        with self.lock:
            # Callers with queued jobs check cancellation before entering here.
            self.cancelled.clear()
            before=snapshot();t=time.perf_counter();cold=self.ensure(model_id,threads)
            m=get(model_id);voice=voice or next(iter(m['voices']))
            rid=request_id or uuid.uuid4().hex
            if not rid.isalnum():raise ValueError('Invalid request id')
            path=ROOT/'outputs'/f'{rid}.wav'
            try:
                r=self.request({'op':'synthesize','text':text,'voice':voice,'speed':speed,'path':str(path),'segment':segment,'pause_ms':pause_ms})
                raw=str(path.relative_to(ROOT));dsp={'dsp_seconds':0}
                if preset!='original' or custom is not None:
                    path=path.with_stem(path.stem+'-'+preset)
                    dsp=process(ROOT/raw,path,preset,custom)
                r['chunks']=[str(inside(p,'outputs').relative_to(ROOT)) for p in r['chunks']]
                result={**r,**dsp,'path':str(path.relative_to(ROOT)),'raw_path':raw,'text':text,'id':rid,
                        'model_id':model_id,'voice':voice,'threads':threads,'speed':speed,'preset':preset,
                        'cold':cold,'load_seconds':self.load_seconds if cold else 0,'total_seconds':time.perf_counter()-t,
                        'ram_initial_mb':before['ram_available_mb'],'rtf':r['synthesis_seconds']/r['duration_seconds'],
                        'cold_rtf':(time.perf_counter()-t)/r['duration_seconds'] if cold else None,
                        'first_audio_including_load_seconds':(time.perf_counter()-t-r['synthesis_seconds'])+r['first_audio_seconds'],
                        'timestamp':time.time(),'device':'cpu','audio_cache':False,'version':1}
                atomic_json(ROOT/'outputs'/f'{rid}.json',result)
                return result
            except Exception:
                self.unload();raise

    def health(self):
        return {'loaded':self.key,'worker_alive':bool(self.process and self.process.poll() is None),'local_only':True}

runtime=Runtime()
