"""Export the actual locally generated Piper checkpoint and validate inference."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.registry.models import sha256,register_trained
from voice_lab.runtime import runtime

def main(dataset='synthetic-kokoro'):
    from voice_lab.training import locations
    _,base,model_id=locations(dataset)
    training=read_json(base/'training.json',read_json(ROOT/'reports/piper-training.json',{}) if dataset=='synthetic-kokoro' else {})
    checkpoint=ROOT/training.get('checkpoint',str((base/'smoke.ckpt').relative_to(ROOT)));target=base/'pt_BR-lab-smoke.onnx'
    if not checkpoint.exists():raise RuntimeError('No successful training checkpoint to export')
    digest=sha256(checkpoint)
    previous=read_json(base/'export.json',read_json(ROOT/'reports/piper-export.json',{}) if dataset=='synthetic-kokoro' else {})
    if previous.get('checkpoint_sha256')==digest and (ROOT/previous.get('model','missing')).is_file() and sha256(ROOT/previous['model'])==previous.get('sha256'):
        print(json.dumps({'status':'REUSED_VALID_EXPORT','evidence':previous},ensure_ascii=False));return
    if target.exists():target=base/('pt_BR-lab-smoke-'+digest[:12]+'.onnx')
    model_id=model_id+'-'+digest[:8]
    cmd=[sys.executable,'scripts/piper_module.py','piper_tts.train.export_onnx','--checkpoint',str(checkpoint),'--output-file',str(target)]
    env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
    t=time.perf_counter()
    with (ROOT/'reports/logs/piper-export.log').open('w') as log:
        p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=log,timeout=240)
    report={'export_exit_code':p.returncode,'export_seconds':time.perf_counter()-t,'quality_ready':False,
            'checkpoint_sha256':sha256(checkpoint),'checkpoint':str(checkpoint.relative_to(ROOT))}
    if p.returncode==0 and target.exists():
        report.update(status='EXPORT_PASS',model=str(target.relative_to(ROOT)),sha256=sha256(target),bytes=target.stat().st_size)
        import shutil
        config_source=ROOT/training.get('config_path',str((base/'pt_BR-lab-smoke.onnx.json').relative_to(ROOT)))
        if config_source!=target.with_suffix('.onnx.json'):shutil.copyfile(config_source,target.with_suffix('.onnx.json'))
        model={'id':model_id,'runtime':'piper','path':str(base),
            'quality_ready':False,'preparation':'local-training',
            'model':target.name,'voices':{'lab-smoke-untrained':0},'languages':['pt-BR'],'format':'ONNX FP32','devices':['cpu'],
            'capabilities':['tts'],'license':'Locally trained on licensed synthetic demonstration corpus; NOT quality voice',
            'source':'local experiment reports/piper-training.json','files':[],'estimated_mb':0}
        register_trained(model)
        report['model_id']=model_id
        try:
            report['inference']=runtime.synthesize('Às suas ordens, senhor.',model_id)
            report['inference_note']='Nonempty finite WAV is a pipeline test, not intelligible trained speech'
        except Exception as e:report['inference_error']=str(e)
        finally:runtime.unload()
        training['exported']=True;atomic_json(base/'training.json',training)
        if dataset=='synthetic-kokoro':atomic_json(ROOT/'reports/piper-training.json',training)
    else:report.update(status='EXPORT_FAILED',log='reports/logs/piper-export.log')
    atomic_json(base/'export.json',report)
    if dataset=='synthetic-kokoro':atomic_json(ROOT/'reports/piper-export.json',report)
    print(json.dumps(report,indent=2))
    if report['status']!='EXPORT_PASS' or 'inference_error' in report:raise RuntimeError('Export/inference failed; see persisted evidence')
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--dataset',default='synthetic-kokoro');main(p.parse_args().dataset)
