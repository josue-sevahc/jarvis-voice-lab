"""XTTS v2 CPU smoke with an authorized synthetic reference; no manager downloads."""
import sys,time,uuid
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.hardware import guard
from voice_lab.references import authorized
from voice_lab.processing.dsp import analyze

def main(text='Às suas ordens, senhor.',reference=None,repetitions=3):
 guard(ram_mb=4000,disk_mb=250)
 if not (ROOT/'models/xtts-v2/model.pth').exists():raise RuntimeError('Prepare official pinned XTTS weights first; no automatic model-manager download')
 import fcntl
 lease=(ROOT/'.cache/runtime.lock').open('a');fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
 import torch,numpy as np,soundfile as sf
 torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(42)
 from TTS.tts.configs.xtts_config import XttsConfig,XttsArgs,XttsAudioConfig
 from TTS.config.shared_configs import BaseDatasetConfig
 from TTS.tts.models.xtts import Xtts
 # Whitelist only the official checkpoint's known config classes. No generic
 # pickle fallback or arbitrary user model path is accepted.
 torch.serialization.add_safe_globals([XttsConfig,XttsArgs,XttsAudioConfig,BaseDatasetConfig])
 base=ROOT/'models/xtts-v2';config=XttsConfig();config.load_json(str(base/'config.json'))
 t=time.perf_counter();model=Xtts.init_from_config(config);model.load_checkpoint(config,checkpoint_dir=str(base),eval=True,use_deepspeed=False)
 load=time.perf_counter()-t
 # Avoid torchcodec/PyAV decoder incompatibilities; supply PCM to the exact
 # upstream conditioning code via its local audio-loading boundary.
 import TTS.tts.models.xtts as implementation
 from scipy.signal import resample_poly
 import math
 def load_pcm(path,sampling_rate):
  pcm,sr=sf.read(path,dtype='float32',always_2d=True);pcm=pcm.mean(axis=1)
  if sr!=sampling_rate:
   d=math.gcd(sr,sampling_rate);pcm=resample_poly(pcm,sampling_rate//d,sr//d).astype(np.float32)
  return torch.from_numpy(pcm)[None]
 implementation.load_audio=load_pcm
 clips=read_json(ROOT/'datasets/synthetic-kokoro/manifest.json')['clips'];ref=min((r for r in clips if r['seconds']>=2),key=lambda r:r['seconds'])
 path,_=authorized(reference or ref['authorization']['path']);t=time.perf_counter();gpt,embedding=model.get_conditioning_latents(audio_path=[str(path)],gpt_cond_len=3,gpt_cond_chunk_len=3,max_ref_length=4);condition=time.perf_counter()-t;rows=[]
 for i in range(repetitions):
  t=time.perf_counter()
  result=model.inference(text,'pt',gpt,embedding,temperature=.65,do_sample=False,enable_text_splitting=False)
  elapsed=time.perf_counter()-t;rid=uuid.uuid4().hex;dest=ROOT/'outputs'/f'{rid}.wav';sf.write(dest,result['wav'],24000,subtype='PCM_16');stats=analyze(dest)
  row={**stats,'id':rid,'path':str(dest.relative_to(ROOT)),'model_id':'xtts-v2-cpu','voice':'authorized-reference','text':text,'preset':'original','reference':str(path.relative_to(ROOT)),'synthesis_seconds':elapsed,'rtf':elapsed/stats['duration_seconds'],'load_seconds':load if i==0 else 0,'conditioning_seconds':condition if i==0 else 0,'cold':i==0,'audio_cache':False,'timestamp':time.time()}
  from voice_lab.anomalies import scan
  row['anomalies']=scan(row)['flags']
  atomic_json(dest.with_suffix('.json'),row);rows.append(row);atomic_json(ROOT/'reports/xtts.json',{'status':'SMOKE_ANOMALY' if any(r.get('anomalies') for r in rows) else 'SMOKE_PASS','variant':'Official XTTS v2 via maintained coqui-tts 0.28 CPU','license':'CPML weights','rows':rows,'human_validated':False});print('XTTS',i,row['rtf'],flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--text',default='Às suas ordens, senhor.');p.add_argument('--reference');p.add_argument('--repetitions',type=int,choices=[1,2,3],default=3);a=p.parse_args()
 try:main(a.text,a.reference,a.repetitions)
 except Exception as e:atomic_json(ROOT/'reports/xtts-failure.json',{'status':'FAILED_ATTEMPT','error':str(e),'timestamp':time.time()});raise
