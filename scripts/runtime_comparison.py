"""Produce equivalent weight comparisons; only adds Sherpa metadata, never quantizes."""
import hashlib
import json
from pathlib import Path
import onnx
from piper_tts.voice import ESPEAK_DATA_DIR
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.registry.models import get

data=read_json(ROOT/'benchmarks/catalog.json');records=[]
for name in ['cadu','miro','jeff']:
    old=get('sherpa-'+name)
    data.append({**old,'id':'piper-'+name+'-int8','runtime':'piper','source':old['source']})
for name in ['cadu','faber','jeff']:
    old=get('piper-'+name);base=Path(old['path']);original=base/old['model']
    config=json.loads((base/(old['model']+'.json')).read_text())
    target=base/'sherpa-fp32.onnx'
    model=onnx.load(original)
    before=hashlib.sha256(model.graph.SerializeToString()).hexdigest()
    onnx.helper.set_model_props(model,{'model_type':'vits','comment':'piper','language':'Portuguese','voice':config['espeak']['voice'],
        'has_espeak':'1','has_g2pw':'0','n_speakers':str(config.get('num_speakers',1)),'sample_rate':str(config['audio']['sample_rate']),'version':'1'})
    if not target.exists():onnx.save(model,target)
    after=hashlib.sha256(onnx.load(target).graph.SerializeToString()).hexdigest()
    assert before==after
    # Sherpa's reader accepts one Unicode scalar per token, matching its
    # converted releases. Multi-scalar legacy diphthongs are not emitted as
    # a single unit by the Piper character frontend either.
    tokens='\n'.join(f'{p} {ids[0]}' for p,ids in config['phoneme_id_map'].items() if len(p)==1)+'\n'
    (base/'tokens.txt').write_text(tokens)
    data.append({**old,'id':'sherpa-'+name+'-fp32','runtime':'sherpa-vits','model':target.name,'config':old['model']+'.json','espeak_data':str(ESPEAK_DATA_DIR),
                 'source':old['source'],'format':'ONNX FP32; metadata added, graph unchanged','derived_preparation':'sherpa_metadata'})
    records.append({'voice':name,'input':str(original.relative_to(ROOT)),'output':str(target.relative_to(ROOT)),
                    'graph_sha256':before,'graph_unchanged':before==after,'inference':config.get('inference',{}),
                    'unsupported_multiscalar_tokens':{p:ids for p,ids in config['phoneme_id_map'].items() if len(p)!=1}})
atomic_json(ROOT/'benchmarks/catalog.json',list({m['id']:m for m in data}.values()))
atomic_json(ROOT/'reports/runtime-comparison-provenance.json',records)
print(records)
