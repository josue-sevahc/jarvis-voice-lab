import os
from voice_lab.paths import ROOT,atomic_json
from voice_lab.runtime import runtime

os.environ['JVL_OFFLINE']='1'
results=[]
for m,v in [('sherpa-cadu','cadu'),('sherpa-miro','miro'),('sherpa-jeff','jeff'),('piper-faber','faber'),('sherpa-kokoro','pm_alex')]:
    try:
        r=runtime.synthesize('Todos os sistemas estão operacionais.',m,v)
        results.append({'model':m,'status':'PASS','path':r['path'],'rtf':r['rtf']})
    except Exception as e:results.append({'model':m,'status':'FAIL','error':str(e)})
runtime.unload();atomic_json(ROOT/'reports/offline.json',{'scope':'Python workers deny socket connect; HF offline flags. Host network unchanged. Native syscalls require separate tracing.','results':results})
print(results)
