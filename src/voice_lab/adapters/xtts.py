"""Official local XTTS checkpoint, explicit safe config classes, authorized PCM only."""
import hashlib,math,time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

class XttsCPU:
    def __init__(self,model,threads):
        import torch
        torch.set_num_threads(threads);torch.set_num_interop_threads(1)
        from TTS.tts.configs.xtts_config import XttsConfig,XttsArgs,XttsAudioConfig
        from TTS.config.shared_configs import BaseDatasetConfig
        from TTS.tts.models.xtts import Xtts
        torch.serialization.add_safe_globals([XttsConfig,XttsArgs,XttsAudioConfig,BaseDatasetConfig])
        base=Path(model['path']);config=XttsConfig();config.load_json(str(base/'config.json'))
        self.model=Xtts(config);self.model.load_checkpoint(config,checkpoint_dir=str(base),eval=True,use_deepspeed=False)
        import TTS.tts.models.xtts as implementation
        def pcm(path,sampling_rate):
            x,sr=sf.read(path,dtype='float32',always_2d=True);x=x.mean(axis=1)
            if sr!=sampling_rate:
                d=math.gcd(sr,sampling_rate);x=resample_poly(x,sampling_rate//d,sr//d).astype(np.float32)
            return torch.from_numpy(x)[None]
        implementation.load_audio=pcm
        self.cache={};self.last={}

    def synthesize(self,text,reference):
        import torch
        if not reference:raise ValueError('XTTS requires an authorized reference')
        if len(text)>500:raise ValueError('XTTS CPU: keep each sentence under500 characters')
        key=hashlib.sha256(Path(reference).read_bytes()).hexdigest();hit=key in self.cache;t=time.perf_counter()
        with torch.inference_mode():
            if not hit:
                self.cache.clear();self.cache[key]=self.model.get_conditioning_latents(audio_path=[str(reference)],gpt_cond_len=3,gpt_cond_chunk_len=3,max_ref_length=4)
            conditioning=time.perf_counter()-t;gpt,speaker=self.cache[key]
            result=self.model.inference(text,'pt',gpt,speaker,do_sample=False,enable_text_splitting=False)
        self.last={'conditioning_cache_hit':hit,'conditioning_seconds':conditioning,'reference_sha256':key,'conditioning_max_seconds':4,'strategy':'reference-conditioned XTTS, greedy CPU'}
        return np.asarray(result['wav'],np.float32),24000
