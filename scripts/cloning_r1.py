"""Matched reference experiments; new IDs and no inherited ratings. Resumable."""
import hashlib,time
import numpy as np
import soundfile as sf
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.runtime import runtime
from voice_lab.references import import_reference,list_references

TEXT='Todos os sistemas estão operacionais.'
def main():
    saved=read_json(ROOT/'reports/cloning-r1.json',{'rows':[],'status':'RUNNING','references':[]});rows=saved['rows']
    allrows=[read_json(p) for p in (ROOT/'outputs').glob('*.json')]
    refs=[]
    for voice in ['pm_alex','pf_dora']:
        src=next(r for r in allrows if r.get('model_id')=='sherpa-kokoro' and r.get('voice')==voice and r.get('text')==TEXT and r.get('preset')=='original')
        rights=f'Laboratory synthetic Kokoro-82M {voice}; Apache-2.0 weights, authorized local cloning/conversion research; no real person'
        ref=next((r for r in list_references() if r.get('rights')==rights),None) or import_reference(ROOT/src['path'],rights,True,TEXT)
        refs.append(ref)
    saved['references']=refs;atomic_json(ROOT/'reports/cloning-r1.json',saved)
    for model in ['piper-cadu','kokoro-onnx-fp32']:
        baseline=next((r for r in allrows if r.get('model_id')==model and r.get('text')==TEXT and r.get('preset')=='original' and (model=='piper-cadu' or r.get('voice')=='pm_alex')),None)
        if not baseline:baseline=runtime.synthesize(TEXT,model,voice='pm_alex' if 'kokoro' in model else '')
        for ref in refs:
            key=f'{model}:{ref["id"]}'
            if any(r.get('experiment_key')==key for r in rows):continue
            try:
                result=runtime.convert(baseline['path'],ref['path'],threads=2,seed=42)
                result.update(experiment_key=key,experiment_variant='R1 matched references seed42',baseline_id=baseline['id'],synthesis_type='tts-then-conversion')
                atomic_json(ROOT/'outputs'/f'{result["id"]}.json',result);rows.append(result)
            except Exception as e:saved.setdefault('failures',[]).append({'experiment_key':key,'error':str(e)})
            atomic_json(ROOT/'reports/cloning-r1.json',saved);print(key,flush=True)
    for ref in refs:
        key=f'chatterbox-onnx-q4:{ref["id"]}'
        if any(r.get('experiment_key')==key for r in rows):continue
        try:
            result=runtime.synthesize(TEXT,'chatterbox-onnx-q4',reference=ref['path'],threads=2,seed=42)
            result.update(experiment_key=key,experiment_variant='R1 matched references seed42',synthesis_type='reference-clone')
            atomic_json(ROOT/'outputs'/f'{result["id"]}.json',result);rows.append(result)
        except Exception as e:saved.setdefault('failures',[]).append({'experiment_key':key,'error':str(e)})
        atomic_json(ROOT/'reports/cloning-r1.json',saved);print(key,flush=True)
    runtime.unload()
    # Independent acoustic evidence of target influence using the installed converter's embeddings.
    from voice_lab.adapters.openvoice import OpenVoiceConverter
    from voice_lab.registry.models import get
    converter=OpenVoiceConverter(get('openvoice-v2'),2)
    def vec(path):return converter.embedding(ROOT/path)[0].detach().numpy().ravel()
    targets=[vec(r['path']) for r in refs]
    def cosine(a,b):return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))
    saved['reference_embedding_cosine']=cosine(*targets)
    for row in rows:
        v=vec(row['path']);row['target_embedding_cosines']=[cosine(v,t) for t in targets]
        row['target_preferred_by_converter_embedding']=refs[int(np.argmax(row['target_embedding_cosines']))]['id']==PathStem(row['reference'])
    saved.update(status='PASS' if len(rows)==6 else 'PARTIAL',reference_influence='Matched text and seed; compare different reference hashes, conditioning keys, PCM hashes and converter embedding cosines. This is reference influence, not human identity homologation.',human_validated=False)
    atomic_json(ROOT/'reports/cloning-r1.json',saved);print(saved['status'],len(rows),flush=True)
def PathStem(path):return __import__('pathlib').Path(path).stem
if __name__=='__main__':main()
