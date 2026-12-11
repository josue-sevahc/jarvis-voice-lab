"""Actual loopback batch, processed WAV conversion, and report/UI contract."""
import urllib.request,json,time
from voice_lab.paths import ROOT,read_json,atomic_json
base='http://127.0.0.1:8765'
def api(path,body=None):
 data=None if body is None else json.dumps(body).encode();req=urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json'})
 return json.load(urllib.request.urlopen(req,timeout=30))
def job(path,body):
 j=api(path,body)
 for _ in range(600):
  j=api('/jobs/'+j['id'])
  if j['status'] in ['complete','failed','cancelled']:break
  time.sleep(.1)
 assert j['status']=='complete',j
 return j['result']
def main():
 api('/models/piper-cadu/unload',{})
 rows=job('/batch',[{'text':'Todos os sistemas estão operacionais.','model_id':'piper-cadu','preset':'natural','threads':2},{'text':'A análise foi concluída, senhor.','model_id':'piper-cadu','threads':2}])
 assert len(rows)==2 and all(r['duration_seconds']>0 for r in rows)
 for r in rows:
  wav=urllib.request.urlopen(base+'/files/'+r['path']).read();assert wav[:4]==b'RIFF'
 ref=read_json(ROOT/'datasets/synthetic-kokoro/manifest.json')['clips'][0]['authorization']['path']
 conversion=job('/convert',{'source':rows[0]['path'],'reference':ref,'threads':2})
 assert conversion['text']==rows[0]['text'] and conversion['duration_seconds']>0
 assert api('/mission')['percent']>=75
 assert api('/training-state')['export']['status']=='EXPORT_PASS'
 assert api('/capabilities')['voice_conversion']['supported']
 job('/models/openvoice-v2/unload',{})
 atomic_json(ROOT/'reports/api-validation.json',{'status':'PASS','batch':rows,'conversion_of_processed_wav':conversion,'notes':'Loopback real neural inference; DSP text metadata preserved; no human quality approval','human_validated':False})
 print('API batch2 + DSP WAV conversion + training/report contract PASS')
if __name__=='__main__':main()
