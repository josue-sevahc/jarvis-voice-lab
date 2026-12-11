"""Optional independent intelligibility proxy. Never a naturalness/identity score."""
import json
from pathlib import Path
import re
import time
import unicodedata
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.hardware import guard

def norm(text):
    return re.findall(r'\w+',unicodedata.normalize('NFKC',text).lower())

def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]

def score(expected,actual):
    a,b=norm(expected),norm(actual)
    ca,cb=' '.join(a),' '.join(b)
    return {'wer':distance(a,b)/max(1,len(a)),'cer':distance(ca,cb)/max(1,len(ca)),
            'reference_words':len(a),'hypothesis_words':len(b),'word_errors':distance(a,b),'character_errors':distance(ca,cb),
            'numeric_normalization':False,'notes':'Punctuation/case normalized; digits vs words remain different. ASR errors are possible.'}

def main():
    import fcntl
    lease=(ROOT/'.cache/runtime.lock').open('a')
    fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
    guard(ram_mb=1200)
    from faster_whisper import WhisperModel
    model=WhisperModel(str(ROOT/'models/faster-whisper-base'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
    from voice_lab.registry.models import catalog
    unready={m["id"] for m in catalog() if m.get("quality_ready") is False}
    chosen={}
    for path in (ROOT/'outputs').glob('*.json'):
        r=read_json(path)
        if not r.get('text') or (r.get('model_id')=='espeak' or r.get('model_id') in unready) or 'test-' in path.name:continue
        if r.get('preset')!='original':continue
        # One independent transcription per text, model and voice, not all repeated audio.
        key=(r['model_id'],r.get('voice',''),r['text'],r.get('reference'),r.get('pronunciation_mode','original'))
        chosen.setdefault(key,(path,r))
    rows=read_json(ROOT/'reports/asr-rows.json',[]);known={r['path'] for r in rows if 'error' not in r}
    # Failed earlier attempts remain auditable but can be retried after a fix.
    failures=[r for r in rows if 'error' in r]
    if failures:atomic_json(ROOT/'reports/asr-failed-attempts.json',failures)
    rows=[r for r in rows if 'error' not in r]
    for path,r in chosen.values():
        if r['path'] in known:continue
        t=time.perf_counter()
        try:
            import soundfile as sf
            import numpy as np
            from scipy.signal import resample_poly
            import math
            pcm,sr=sf.read(ROOT/r['path'],dtype='float32',always_2d=True)
            pcm=pcm.mean(axis=1)
            if sr!=16000:
                divisor=math.gcd(sr,16000);pcm=resample_poly(pcm,16000//divisor,sr//divisor).astype(np.float32)
            segments,info=model.transcribe(pcm,language='pt',beam_size=3,vad_filter=False,condition_on_previous_text=False)
            actual=' '.join(s.text.strip() for s in segments)
            result={'path':r['path'],'model_id':r['model_id'],'voice':r.get('voice'),'text':r['text'],'transcript':actual,
                    'asr_seconds':time.perf_counter()-t,'asr_model':'Systran/faster-whisper-base INT8 CPU',**score(r['text'],actual)}
            r['asr']=result;atomic_json(path,r)
        except Exception as e:result={'path':r['path'],'model_id':r['model_id'],'error':str(e)}
        rows.append(result);atomic_json(ROOT/'reports/asr-rows.json',rows)
        print(result['model_id'],result.get('wer'),flush=True)
    summary=[]
    for key in sorted({(r['model_id'],r.get('voice','')) for r in rows}):
        rs=[r for r in rows if (r['model_id'],r.get('voice',''))==key and 'wer' in r]
        if not rs:continue
        summary.append({'model_id':key[0],'voice':key[1],'n':len(rs),'wer':sum(r['word_errors'] for r in rs)/max(1,sum(r['reference_words'] for r in rs)),
                        'cer_mean':sum(r['cer'] for r in rs)/len(rs),'human_validated':False})
    atomic_json(ROOT/'reports/asr-summary.json',summary);print(summary)
if __name__=='__main__':main()
