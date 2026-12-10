"""Export the actual locally generated Piper checkpoint and validate inference."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.registry.models import sha256
from voice_lab.runtime import runtime

def main():
    base=ROOT/'outputs/piper-training';checkpoint=base/'smoke.ckpt';target=base/'pt_BR-lab-smoke.onnx'
    if not checkpoint.exists():raise RuntimeError('No successful training checkpoint to export')
    cmd=[sys.executable,'scripts/piper_module.py','piper_tts.train.export_onnx','--checkpoint',str(checkpoint),'--output-file',str(target)]
    env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
    t=time.perf_counter()
    with (ROOT/'reports/logs/piper-export.log').open('w') as log:
        p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=log,timeout=240)
    report={'export_exit_code':p.returncode,'export_seconds':time.perf_counter()-t,'quality_ready':False,
            'checkpoint_sha256':sha256(checkpoint),'checkpoint':str(checkpoint.relative_to(ROOT))}
    if p.returncode==0 and target.exists():
        report.update(status='EXPORT_PASS',model=str(target.relative_to(ROOT)),sha256=sha256(target),bytes=target.stat().st_size)
        data=read_json(ROOT/'benchmarks/catalog.json');model={'id':'piper-training-smoke','runtime':'piper','path':str(base),
            'model':target.name,'voices':{'lab-smoke-untrained':0},'languages':['pt-BR'],'format':'ONNX FP32','devices':['cpu'],
            'capabilities':['tts'],'license':'Locally trained on licensed synthetic demonstration corpus; NOT quality voice',
            'source':'local experiment reports/piper-training.json','files':[],'estimated_mb':0}
        data.append(model);atomic_json(ROOT/'benchmarks/catalog.json',list({m['id']:m for m in data}.values()))
        try:
            report['inference']=runtime.synthesize('Às suas ordens, senhor.','piper-training-smoke')
            report['inference_note']='Nonempty finite WAV is a pipeline test, not intelligible trained speech'
        except Exception as e:report['inference_error']=str(e)
        finally:runtime.unload()
        training=read_json(ROOT/'reports/piper-training.json');training['exported']=True;atomic_json(ROOT/'reports/piper-training.json',training)
    else:report.update(status='EXPORT_FAILED',log='reports/logs/piper-export.log')
    atomic_json(ROOT/'reports/piper-export.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
