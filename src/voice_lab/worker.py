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
                if 'seed' in msg:
                    import random,numpy as np
                    random.seed(msg['seed']);np.random.seed(msg['seed'])
                    if 'torch' in sys.modules:sys.modules['torch'].manual_seed(msg['seed'])
                if msg['op']=='load':
                    from .adapters.local import LocalEngine
                    t=time.perf_counter(); engine=LocalEngine(msg['model'],msg['threads'])
                    result={'load_seconds':time.perf_counter()-t}
                elif msg['op']=='synthesize':
                    import numpy as np
                    import soundfile as sf
                    from .processing.dsp import analyze
                    out=inside(msg['path'],'outputs');out.parent.mkdir(parents=True,exist_ok=True)
                    parts=[p.strip() for p in (re.split(r'(?<=[.!?])\s+',msg['text']) if msg.get('segment',True) else [msg['text']]) if p.strip()]
                    t=time.perf_counter(); first=None; arrays=[]; chunks=[]; conditioning_segments=[];segment_timings=[]
                    for i,part in enumerate(parts):
                        path=out.with_name(out.stem+f'.chunk{i}.wav')
                        segment_start=time.perf_counter()
                        engine.synthesize(part,msg['voice'],msg['speed'],path,msg.get('reference'),msg.get('parameters',{}))
                        segment_elapsed=time.perf_counter()-segment_start
                        segment_conditioning=getattr(engine.model,'last',{})
                        if segment_conditioning.get('language_id'):
                            conditioning_segments.append(segment_conditioning.copy())
                        if first is None: first=time.perf_counter()-t
                        x,sr=sf.read(path,dtype='float32');arrays.append(x)
                        segment_timings.append({'index':i,'text':part,'generation_seconds':segment_elapsed,
                                                'audio_duration_seconds':len(x)/sr,
                                                'conditioning_cache_hit':segment_conditioning.get('conditioning_cache_hit'),
                                                'conditioning_seconds':segment_conditioning.get('conditioning_seconds'),
                                                'generated_tokens':segment_conditioning.get('generated_tokens'),
                                                'eos':segment_conditioning.get('stopped')})
                        chunks.append(str(path))
                        if msg.get('emit_chunks'):
                            sys.__stdout__.write(json.dumps({'event':'chunk','path':str(path),'index':i,'elapsed_seconds':time.perf_counter()-t})+'\n');sys.__stdout__.flush()
                        if msg.get('pause_ms',120) and i<len(parts)-1: arrays.append(np.zeros(round(sr*msg.get('pause_ms',120)/1000),np.float32))
                    if len(chunks)==1:
                        import os
                        out.unlink(missing_ok=True);os.link(chunks[0],out)
                    else:sf.write(out,np.concatenate(arrays),sr,subtype='PCM_16')
                    conditioning=getattr(engine.model,'last',{})
                    if conditioning_segments:
                        conditioning={**conditioning,'segments':conditioning_segments}
                    result={**analyze(out),'synthesis_seconds':time.perf_counter()-t,'first_audio_seconds':first,
                            'first_chunk_available_seconds':first,'first_playback_seconds':None,'chunks':chunks,
                            'segment_timings':segment_timings,
                            'conditioning':conditioning,'engine_environment':engine.environment}
                elif msg['op']=='convert':
                    from .processing.dsp import analyze
                    source=inside(msg['source'],'outputs');reference=inside(msg['reference'],'references');target=inside(msg['path'],'outputs')
                    result={**engine.model.convert(source,reference,target,msg['tau']),**analyze(target)}
                elif msg['op']=='health': result={'loaded':engine is not None}
                else: raise ValueError('Unknown operation')
            print(json.dumps({'ok':True,'result':result}),flush=True)
        except Exception as e:
            traceback.print_exc(file=sys.stderr)
            print(json.dumps({'ok':False,'error':f'{type(e).__name__}: {e}'}),flush=True)

if __name__=='__main__': main()
