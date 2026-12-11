"""Local ASR proposal for corpus review; never overwrites a reviewed transcript."""
import fcntl,math
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from .paths import ROOT
from .references import authorized
from .hardware import guard
def propose(reference,cancel=None):
    from .runtime import runtime
    runtime.unload();path,meta=authorized(reference);guard(ram_mb=1200,disk_mb=100)
    with (ROOT/'.cache/runtime.lock').open('a') as lease:
        fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        from faster_whisper import WhisperModel
        model=WhisperModel(str(ROOT/'models/faster-whisper-base'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
        x,sr=sf.read(path,dtype='float32',always_2d=True);x=x.mean(axis=1)
        if sr!=16000:
            d=math.gcd(sr,16000);x=resample_poly(x,16000//d,sr//d).astype(np.float32)
        segments,_=model.transcribe(x,language='pt',beam_size=3,condition_on_previous_text=False)
        rows=[]
        for s in segments:
            if cancel and cancel.is_set():raise InterruptedError('Transcription cancelled')
            rows.append({'start':s.start,'end':s.end,'text':s.text.strip()})
        return {'reference':reference,'proposal':' '.join(r['text'] for r in rows),'segments':rows,'review_required':True,'asr_model':'faster-whisper-base INT8 CPU','original_transcript_preserved':True}
