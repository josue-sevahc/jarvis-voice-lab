"""PT conditioning loop following the upstream ONNX model card (MIT).

Origin: onnx-community/chatterbox-multilingual-ONNX; no default speaker is downloaded.
Q4 is a multilingual export, distinct from Resemble's PT-BR V3 fine-tune.
"""
import hashlib
from pathlib import Path
import time
import numpy as np
import onnxruntime as ort
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd
from tokenizers import Tokenizer

class ChatterboxONNX:
    def __init__(self,model,threads):
        base=Path(model['path']);opts=ort.SessionOptions();opts.intra_op_num_threads=threads;opts.inter_op_num_threads=1
        self.sessions={k:ort.InferenceSession(str(base/'onnx'/f'{v}.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
            for k,v in {'speech':'speech_encoder','embed':'embed_tokens','lm':'language_model_q4','decoder':'conditional_decoder'}.items()}
        self.tokenizer=Tokenizer.from_file(str(base/'tokenizer.json'));self.conditioning={};self.last={}

    def synthesize(self,text,reference,max_tokens=250):
        if not reference:raise ValueError('Authorized reference is required')
        key=hashlib.sha256(Path(reference).read_bytes()).hexdigest();hit=key in self.conditioning;t=time.perf_counter()
        if not hit:
            x,sr=sf.read(reference,dtype='float32');g=gcd(sr,24000)
            if sr!=24000:x=resample_poly(x,24000//g,sr//g)
            # Keep conditioning bounded. Consent and integrity checked by caller.
            x=x[:24000*12]
            self.conditioning.clear()
            self.conditioning[key]=self.sessions['speech'].run(None,{'audio_values':x[np.newaxis,:].astype(np.float32)})
        cond,prompt,speaker,features=self.conditioning[key];conditioning=time.perf_counter()-t
        ids=np.array([self.tokenizer.encode('[pt]'+text).ids],np.int64)
        inputs={'input_ids':ids,'position_ids':np.where(ids>=6561,0,np.arange(ids.shape[1])[None,:]-1).astype(np.int64),
                'exaggeration':np.array([.5],np.float32)}
        tokens=np.array([[6561]],np.int64);past=None;stopped=False;start=time.perf_counter()
        for i in range(max_tokens):
            embeds=self.sessions['embed'].run(None,inputs)[0]
            if i==0:
                embeds=np.concatenate([cond,embeds],axis=1);batch,seq,_=embeds.shape
                past={f'past_key_values.{layer}.{kv}':np.zeros([batch,16,0,64],np.float32) for layer in range(30) for kv in ['key','value']}
                mask=np.ones((batch,seq),np.int64)
            logits,*present=self.sessions['lm'].run(None,{'inputs_embeds':embeds,'attention_mask':mask,**past})
            scores=logits[:,-1,:].copy();seen=np.take_along_axis(scores,tokens,axis=1)
            np.put_along_axis(scores,tokens,np.where(seen<0,seen*1.2,seen/1.2),axis=1)
            token=np.argmax(scores,axis=-1,keepdims=True).astype(np.int64);tokens=np.concatenate([tokens,token],axis=1)
            if np.all(token==6562):stopped=True;break
            inputs['input_ids']=token;inputs['position_ids']=np.full((ids.shape[0],1),i+1,np.int64)
            mask=np.concatenate([mask,np.ones((batch,1),np.int64)],axis=1)
            past=dict(zip(past,present))
            if time.perf_counter()-start>150:raise TimeoutError('Autoregressive loop >150 s')
        if not stopped:raise RuntimeError(f'No end-of-speech token within {max_tokens}; truncated generation rejected')
        speech=np.concatenate([prompt,tokens[:,1:-1]],axis=1)
        wav=self.sessions['decoder'].run(None,{'speech_tokens':speech,'speaker_embeddings':speaker,'speaker_features':features})[0]
        self.last={'conditioning_cache_hit':hit,'conditioning_seconds':conditioning,'generated_tokens':i+1,'stopped':stopped}
        return np.asarray(wav).squeeze(),24000
