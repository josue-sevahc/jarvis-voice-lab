"""Derived recording index. Never rewrite stable IDs, WAVs or human evidence."""
import hashlib
import re
import unicodedata
from .paths import ROOT,read_json
from .registry.models import catalog

def canonical(text):return ' '.join(unicodedata.normalize('NFC',text).split())
def phrase_id(text):return 'phrase-'+hashlib.sha256(canonical(text).encode()).hexdigest()[:20]
def phrases():return [{'id':phrase_id(t),'text':t,'corpus_index':i+1} for i,t in enumerate(read_json(ROOT/'benchmarks/corpus.json',[]))]
def listing():
    models={m['id']:m for m in catalog()};corpus={p['id']:p for p in phrases()}
    anomalies=read_json(ROOT/'reports/anomalies.json',{}).get('samples',{})
    rows=[]
    for p in (ROOT/'outputs').glob('*.json'):
        r=read_json(p,{})
        if not isinstance(r,dict) or not r.get('id') or not r.get('path') or not r.get('text'):continue
        m=models.get(r.get('model_id'),{});text=r.get('original_text',r['text']);pid=phrase_id(text)
        kind=r.get('synthesis_type') or ('voice-conversion' if r.get('model_id')=='openvoice-v2' else 'reference-clone' if r.get('reference') or 'clone' in m.get('capabilities',[]) else 'voice-design' if r.get('model_id')=='qwen-voicedesign-q4' else 'custom-training' if m.get('quality_ready') is False else 'dsp' if r.get('preset','original')!='original' else 'predefined-tts')
        rows.append({**r,'original_text':text,'engine_text':r.get('engine_text',r['text']),'phrase_id':pid,
                     'quality_ready':m.get('quality_ready',True),'corpus_index':corpus.get(pid,{}).get('corpus_index'),'backend':m.get('runtime',r.get('runtime_variant','external-cli')),
                     'precision':m.get('format','see model report'),'family':r.get('model_id','').split('-')[0],
                     'variant':r.get('experiment_variant',r.get('runtime_variant','default')),'synthesis_type':kind,
                     'reference_status':'recorded' if r.get('reference') else 'legacy-unrecorded' if 'clone' in m.get('capabilities',[]) else 'not-used',
                     'anomalies':anomalies.get(r['id'],{}).get('flags',r.get('anomalies',[])),
                     'anomaly_details':anomalies.get(r['id'],{}),
                     'diagnostic_sample':r['id'].startswith(('streamtest','test-')) or m.get('quality_ready') is False})
    return sorted(rows,key=lambda r:r.get('timestamp',0),reverse=True)
