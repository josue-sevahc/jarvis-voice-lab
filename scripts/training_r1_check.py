"""Real controlled API warm-start/export/variants; protect every original trained artifact."""
import hashlib,os,time
os.environ['JVL_JOB_AREA']='.private/training-validation-jobs'
os.environ['JVL_ASSESSMENT_STORE']='.private/training-validation-ratings.json'
from voice_lab.paths import ROOT,read_json,atomic_json
def main():
    from fastapi.testclient import TestClient
    from voice_lab.api import app
    from voice_lab.runtime import runtime
    before={str(p.relative_to(ROOT)):hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in (ROOT/'outputs/piper-training').glob('*') if p.suffix in ['.onnx','.ckpt','.json']}
    old_report=read_json(ROOT/'reports/piper-training.json');atomic_json(ROOT/'reports/piper-training-initial.json',old_report)
    report={'status':'RUNNING','stages':[],'scope':'weights-only warm-start and new versioned export, not from-scratch repeat or quality training'}
    client=TestClient(app)
    try:
        for action in ['resume','export','variants']:
            response=client.post('/training/run',json={'action':action,'dataset':'synthetic-kokoro','steps':4});assert response.status_code==202,response.text
            jid=response.json()['id']
            for _ in range(3600):
                job=client.get('/jobs/'+jid).json()
                if job['status'] in ['complete','failed','cancelled']:break
                time.sleep(.1)
            report['stages'].append({'action':action,'status':job['status'],'job_id':jid,'error':job.get('error')});atomic_json(ROOT/'reports/training-r1-validation.json',report)
            assert job['status']=='complete',job
        training=read_json(ROOT/'reports/piper-training.json');export=read_json(ROOT/'reports/piper-export.json');variants=read_json(ROOT/'reports/piper-variants.json')
        assert training['resumed_from'] and training['global_step']==4
        assert export['status']=='EXPORT_PASS' and export.get('inference') and all(r['status']=='PASS' for r in variants['rows'])
        # Original canonical config is retained; new training writes its own config revision.
        changed=[name for name,digest in before.items() if hashlib.file_digest((ROOT/name).open('rb'),'sha256').hexdigest()!=digest]
        report.update(status='PASS',original_artifacts_unchanged=not changed,changed=changed,initial_checkpoint=old_report['checkpoint'],new_checkpoint=training['checkpoint'],new_model=export['model'],resume_scope=training['resume_scope'],production_quality=False)
        assert not changed,changed
    except Exception as e:report.update(status='FAIL',error=f'{type(e).__name__}: {e}');raise
    finally:runtime.unload();atomic_json(ROOT/'reports/training-r1-validation.json',report)
    print(report['status'],report.get('new_checkpoint'),flush=True)
if __name__=='__main__':main()
