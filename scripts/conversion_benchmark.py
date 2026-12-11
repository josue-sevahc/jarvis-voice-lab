"""45 new conversions on the principal corpus; source TTS is explicitly excluded."""
import csv,time,uuid
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.bench import summarize,summaries
from voice_lab.runtime import runtime

def main():
 if any(r['model_id']=='openvoice-v2' and r.get('n',0)>=45 for r in summaries()):print('Conversion benchmark already complete');return
 corpus=read_json(ROOT/'benchmarks/corpus.json');sources={}
 for p in (ROOT/'outputs').glob('*.json'):
  r=read_json(p)
  if r.get('model_id')=='piper-cadu' and r.get('preset')=='original' and r.get('text') in corpus:sources.setdefault(r['text'],r)
 assert len(sources)==len(corpus)
 ref=read_json(ROOT/'datasets/synthetic-kokoro/manifest.json')['clips'][0]['authorization']['path']
 bid='openvoice-v2-conversion-2t-'+uuid.uuid4().hex[:8];target=ROOT/'reports/raw'/bid;target.mkdir();rows=[];runtime.unload();start=time.time()
 try:
  for i,text in enumerate([corpus[0]]+[t for t in corpus for _ in range(3)]):
   r=runtime.convert(sources[text]['path'],ref)
   r.update(phrase_index=0 if i==0 else (i-1)//3,repetition=-1 if i==0 else (i-1)%3,metric_scope='conversion_only',source_generation_included=False)
   rows.append(r);atomic_json(target/'rows.json',rows)
   print(i+1,r['rtf'],flush=True)
 finally:runtime.unload()
 summary={'id':bid,'model_id':'openvoice-v2','voice':'authorized-reference (conversion only)','threads':2,'repetitions':3,'phrases':15,'cold':rows[0],'elapsed_seconds':time.time()-start,'metric_scope':'conversion_only','source_generation_included':False,'conditioning_cache':'Source miss/hit varies; reference already cached from earlier smokes. No output audio cache.',**summarize(rows)}
 atomic_json(target/'summary.json',summary)
 fields=sorted({k for r in rows for k,v in r.items() if not isinstance(v,(dict,list))})
 with (target/'rows.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
 atomic_json(ROOT/'reports/conversion-benchmark.json',summary);print('Conversion benchmark PASS',summary['n'])
if __name__=='__main__':main()
