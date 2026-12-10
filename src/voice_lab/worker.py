"""JSON-lines protocol; stdout is reserved for protocol output."""
import contextlib
import json
import re
import sys
import time
import traceback
from .paths import inside

def main():
    engine=None
    for line in sys.stdin:
        try:
            msg=json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                if msg['op']=='load':
                    from .adapters.local import LocalEngine
                    t=time.perf_counter(); engine=LocalEngine(msg['model'],msg['threads'])
                    result={'load_seconds':time.perf_counter()-t}
                elif msg['op']=='synthesize':
                    import numpy as np
                    import soundfile as sf
                    from .processing.dsp import analyze
                    out=inside(msg['path'],'outputs');out.parent.mkdir(parents=True,exist_ok=True)
                    parts=re.split(r'(?<=[.!?])\s+',msg['text']) if msg.get('segment',True) else [msg['text']]
                    t=time.perf_counter(); first=None; arrays=[]; chunks=[]
                    for i,part in enumerate(parts):
                        path=out.with_name(out.stem+f'.chunk{i}.wav')
                        engine.synthesize(part,msg['voice'],msg['speed'],path)
                        if first is None: first=time.perf_counter()-t
                        x,sr=sf.read(path,dtype='float32');arrays.append(x)
                        chunks.append(str(path))
                        if msg.get('pause_ms',120) and i<len(parts)-1: arrays.append(np.zeros(round(sr*msg.get('pause_ms',120)/1000),np.float32))
                    sf.write(out,np.concatenate(arrays),sr,subtype='PCM_16')
                    result={**analyze(out),'synthesis_seconds':time.perf_counter()-t,'first_audio_seconds':first,'chunks':chunks}
                elif msg['op']=='health': result={'loaded':engine is not None}
                else: raise ValueError('Unknown operation')
            print(json.dumps({'ok':True,'result':result}),flush=True)
        except Exception as e:
            traceback.print_exc(file=sys.stderr)
            print(json.dumps({'ok':False,'error':f'{type(e).__name__}: {e}'}),flush=True)

if __name__=='__main__': main()
