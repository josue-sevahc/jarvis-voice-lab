"""Real quantized and Sherpa-compatible variants of the trained smoke, not a voice rank."""
import json,shutil,time
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.registry.models import sha256,register_trained,catalog
from voice_lab.runtime import runtime

def main(dataset='synthetic-kokoro'):
 from onnxruntime.quantization import quantize_dynamic,QuantType
 import onnx
 from piper_tts.voice import ESPEAK_DATA_DIR
 from voice_lab.training import locations
 _,base,model_id=locations(dataset)
 exported=read_json(base/'export.json',read_json(ROOT/'reports/piper-export.json',{}) if dataset=='synthetic-kokoro' else {})
 source=ROOT/exported.get('model',str((base/'pt_BR-lab-smoke.onnx').relative_to(ROOT)));config=read_json(source.with_suffix('.onnx.json'))
 model_id=exported.get('model_id',model_id)
 target=source.with_stem(source.stem+'.int8');t=time.perf_counter()
 quantize_dynamic(str(source),str(target),op_types_to_quantize=['MatMul','Gemm'],weight_type=QuantType.QInt8)
 shutil.copyfile(source.with_suffix('.onnx.json'),target.with_suffix('.onnx.json'))
 graph=onnx.load(source);onnx.helper.set_model_props(graph,{'model_type':'vits','comment':'piper','language':'Portuguese','voice':'pt-br','has_espeak':'1','has_g2pw':'0','n_speakers':'1','sample_rate':'22050','version':'1'})
 sherpa=base/(source.stem+'-sherpa.onnx');onnx.save(graph,sherpa)
 (base/(source.stem+'.tokens.txt')).write_text(''.join(f'{k} {v[0]}\n' for k,v in config['phoneme_id_map'].items() if len(k)==1))
 parent=next(m for m in catalog() if m['id']==model_id)
 entries=[{**parent,'id':model_id+'-int8','model':target.name,'format':'ONNX INT8 MatMul/Gemm only; experimental trained smoke'},
 {**parent,'id':model_id+'-sherpa','runtime':'sherpa-vits','model':sherpa.name,'tokens':source.stem+'.tokens.txt','config':source.name+'.json','espeak_data':str(ESPEAK_DATA_DIR),'format':'ONNX FP32 + Sherpa metadata'}]
 for entry in entries:register_trained(entry)
 report={'status':'PIPELINE_VARIANTS_TESTED','quality_ready':False,'quantization_seconds':time.perf_counter()-t,'input_bytes':source.stat().st_size,'quantized_bytes':target.stat().st_size,'quantized_sha256':sha256(target),'sherpa_sha256':sha256(sherpa),'quantization_scope':'Only supported MatMul/Gemm dynamic INT8, convolutions remain float; no universal INT8 or speedup claim','rows':[]}
 for entry in entries:
  try:report['rows'].append({'model_id':entry['id'],'status':'PASS','inference':runtime.synthesize('Às suas ordens, senhor.',entry['id'])})
  except Exception as e:report['rows'].append({'model_id':entry['id'],'status':'FAIL','error':str(e)})
  finally:runtime.unload()
 atomic_json(base/'variants.json',report)
 if dataset=='synthetic-kokoro':atomic_json(ROOT/'reports/piper-variants.json',report)
 print([(r['model_id'],r['status']) for r in report['rows']])
 if any(r['status']!='PASS' for r in report['rows']):raise RuntimeError('A variant failed; see persisted report')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--dataset',default='synthetic-kokoro');main(p.parse_args().dataset)
