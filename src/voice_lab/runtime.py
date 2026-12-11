import atexit
import hashlib
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import threading
import time
import uuid
import psutil
from .hardware import guard, snapshot
from .paths import ROOT, inside, atomic_json,read_json
from .registry.models import get, installed
from .processing.dsp import process
from .controls import controls_for_model,normalize_controls

class Cancelled(RuntimeError): pass

class Runtime:
    def __init__(self):
        self.lock=threading.RLock();self.process=None;self.key=None;self.log=None
        self.load_seconds=0;self.cancelled=threading.Event();self.last_rss=0;self.progress_path=None;self.external_cancel=None;self.buffer='';self.lease=None
        atexit.register(self.unload)

    def unload(self):
        p=self.process
        self.process=None;self.key=None
        if p:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
            for pipe in [p.stdin,p.stdout]:
                if pipe:pipe.close()
        if self.log:self.log.close();self.log=None
        if self.lease:
            fcntl.flock(self.lease,fcntl.LOCK_UN);self.lease.close();self.lease=None

    def cancel(self):
        self.cancelled.set()
        p=self.process
        if p and p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass

    def request(self,msg,timeout=180):
        p=self.process
        if self.cancelled.is_set():raise Cancelled('Cancelled')
        p.stdin.write(json.dumps(msg,ensure_ascii=False)+'\n');p.stdin.flush()
        deadline=time.monotonic()+timeout
        peak=0;cpu=0;start=time.monotonic();swap0=psutil.swap_memory().used
        try:
            ct=psutil.Process(p.pid).cpu_times();cpu0=ct.user+ct.system
        except psutil.Error:cpu0=0
        while time.monotonic()<deadline:
            if self.cancelled.is_set() or (self.external_cancel and self.external_cancel.is_set()):
                self.cancel();raise Cancelled('Cancelled')
            try:
                proc=psutil.Process(p.pid);family=[proc]+proc.children(recursive=True)
                peak=max(peak,sum(x.memory_info().rss for x in family))
                cpu=max(cpu,sum(x.cpu_times().user+x.cpu_times().system for x in family))
            except psutil.Error:pass
            if '\n' in self.buffer or select.select([p.stdout],[],[],0.04)[0]:
                if '\n' not in self.buffer:
                    chunk=os.read(p.stdout.fileno(),65536)
                    if not chunk:raise RuntimeError(f'Worker exited ({p.poll()}); see reports/logs')
                    self.buffer+=chunk.decode('utf-8')
                    if '\n' not in self.buffer:continue
                line,self.buffer=self.buffer.split('\n',1)
                response=json.loads(line)
                if response.get('event')=='chunk':
                    if self.progress_path:
                        from .paths import read_json
                        chunks=read_json(self.progress_path,[])
                        chunks.append({**response,'path':str(inside(response['path'],'outputs').relative_to(ROOT))})
                        atomic_json(self.progress_path,chunks)
                    continue
                if not response['ok']:raise RuntimeError(response['error'])
                self.last_rss=peak/2**20
                return {**response['result'],'worker_peak_rss_mb':peak/2**20,'worker_cpu_lifetime_seconds':cpu,
                        'runtime_tree_peak_rss_mb':peak/2**20+psutil.Process().memory_info().rss/2**20,
                        'worker_cpu_seconds':max(0,cpu-cpu0),'worker_cpu_percent_one_core':max(0,cpu-cpu0)/max(.001,time.monotonic()-start)*100,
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
        self.unload();guard(ram_mb=m.get('load_ram_mb',550));self.cancelled.clear()
        lease=(ROOT/'.cache/runtime.lock').open('a')
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            lease.close();raise RuntimeError('Another laboratory process owns the neural worker; finish or cancel its experiment first')
        self.lease=lease
        env={**os.environ,'OMP_NUM_THREADS':str(threads),'MKL_NUM_THREADS':str(threads),
             'OPENBLAS_NUM_THREADS':str(threads),'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1',
             'HF_HOME':str(ROOT/'.cache/huggingface'),'TORCH_HOME':str(ROOT/'.cache/torch')}
        if os.environ.get('JVL_OFFLINE')=='1':env['PYTHONPATH']=str(ROOT/'scripts/offline')+os.pathsep+env.get('PYTHONPATH','')
        (ROOT/'reports/logs').mkdir(parents=True,exist_ok=True)
        self.log=(ROOT/'reports/logs'/f'worker-{model_id}.log').open('a')
        self.process=subprocess.Popen([sys.executable,'-m','voice_lab.worker'],cwd=ROOT,env=env,
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True,bufsize=1,start_new_session=True)
        self.buffer=''
        self.key=key
        try:self.load_seconds=self.request({'op':'load','model':m,'threads':threads})['load_seconds']
        except Exception:self.unload();raise
        return True

    def synthesize(self,text,model_id='sherpa-cadu',voice='',threads=2,speed=1,preset='original',custom=None,segment=True,pause_ms=120,request_id=None,reference=None,cancel_event=None,pronunciation_mode="original",seed=42,temperature=None,top_p=None,top_k=None,repetition_penalty=None,exaggeration=None):
        if not isinstance(text,str) or not text.strip() or len(text)>12000:raise ValueError('Text must contain 1–12000 characters')
        if not 0.7<=speed<=1.4:raise ValueError('Speed must be between 0.7 and 1.4')
        if not 0<=pause_ms<=2000:raise ValueError('Invalid pause duration')
        from .pronunciation import transform
        pronunciation=transform(text,pronunciation_mode,model_id)
        engine_text=pronunciation['engine_text']
        matrix=controls_for_model(model_id)
        requested={'threads':threads,'segment':segment,'pause_ms':pause_ms}
        if matrix['seed']['supported']:requested['seed']=seed
        for name,value in {'temperature':temperature,'top_p':top_p,'top_k':top_k,'repetition_penalty':repetition_penalty,'exaggeration':exaggeration}.items():
            if value is not None:requested[name]=value
        effective_parameters=normalize_controls(model_id,requested)
        if reference:
            from .references import authorized
            reference=str(authorized(reference)[0])
        with self.lock:
            # Callers with queued jobs check cancellation before entering here.
            self.cancelled.clear();self.external_cancel=cancel_event
            if cancel_event and cancel_event.is_set():raise Cancelled('Cancelled before execution')
            before=snapshot();t=time.perf_counter();cold=self.ensure(model_id,threads)
            m=get(model_id);voice=voice or next(iter(m['voices']))
            rid=request_id or uuid.uuid4().hex
            if not rid.isalnum():raise ValueError('Invalid request id')
            self.progress_path=ROOT/'reports/progress'/f'{rid}.json'
            atomic_json(self.progress_path,[])
            path=ROOT/'outputs'/f'{rid}.wav'
            try:
                r=self.request({'op':'synthesize','text':engine_text,'seed':seed,'voice':voice,'speed':speed,'path':str(path),
                                'segment':segment,'pause_ms':pause_ms,'reference':reference,'emit_chunks':True,'parameters':effective_parameters})
                raw=str(path.relative_to(ROOT));dsp={'dsp_seconds':0}
                if preset!='original' or custom is not None:
                    path=path.with_stem(path.stem+'-'+preset)
                    dsp=process(ROOT/raw,path,preset,custom)
                r['chunks']=[str(inside(p,'outputs').relative_to(ROOT)) for p in r['chunks']]
                conditioning_meta=r.get('conditioning',{})
                last_segment=(conditioning_meta.get('segments') or [conditioning_meta])[-1]
                result={**r,**dsp,'path':str(path.relative_to(ROOT)),'raw_path':raw,'text':text,'id':rid,
                        'model_id':model_id,'voice':voice,'threads':threads,'speed':speed,'preset':preset,
                        **pronunciation,'seed':seed,'reference':str(Path(reference).relative_to(ROOT)) if reference else None,'custom':custom,'pause_ms':pause_ms,'segment':segment,
                        'cold':cold,'load_seconds':self.load_seconds if cold else 0,'total_seconds':time.perf_counter()-t,
                        'ram_initial_mb':before['ram_available_mb'],'rtf':r['synthesis_seconds']/r['duration_seconds'],
                        'cold_rtf':(time.perf_counter()-t)/r['duration_seconds'] if cold else None,
                        'first_audio_including_load_seconds':(time.perf_counter()-t-r['synthesis_seconds'])+r['first_chunk_available_seconds'],
                        'effective_parameters':effective_parameters,'parameter_support':matrix,
                        'conditioning_seconds':last_segment.get('conditioning_seconds'),'eos':last_segment.get('stopped'),
                        'generated_tokens':last_segment.get('generated_tokens'),
                        'audio_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'parameters_sha256':hashlib.sha256(json.dumps(effective_parameters,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                        'timestamp':time.time(),'device':'cpu','audio_cache':False,'cache_hit':False,'version':2}
                from .anomalies import scan
                result['anomalies']=scan(result)['flags']
                atomic_json(ROOT/'outputs'/f'{rid}.json',result)
                return result
            except Exception:
                self.unload();raise
            finally:self.external_cancel=None;self.progress_path=None

    def health(self):
        return {'loaded':self.key,'worker_alive':bool(self.process and self.process.poll() is None),'local_only':True}

    def convert(self,source,reference,threads=2,tau=.3,seed=42,cancel_event=None):
        from .references import authorized
        if not .1<=tau<=.5:raise ValueError('Tau must be 0.1–0.5')
        source=inside(source,'outputs');reference,authorization=authorized(reference)
        metadata=read_json(source.with_suffix('.json'),{})
        if not metadata:
            # DSP WAVs have a preset suffix; their metadata retain the request ID.
            candidate=source.stem.split('-')[0]
            if len(candidate)==32 and candidate.isalnum():
                metadata=read_json(ROOT/'outputs'/f'{candidate}.json',{})
                if metadata.get('path')!=str(source.relative_to(ROOT)):metadata={}
        with self.lock:
            self.cancelled.clear();self.external_cancel=cancel_event
            if cancel_event and cancel_event.is_set():raise Cancelled('Cancelled before conversion')
            t=time.perf_counter();cold=self.ensure('openvoice-v2',threads)
            rid=uuid.uuid4().hex;target=ROOT/'outputs'/f'{rid}.wav'
            try:
                r=self.request({'op':'convert','seed':seed,'source':str(source),'reference':str(reference),'path':str(target),'tau':tau},timeout=240)
                result={**r,'id':rid,'path':str(target.relative_to(ROOT)),'raw_path':str(source.relative_to(ROOT)),
                        'model_id':'openvoice-v2','voice':authorization['id'],'threads':threads,'preset':'original','text':metadata.get('text','Conversão autorizada'),
                        'reference':str(reference.relative_to(ROOT)),'reference_sha256':authorization['sha256'],'source_id':metadata.get('id'),'source_model_id':metadata.get('model_id'),'seed':seed,'tau':tau,'synthesis_type':'voice-conversion','original_text':metadata.get('original_text',metadata.get('text','Conversão autorizada')),'engine_text':metadata.get('engine_text',metadata.get('text','Conversão autorizada')),'cold':cold,'load_seconds':self.load_seconds if cold else 0,
                        'rtf':r['conversion_seconds']/r['duration_seconds'],'total_seconds':time.perf_counter()-t,
                        'first_audio_seconds':r['conversion_seconds']+r['conditioning_seconds'],'timestamp':time.time(),'audio_cache':False}
                from .anomalies import scan
                result['anomalies']=scan(result)['flags']
                atomic_json(ROOT/'outputs'/f'{rid}.json',result);return result
            except Exception:self.unload();raise
            finally:self.external_cancel=None

runtime=Runtime()
