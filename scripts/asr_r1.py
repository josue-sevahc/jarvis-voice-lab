"""Only new matched experiments and one rated long evidence WAV; cached per path."""
import math,time
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.runtime import runtime
from voice_lab.hardware import guard
from evaluate_asr import score
def main():
    runtime.unload();guard(ram_mb=1200,disk_mb=100)
    import fcntl
    with (ROOT/'.cache/runtime.lock').open('a') as lease:
        fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        from faster_whisper import WhisperModel
        model=WhisperModel(str(ROOT/'models/faster-whisper-base'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
        selected=[]
        for report in ['cloning-r1.json','pronunciation-experiment.json','fish-fp32.json','voice-design.json','xtts.json','xtts-matched-reference.json']:
            selected+=read_json(ROOT/'reports'/report,{}).get('rows',[])
        selected+=[read_json(p) for p in (ROOT/'outputs').glob('*.json') if read_json(p,{}).get('model_id')=='xtts-v2-cpu']
        selected+=[read_json(ROOT/'outputs/streamtest1796919734976033462.json')]
        selected=list({r['id']:r for r in selected}.values())
        rows=read_json(ROOT/'reports/asr-rows.json',[]);known={r['path']:r for r in rows if 'error' not in r}
        for r in selected:
            if r['path'] in known:continue
            t=time.perf_counter();x,sr=sf.read(ROOT/r['path'],dtype='float32',always_2d=True);x=x.mean(axis=1)
            if sr!=16000:
                d=math.gcd(sr,16000);x=resample_poly(x,16000//d,sr//d).astype(np.float32)
            segments,_=model.transcribe(x,language='pt',beam_size=3,condition_on_previous_text=False)
            actual=' '.join(s.text.strip() for s in segments);expected=r.get('original_text',r['text'])
            result={'path':r['path'],'model_id':r['model_id'],'voice':r.get('voice'),'reference':r.get('reference'),'text':expected,'engine_text':r.get('engine_text',r['text']),'transcript':actual,'asr_seconds':time.perf_counter()-t,'asr_model':'Systran/faster-whisper-base INT8 CPU',**score(expected,actual)}
            meta=ROOT/'outputs'/f'{r["id"]}.json';data=read_json(meta);data['asr']=result;atomic_json(meta,data)
            rows.append(result);known[r['path']]=result;atomic_json(ROOT/'reports/asr-rows.json',rows)
            print(r['id'],result['wer'],flush=True)
        atomic_json(ROOT/'reports/asr-r1.json',{'status':'PASS','samples':[known[r['path']] for r in selected],'caveat':'ASR proxy only, no naturalness or human score. Phonetic input evaluated against original requested text; digits and words differ.'})
if __name__=='__main__':main()
