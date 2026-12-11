"""Concrete engines. Imported only inside an isolated worker."""
from pathlib import Path
import json
import subprocess
import numpy as np
import soundfile as sf

class LocalEngine:
    def __init__(self, model, threads=2):
        self.spec=model
        self.threads=threads
        self.kind=model['runtime']
        base=Path(model['path'])
        if self.kind=='xtts':
            from .xtts import XttsCPU
            self.model=XttsCPU(model,threads)
        elif self.kind=='kokoro-native':
            import torch
            torch.set_num_threads(threads);torch.set_num_interop_threads(1)
            from kokoro import KModel,KPipeline
            self.model=KPipeline(lang_code='p',model=KModel(config=str(base/'config.json'),model=str(base/model['model'])).to('cpu'),repo_id='hexgrad/Kokoro-82M')
            self.styles={v:torch.load(base/'voices'/f'{v}.pt',map_location='cpu',weights_only=True) for v in model['voices']}
        elif self.kind=='chatterbox-onnx':
            from .chatterbox_onnx import ChatterboxONNX
            self.model=ChatterboxONNX(model,threads)
        elif self.kind=='openvoice':
            from .openvoice import OpenVoiceConverter
            self.model=OpenVoiceConverter(model,threads)
        elif self.kind.startswith('sherpa'):
            import sherpa_onnx as s
            if self.kind=='sherpa-vits':
                config_path=base/model.get('config',model['model']+'.json')
                inference=json.loads(config_path.read_text()).get('inference',{}) if config_path.exists() else {}
                voice=s.OfflineTtsVitsModelConfig(model=str(base/model['model']),tokens=str(base/model.get('tokens','tokens.txt')),data_dir=model.get('espeak_data',str(base/'espeak-ng-data')),
                    noise_scale=inference.get('noise_scale',.667),noise_scale_w=inference.get('noise_w',.8),length_scale=inference.get('length_scale',1.0))
                config=s.OfflineTtsModelConfig(vits=voice,num_threads=threads,provider='cpu')
            else:
                voice=s.OfflineTtsKokoroModelConfig(model=str(base/model['model']),voices=str(base/'voices.bin'),tokens=str(base/model.get('tokens','tokens.txt')),data_dir=str(base/'espeak-ng-data'),lang='pt-br')
                config=s.OfflineTtsModelConfig(kokoro=voice,num_threads=threads,provider='cpu')
            self.model=s.OfflineTts(s.OfflineTtsConfig(model=config,max_num_sentences=1))
        elif self.kind=='piper':
            import onnxruntime as ort
            from piper_tts import PiperVoice, PiperConfig
            from piper_tts.voice import ESPEAK_DATA_DIR
            opts=ort.SessionOptions();opts.intra_op_num_threads=threads;opts.inter_op_num_threads=1
            self.model=PiperVoice(config=PiperConfig.from_dict(json.loads((base/(model['model']+'.json')).read_text())),
                session=ort.InferenceSession(str(base/model['model']),sess_options=opts,providers=['CPUExecutionProvider']),
                espeak_data_dir=ESPEAK_DATA_DIR,download_dir=base)
        elif self.kind=='kokoro-onnx':
            import onnxruntime as ort
            from kokoro_onnx import Kokoro
            opts=ort.SessionOptions();opts.intra_op_num_threads=threads;opts.inter_op_num_threads=1
            self.model=Kokoro.from_session(ort.InferenceSession(str(base/model['model']),sess_options=opts,providers=['CPUExecutionProvider']),str(base/'voices-v1.0.bin'))
        elif self.kind=='espeak':
            self.model=None
        else: raise ValueError('Unsupported runtime')
        import importlib.metadata as md
        self.environment={name:md.version(name) for name in ['piper-tts','sherpa-onnx','onnxruntime','kokoro-onnx','numpy']}
        if self.kind=='kokoro-onnx':
            import phonemizer
            self.environment['phonemizer_module']=getattr(phonemizer,'__version__','unknown')

    def synthesize(self,text,voice,speed,path,reference=None,generation_controls=None):
        if voice not in self.spec['voices']: raise ValueError('Voice does not belong to selected model')
        if self.kind=='xtts':
            if speed!=1:raise ValueError('XTTS adapter currently validates speed1 only; use reversible DSP tempo for experiments')
            x,sr=self.model.synthesize(text,reference)
        elif self.kind=='kokoro-native':
            import torch
            with torch.inference_mode():
                chunks=list(self.model(text,voice=self.styles[voice],speed=speed))
            x=np.concatenate([c.audio.detach().cpu().numpy() for c in chunks]);sr=24000
        elif self.kind=='chatterbox-onnx':
            allowed={'seed','temperature','top_p','top_k','repetition_penalty','exaggeration'}
            controls={k:v for k,v in (generation_controls or {}).items() if k in allowed}
            x,sr=self.model.synthesize(text,reference,**controls)
        elif self.kind.startswith('sherpa'):
            a=self.model.generate(text,sid=self.spec['voices'][voice],speed=speed)
            x,sr=a.samples,a.sample_rate
        elif self.kind=='piper':
            from piper_tts import SynthesisConfig
            chunks=list(self.model.synthesize(text,SynthesisConfig(length_scale=1/speed)))
            x=np.concatenate([c.audio_float_array for c in chunks]); sr=chunks[0].sample_rate
        elif self.kind=='kokoro-onnx':
            x,sr=self.model.create(text,voice=voice,speed=speed,lang='pt-br')
        else:
            subprocess.run(['espeak-ng','-v','pt-br','-s',str(round(165*speed)),'-w',str(path),'--',text],check=True,capture_output=True,timeout=60)
            return
        if not len(x) or not np.isfinite(x).all(): raise ValueError('Invalid audio')
        sf.write(path,x,sr,subtype='PCM_16')
