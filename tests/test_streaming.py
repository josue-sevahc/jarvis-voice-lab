import threading
import time
from voice_lab.paths import ROOT,read_json
from voice_lab.runtime import Runtime
import pytest

def test_sentence_chunks_before_completion_and_cross_process_lease():
    rt=Runtime();other=Runtime();results=[]
    try:
        rt.ensure('espeak')
        with pytest.raises(RuntimeError,match='Another laboratory process'):other.ensure('espeak')
        rid='streamtest'+str(time.time_ns())
        def run():results.append(rt.synthesize('Todos os sistemas estão operacionais. '*12,'espeak',request_id=rid))
        t=threading.Thread(target=run);t.start();observed=False
        for _ in range(200):
            chunks=read_json(ROOT/'reports/progress'/f'{rid}.json',[])
            if chunks and t.is_alive():
                assert (ROOT/chunks[0]['path']).read_bytes()[:4]==b'RIFF';observed=True;break
            time.sleep(.01)
        t.join(15);assert observed and not t.is_alive()
        assert len(results[0]['chunks'])==12
    finally:rt.unload();other.unload()
