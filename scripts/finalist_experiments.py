"""Controlled runtime/thread comparisons, lifecycle, DSP and final repetitions."""
import json
import time
import psutil
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.bench import run,summaries
from voice_lab.runtime import runtime
from voice_lab.processing.dsp import process,PRESETS

def attempt(m,threads=2,repetitions=3):
    exists=[r for r in summaries() if r['model_id']==m and r['threads']==threads and r['repetitions']==repetitions and r['n']>=45]
    if exists:return exists[-1]
    r=run(m,threads=threads,repetitions=repetitions);print(m,threads,r.get('rtf'),r.get('failures'),flush=True);return r

def main():
    result={'controlled':[],'thread_tuning':[],'dsp':[],'segmentation':[],'lifecycle':{}}
    for m in ['piper-cadu-int8','piper-miro-int8','piper-jeff-int8','sherpa-cadu-fp32','sherpa-faber-fp32','sherpa-jeff-fp32']:
        try:result['controlled'].append(attempt(m))
        except Exception as e:result['controlled'].append({'model_id':m,'error':str(e)})
        atomic_json(ROOT/'reports/finalist-experiments.json',result)
    for threads in [1,2,4,6]:
        try:result['thread_tuning'].append(attempt('piper-cadu',threads))
        except Exception as e:result['thread_tuning'].append({'threads':threads,'error':str(e)})
    good=[r for r in result['thread_tuning'] if r.get('n',0)>=45 and 'rtf' in r]
    best=min(good,key=lambda r:r['rtf']['median'])['threads'] if good else 2
    result['best_threads']=best
    result['final_repetitions']=attempt('piper-cadu',best,10)
    text=read_json(ROOT/'benchmarks/corpus.json')[-1]
    for segmented in [False,True]:
        runtime.ensure('piper-cadu',best)
        for i in range(3):result['segmentation'].append(runtime.synthesize(text,'piper-cadu',threads=best,segment=segmented))
    base=runtime.synthesize(read_json(ROOT/'benchmarks/corpus.json')[7],'piper-cadu',threads=best)
    for name in PRESETS:
        if name=='original':continue
        rows=[]
        for i in range(3):
            target=ROOT/'outputs'/f"dsp-{name}-{i}.wav"
            rows.append({'path':str(target.relative_to(ROOT)),**process(ROOT/base['path'],target,name)})
        result['dsp'].append({'preset':name,'source':base['path'],'runs':rows})
    p=psutil.Process(runtime.process.pid);rss=p.memory_info().rss/2**20;idle=p.cpu_percent(interval=2)
    pid=p.pid;runtime.unload();time.sleep(.1)
    result['lifecycle']={'loaded_worker_rss_mb':rss,'idle_worker_cpu_percent':idle,'unloaded_pid':pid,'worker_gone':not psutil.pid_exists(pid),
        'reload':runtime.synthesize('Todos os sistemas estão operacionais.','piper-cadu',threads=best),'audio_cache':False}
    runtime.unload();atomic_json(ROOT/'reports/finalist-experiments.json',result)
    print('FINALIST COMPLETE',best,flush=True)
if __name__=='__main__':main()
