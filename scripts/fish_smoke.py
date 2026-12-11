"""Bounded Fish Speech 1.5 clone using an authorized synthetic reference."""
import json,sys,time,os,uuid
from contextlib import nullcontext
import numpy as np
import soundfile as sf
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.hardware import guard
from voice_lab.references import authorized
from voice_lab.processing.dsp import analyze

def main(text='Às suas ordens, senhor.',repetitions=3,fp32=False):
 guard(ram_mb=1800,disk_mb=250)
 import fcntl
 lease=(ROOT/'.cache/runtime.lock').open('a');fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
 import torch
 torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(42)
 sys.path.insert(0,str(ROOT/'external/fish-speech-1.5'))
 from fish_speech.models.text2semantic.inference import load_model,generate_long
 from fish_speech.models.vqgan.inference import load_model as load_decoder
 from scipy.signal import resample_poly
 import math
 base=ROOT/'models/fish-speech-1.5';data=read_json(ROOT/'datasets/synthetic-kokoro/manifest.json')
 ref=min((r for r in data['clips'] if r['seconds']>=2),key=lambda r:r['seconds']);path,consent=authorized(ref['authorization']['path']);transcript=ref['text']
 t=time.perf_counter();decoder=load_decoder('firefly_gan_vq',str(base/'firefly-gan-vq-fsq-8x1024-21hz-generator.pth'),device='cpu')
 pcm,sr=sf.read(path,dtype='float32',always_2d=True);pcm=pcm.mean(axis=1);target_sr=decoder.spec_transform.sample_rate
 if sr!=target_sr:
  d=math.gcd(sr,target_sr);pcm=resample_poly(pcm,target_sr//d,sr//d).astype(np.float32)
 with torch.inference_mode(),(nullcontext() if fp32 else torch.autocast('cpu',dtype=torch.bfloat16)):prompt=decoder.encode(torch.from_numpy(pcm)[None,None],torch.tensor([len(pcm)],dtype=torch.long))[0][0]
 conditioning=time.perf_counter()-t
 model,decode_one=load_model(base,'cpu',torch.float32 if fp32 else torch.bfloat16,compile=False)
 with torch.device('cpu'):model.setup_caches(max_batch_size=1,max_seq_len=1024,dtype=torch.float32 if fp32 else torch.bfloat16)
 loaded=time.perf_counter()-t;rows=[]
 for i in range(repetitions):
  start=time.perf_counter();codes=[]
  for out in generate_long(model=model,device='cpu',decode_one_token=decode_one,text=text,num_samples=1,max_new_tokens=120,top_p=.7,repetition_penalty=1.2,temperature=.7,compile=False,iterative_prompt=False,prompt_text=transcript,prompt_tokens=prompt):
   if out.action=='sample':codes.append(out.codes)
  codes=torch.cat(codes,dim=1)
  if codes.shape[1]>=118:raise RuntimeError('Generation reached token cap; reject possible truncation')
  with torch.inference_mode(),(nullcontext() if fp32 else torch.autocast('cpu',dtype=torch.bfloat16)):audio=decoder.decode(indices=codes[None],feature_lengths=torch.tensor([codes.shape[1]],dtype=torch.long))[0][0,0].float().cpu().numpy()
  elapsed=time.perf_counter()-start;dest=ROOT/'outputs'/f'fish-15-{uuid.uuid4().hex}.wav';sf.write(dest,audio,target_sr,subtype='PCM_16');stats=analyze(dest)
  row={**stats,'id':dest.stem,'path':str(dest.relative_to(ROOT)),'model_id':'fish-speech-1.5-cpu','voice':'authorized-reference','text':text,'experiment_variant':'FP32 CPU LM and codec' if fp32 else 'BF16 CPU LM and codec','seed':42,'preset':'original','reference':str(path.relative_to(ROOT)),'synthesis_seconds':elapsed,'rtf':elapsed/stats['duration_seconds'],'load_seconds':loaded if i==0 else 0,'conditioning_seconds':conditioning if i==0 else 0,'timestamp':time.time(),'audio_cache':False}
  atomic_json(dest.with_suffix('.json'),row);rows.append(row);atomic_json(ROOT/('reports/fish-fp32.json' if fp32 else 'reports/fish-new-bf16.json'),{'status':'SMOKE_PASS','variant':'Fish Speech 1.5, not current S2-Pro','dtype':'FP32 CPU LM and codec, no compile' if fp32 else 'bfloat16 CPU LM and codec, no compile','rows':rows,'human_validated':False});print('FISH',i,row['rtf'],flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--text',default='Às suas ordens, senhor.');p.add_argument('--repetitions',type=int,choices=[1,2,3],default=3);p.add_argument('--fp32',action='store_true');a=p.parse_args()
 try:main(a.text,a.repetitions,a.fp32)
 except Exception as e:atomic_json(ROOT/'reports/fish-failure.json',{'status':'FAILED_ATTEMPT','error':str(e),'timestamp':time.time()});raise
