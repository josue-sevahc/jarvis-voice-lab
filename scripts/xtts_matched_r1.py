"""Validate persistent XTTS adapter and reference influence, not only accepted input."""
import numpy as np
from voice_lab.runtime import runtime
from voice_lab.paths import ROOT,read_json,atomic_json
def main():
    refs=read_json(ROOT/'reports/cloning-r1.json')['references'];rows=read_json(ROOT/'reports/xtts-matched-reference.json',{}).get('rows',[])
    try:
        for ref in refs:
            if any(r['reference']==ref['path'] for r in rows):continue
            r=runtime.synthesize('Todos os sistemas estão operacionais.','xtts-v2-cpu',reference=ref['path'],threads=2,seed=42)
            r['experiment_variant']='R1 XTTS matched references seed42';atomic_json(ROOT/'outputs'/f'{r["id"]}.json',r);rows.append(r)
            atomic_json(ROOT/'reports/xtts-matched-reference.json',{'status':'RUNNING','rows':rows})
            print('XTTS matched',ref['id'],r['rtf'],flush=True)
    finally:runtime.unload()
    from voice_lab.adapters.openvoice import OpenVoiceConverter
    from voice_lab.registry.models import get
    converter=OpenVoiceConverter(get('openvoice-v2'),2)
    def vec(path):return converter.embedding(ROOT/path)[0].detach().numpy().ravel()
    targets=[vec(r['path']) for r in refs]
    for r in rows:
        v=vec(r['path']);r['target_embedding_cosines']=[float(v@t/(np.linalg.norm(v)*np.linalg.norm(t))) for t in targets]
        r['target_preferred_by_converter_embedding']=refs[int(np.argmax(r['target_embedding_cosines']))]['path']==r['reference']
    atomic_json(ROOT/'reports/xtts-matched-reference.json',{'status':'PASS' if len(rows)==2 else 'PARTIAL','rows':rows,'reference_influence_proxy_matches':sum(r['target_preferred_by_converter_embedding'] for r in rows),'human_validated':False,'caveat':'Matched text/seed, different authorized synthetic voices. OpenVoice embedding is a proxy with its own biases, not human identity approval.'})
if __name__=='__main__':main()
