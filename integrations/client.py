"""Python standard-library client; fixed loopback endpoint, no cloud fallback."""
import json
import time
import urllib.request
from pathlib import Path

BASE='http://127.0.0.1:8765'
def request(path,data=None):
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,
                               headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)

def synthesize(text,model='piper-cadu'):
    job=request('/synthesize',{'text':text,'model_id':model})
    for _ in range(600):
        r=request('/jobs/'+job['id'])
        if r['status']=='complete':return r['result']
        if r['status'] in ['failed','cancelled','interrupted']:raise RuntimeError(r.get('error',r['status']))
        time.sleep(.2)
    raise TimeoutError('Voice service did not finish within 120s')

if __name__=='__main__':
    r=synthesize('Às suas ordens, senhor. Todos os sistemas estão operacionais.')
    with urllib.request.urlopen(BASE+'/files/'+r['path'],timeout=20) as response:
        path=Path(__file__).resolve().parents[1]/'outputs/integration-python.wav';path.write_bytes(response.read())
    print(path);print(json.dumps(r,ensure_ascii=False))
