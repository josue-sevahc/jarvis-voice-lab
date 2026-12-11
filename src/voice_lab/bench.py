import csv
import statistics
import time
import uuid
from pathlib import Path
import numpy as np
from .runtime import runtime, Cancelled
from .paths import ROOT, read_json, atomic_json

def summarize(rows):
    good=[r for r in rows if 'error' not in r and not r.get('cold')]
    result={'n':len(good),'failures':sum('error' in r for r in rows),'human_validated':False}
    for key in ['rtf','synthesis_seconds','first_audio_seconds','worker_peak_rss_mb','runtime_tree_peak_rss_mb','worker_cpu_seconds','dsp_seconds','total_seconds']:
        values=[r[key] for r in good if key in r]
        if values:result[key]={'median':statistics.median(values),'p95':float(np.percentile(values,95)),'min':min(values),'max':max(values),'stdev':statistics.stdev(values) if len(values)>1 else 0,'n':len(values)}
    # Eligibility is deliberately provisional; continuous playback + human gate remains.
    if good:
        rtf=result['rtf']['p95'];lat=result['first_audio_seconds']['p95'];rss=result['worker_peak_rss_mb']['max']
        result['classification']='DAILY_CANDIDATE' if rtf<=0.8 and lat<=1.5 and rss<=2048 and not result['failures'] else 'EXPERIMENTAL' if rtf<=2 else 'OFFLINE_BATCH'
    return result

def run(model_id,voice='',threads=2,repetitions=3,limit=0,progress=None,cancel=None,reference=None):
    if not 1<=repetitions<=20:raise ValueError('Invalid repetitions')
    corpus=read_json(ROOT/'benchmarks/corpus.json')[:limit or None]
    bid=f'{model_id}-{voice or "default"}-{threads}t-{uuid.uuid4().hex[:8]}'
    target=ROOT/'reports/raw'/bid;target.mkdir(parents=True,exist_ok=True)
    runtime.unload();rows=[]
    t=time.time()
    for index,text in enumerate([corpus[0]]+[x for x in corpus for _ in range(repetitions)]):
        if cancel and cancel.is_set():raise Cancelled('Benchmark cancelled')
        try:
            r=runtime.synthesize(text,model_id,voice,threads,reference=reference,cancel_event=cancel)
            r['phrase_index']=0 if index==0 else (index-1)//repetitions
            r['repetition']=-1 if index==0 else (index-1)%repetitions
        except Cancelled:raise
        except Exception as e:r={'error':str(e),'model_id':model_id,'text':text}
        rows.append(r);atomic_json(target/'rows.json',rows)
        if progress:progress(index+1,1+len(corpus)*repetitions)
        if len(rows)>=3 and all('error' in row for row in rows[-3:]):break
    summary={'id':bid,'model_id':model_id,'voice':voice,'threads':threads,'repetitions':repetitions,'phrases':len(corpus),
             'started':t,'elapsed_seconds':time.time()-t,'cold':rows[0],**summarize(rows)}
    from .registry.models import get
    if get(model_id).get('quality_ready') is False:summary['classification']='PIPELINE_SMOKE_ONLY'
    atomic_json(target/'summary.json',summary)
    fields=sorted({k for r in rows for k,v in r.items() if not isinstance(v,(dict,list))})
    with (target/'rows.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    return summary

def summaries():
    return [read_json(p) for p in sorted((ROOT/'reports/raw').glob('*/summary.json'))]
