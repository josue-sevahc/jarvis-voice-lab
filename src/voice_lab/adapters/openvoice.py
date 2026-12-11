"""OpenVoice V2, no base TTS, cloud dependencies or remote code loaders."""
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
from ..paths import ROOT

class OpenVoiceConverter:
    def __init__(self,model,threads):
        import torch
        torch.set_num_threads(threads);torch.set_num_interop_threads(1)
        sys.path.insert(0,str(ROOT/'external/OpenVoice'))
        from openvoice.api import ToneColorConverter,OpenVoiceBaseClass
        base=Path(model['path'])
        # Pinned upstream forwards enable_watermark to a base that rejects it.
        # Initialize that same base explicitly; do not download wavmark weights.
        self.converter=ToneColorConverter.__new__(ToneColorConverter)
        OpenVoiceBaseClass.__init__(self.converter,str(base/'converter/config.json'),device='cpu')
        self.converter.watermark_model=None
        self.converter.version=getattr(self.converter.hps,'_version_','v1')
        state=torch.load(base/'converter/checkpoint.pth',map_location='cpu',weights_only=True)
        missing,unexpected=self.converter.model.load_state_dict(state['model'],strict=False)
        if missing or unexpected:raise ValueError(f'Checkpoint keys differ: {missing}, {unexpected}')
        self.converter.model.eval()
        self.model_hash=hashlib.sha256((base/'converter/checkpoint.pth').read_bytes()).hexdigest()
        self.cache=ROOT/'models/OpenVoiceV2/embeddings';self.cache.mkdir(exist_ok=True)

    def embedding(self,path):
        import torch
        key=hashlib.sha256(Path(path).read_bytes()+self.model_hash.encode()).hexdigest()
        cache=self.cache/(key+'.npy');t=time.perf_counter();hit=cache.exists()
        if hit:se=torch.from_numpy(np.load(cache,allow_pickle=False))
        else:
            se=self.converter.extract_se(str(path))
            np.save(cache,se.detach().cpu().numpy(),allow_pickle=False)
        return se,{'hit':hit,'seconds':time.perf_counter()-t,'key':key}

    def convert(self,source,reference,target,tau=.3):
        t=time.perf_counter();src,a=self.embedding(source);tgt,b=self.embedding(reference);tc=time.perf_counter()
        self.converter.convert(str(source),src,tgt,str(target),tau=tau,message='')
        return {'conditioning_seconds':tc-t,'conversion_seconds':time.perf_counter()-tc,'source_cache':a,'reference_cache':b,
                'watermark':False,'checkpoint_sha256':self.model_hash}
