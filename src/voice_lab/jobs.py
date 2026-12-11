from concurrent.futures import ThreadPoolExecutor
import os
import threading
import time
import uuid
from .paths import ROOT,atomic_json,read_json,inside
from .runtime import runtime,Cancelled

class Jobs:
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='lab-job')
        self.jobs={};self.events={};self.active=None;self.lock=threading.RLock()
        self.directory=inside(os.environ.get('JVL_JOB_AREA','reports/jobs'));self.directory.mkdir(parents=True,exist_ok=True)
        for path in self.directory.glob('*.json'):
            data=read_json(path)
            if data['status'] in ['queued','running']:
                data.update(status='interrupted',error='Service restarted; retry explicitly');atomic_json(path,data)
            self.jobs[data['id']]=data

    def persist(self,job):atomic_json(self.directory/f"{job['id']}.json",job)

    def submit(self,kind,fn):
        with self.lock:
            if sum(j['status'] in ['queued','running'] for j in self.jobs.values())>=8:raise ValueError('Queue full (8 jobs)')
            jid=uuid.uuid4().hex;event=threading.Event();event.job_id=jid;self.events[jid]=event
            job={'id':jid,'kind':kind,'status':'queued','created':time.time(),'progress':0}
            self.jobs[jid]=job;self.persist(job)
        def progress(done,total):
            job.update(progress=round(100*done/max(1,total),1),done=done,total=total);self.persist(job)
        def run():
            if event.is_set():return
            with self.lock:self.active=jid;job.update(status='running',started=time.time());self.persist(job)
            try:
                result=fn(progress,event)
                if event.is_set():raise Cancelled('Cancelled')
                job.update(status='complete',result=result,progress=100)
            except Cancelled as e:job.update(status='cancelled',error=str(e))
            except Exception as e:job.update(status='cancelled' if event.is_set() else 'failed',error=f'{type(e).__name__}: {e}')
            finally:
                with self.lock:
                    self.active=None;job['finished']=time.time();self.persist(job)
        self.pool.submit(run)
        return {'id':jid,'status':'queued'}

    def cancel(self,jid):
        with self.lock:
            if jid not in self.jobs:raise ValueError('Unknown job')
            job=self.jobs[jid]
            if job['status'] not in ['running','queued']:return job
            self.events[jid].set()
            if self.active==jid:runtime.cancel()
            job.update(status='cancelled',finished=time.time());self.persist(job)
            return job

jobs=Jobs()
