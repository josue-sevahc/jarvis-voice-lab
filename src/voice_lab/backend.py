"""Bound model facade implementing the public laboratory contract."""
from .contracts import AudioResult
from .registry.models import get,installed
from .runtime import runtime

class LabBackend:
    def __init__(self,model_id='piper-cadu',threads=2):
        self.spec=get(model_id);self.backend_id=model_id;self.threads=threads
    def available_voices(self):return list(self.spec['voices'])
    def capabilities(self):return {k:self.spec[k] for k in ['capabilities','languages','devices','format']}
    def load(self):return runtime.ensure(self.backend_id,self.threads)
    def warmup(self):return self.synthesize('Todos os sistemas estão operacionais.')
    def synthesize(self,text,**kwargs):
        if 'tts' not in self.spec['capabilities']:raise NotImplementedError('Backend does not synthesize speech')
        r=runtime.synthesize(text,self.backend_id,threads=self.threads,**kwargs)
        return AudioResult(r['path'],r['sample_rate'],r['duration_seconds'],self.backend_id,r['voice'],r)
    def convert(self,source,reference,**kwargs):
        if 'conversion' not in self.spec['capabilities']:raise NotImplementedError('Backend does not support conversion')
        r=runtime.convert(source,reference,self.threads,**kwargs)
        return AudioResult(r['path'],r['sample_rate'],r['duration_seconds'],self.backend_id,r['voice'],r)
    def health(self):return {'available':installed(self.spec),**runtime.health()}
    def cancel(self):runtime.cancel()
    def unload(self):runtime.unload()
