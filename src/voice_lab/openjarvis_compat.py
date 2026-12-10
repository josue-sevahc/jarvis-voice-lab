"""Standalone implementation of the upstream TTSBackend/TTSResult interface."""
import subprocess
from .upstream.tts import TTSBackend,TTSResult
from .backend import LabBackend
from .paths import ROOT

class VoiceLabTTSBackend(TTSBackend):
    backend_id='voice_lab'
    def __init__(self,model_id='piper-cadu',threads=2):self.lab=LabBackend(model_id,threads)
    def available_voices(self):return self.lab.available_voices()
    def health(self):return self.lab.health()['available']
    def synthesize(self,text,*,voice_id='',speed=1.0,output_format='mp3'):
        if output_format not in ['wav','mp3']:raise ValueError('Supported formats: wav, mp3')
        r=self.lab.synthesize(text,voice=voice_id,speed=speed)
        path=ROOT/r.path
        if output_format=='mp3':
            audio=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-f','mp3','pipe:1'],capture_output=True,check=True,timeout=60).stdout
        else:audio=path.read_bytes()
        return TTSResult(audio=audio,format=output_format,duration_seconds=r.duration_seconds,voice_id=r.voice_id,
                         sample_rate=r.sample_rate,metadata={'runtime':'voice-lab worker','source':r.path,**r.metadata})
