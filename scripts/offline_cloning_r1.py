"""Actual cloning/conversion with Python worker socket connections denied."""
import os
os.environ['JVL_OFFLINE']='1'
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.runtime import runtime
def main():
    refs=read_json(ROOT/'reports/cloning-r1.json')['references'];existing=read_json(ROOT/'reports/cloning-r1.json')['rows']
    source=next(r['raw_path'] for r in existing if r.get('source_model_id')=='piper-cadu')
    results=[]
    try:
        r=runtime.convert(source,refs[0]['path']);results.append({'model':'openvoice-v2','id':r['id'],'path':r['path'],'status':'PASS'})
        r=runtime.synthesize('A validação offline foi concluída.','chatterbox-onnx-q4',reference=refs[1]['path']);results.append({'model':'chatterbox-onnx-q4','id':r['id'],'path':r['path'],'status':'PASS'})
        atomic_json(ROOT/'reports/offline-cloning-r1.json',{'status':'PASS','results':results,'scope':'Worker Python socket.connect/connect_ex denied, local model/conditioning/WAV. Host Internet unchanged; native syscall trace previously validated Piper separately.','human_validated':False})
    finally:runtime.unload()
if __name__=='__main__':main()
