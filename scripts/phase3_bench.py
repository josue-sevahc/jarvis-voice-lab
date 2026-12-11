from voice_lab.bench import run,summaries
from voice_lab.runtime import runtime
from voice_lab.paths import ROOT,atomic_json
rows=[]
for m,v in [('sherpa-cadu-fp32',None),('sherpa-faber-fp32',None),('sherpa-jeff-fp32',None),('kokoro-native','pm_alex'),('kokoro-native','pm_santa'),('kokoro-native','pf_dora')]:
 if any(r['model_id']==m and (r.get('voice') or '')==(v or '') and r['n']>=45 for r in summaries()):continue
 try:rows.append(run(m,v,repetitions=3))
 except Exception as e:rows.append({'model_id':m,'voice':v,'error':str(e)})
 finally:runtime.unload()
 atomic_json(ROOT/'reports/additional-bench.json',rows);print(m,v,rows[-1].get('n'),rows[-1].get('error'),flush=True)
