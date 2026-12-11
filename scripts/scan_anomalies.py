"""Incremental PCM/ASR diagnostics, length-aware thresholds, no deletion or human labels."""
import collections,re,time
import numpy as np
import soundfile as sf
from voice_lab.paths import ROOT,read_json,atomic_json,inside
from voice_lab.recordings import phrase_id

from voice_lab.anomalies import scan

def main():
    saved=read_json(ROOT/'reports/anomalies.json',{'samples':{}});samples=saved['samples'];long=[]
    for p in (ROOT/'outputs').glob('*.json'):
        r=read_json(p,{})
        if not isinstance(r,dict) or not r.get('id') or not r.get('path') or not r.get('text'):continue
        path=inside(r['path'],'outputs');st=path.stat() if path.exists() else None
        signature=[st.st_size,st.st_mtime_ns,r.get('asr',{}).get('transcript')] if st else None
        if samples.get(r['id'],{}).get('signature')!=signature:samples[r['id']]={**scan(r),'signature':signature}
        if samples[r['id']].get('duration_seconds',0)>60:
            sentences=[s for s in re.split(r'(?<=[.!?])\s+',r['text']) if s.strip()]
            chunks=r.get('chunks',[]);chunk_seconds=sum(sf.info(ROOT/x).duration for x in chunks if (ROOT/x).exists())
            expected=chunk_seconds+max(0,len(chunks)-1)*r.get('pause_ms',120)/1000
            long.append({'id':r['id'],'model_id':r.get('model_id'),'voice':r.get('voice'),'duration_seconds':samples[r['id']]['duration_seconds'],
                         'input_sentences':len(sentences),'identical_sentence_count':max(collections.Counter(sentences).values(),default=0),
                         'chunks':len(chunks),'sum_chunk_seconds_plus_pauses':expected,'concat_difference_seconds':samples[r['id']]['duration_seconds']-expected,
                         'input_excerpt':r['text'][:110],'full_input_metadata':str(p.relative_to(ROOT)),
                         'transcript':r.get('asr',{}).get('transcript'),'cause':'Repeated input in explicit streaming stress-test; engine receives repetition. No evidence of neural degeneration.' if r['id'].startswith('streamtest') else 'Requires review',
                         'classification':'DIAGNOSTIC_INPUT_REPETITION' if r['id'].startswith('streamtest') else 'REVIEW',
                         'preserved':True})
    atomic_json(ROOT/'reports/anomalies.json',{'samples':samples,'counts':dict(collections.Counter(f for r in samples.values() for f in r['flags'])),'updated':time.time()})
    atomic_json(ROOT/'reports/anomaly-investigation.json',{'long_recordings':long,'policy':'Keep all WAVs, IDs and ratings. Automatic flags never create human markers. Duration thresholds scale with input words and speed. ASR proxy is fallible.'})
    print({'scanned':len(samples),'long':len(long),'flags':dict(collections.Counter(f for r in samples.values() for f in r['flags']))})
if __name__=='__main__':main()
