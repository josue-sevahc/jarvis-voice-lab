"""Original Voice Design with Qwen Q4; no reference to any real person."""
import argparse,json,os,subprocess,time,uuid
from .paths import ROOT,atomic_json,read_json
from .hardware import guard
from .processing.dsp import analyze
STYLES={
 'formal':'A mature Brazilian male voice, low and warm register, calm, articulate and formal. Precise consonants, measured pace, restrained emotion, natural Brazilian Portuguese. An original fictional assistant voice.',
 'assistant':'A Brazilian male assistant with a clear medium-low register, composed, courteous and confident. Natural pauses and concise delivery, precise diction, no theatrical growl. An original fictional voice.'}
def generate(text,style='formal',device='CPU',description=None,cancel_event=None):
 if not isinstance(text,str) or not 1<=len(text.strip())<=600:raise ValueError('Voice Design text requires1–600characters')
 if style not in STYLES:raise ValueError('Unknown voice style')
 description=description or STYLES[style]
 if not 1<=len(description)<=1000:raise ValueError('Voice description requires1–1000characters')
 guard(ram_mb=2200,disk_mb=300)
 import fcntl
 lease=(ROOT/'.cache/runtime.lock').open('a');fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:
  binary=ROOT/'external/qwentts.cpp/build-vulkan/qwen-tts-context1024'
  if not binary.exists():binary=ROOT/'external/qwentts.cpp/build-vulkan/qwen-tts'
  if not binary.exists():binary=ROOT/'external/qwentts.cpp/build-cpu/qwen-tts'
  if not binary.exists():raise ValueError('Build the local qwen-tts runtime first')
  if device not in ['CPU','Vulkan0']:raise ValueError('Supported device CPU or Vulkan0')
  rid=uuid.uuid4().hex;target=ROOT/'outputs'/f'{rid}.wav';log=ROOT/'reports/logs'/f'voicedesign-{rid}.log';base=ROOT/'models/qwen-voicedesign'
  args=[str(binary),'--model',str(base/'qwen-talker-1.7b-voicedesign-Q4_K_M.gguf'),'--codec',str(base/'qwen-tokenizer-12hz-Q4_K_M.gguf'),'--device',device,'--lang','Portuguese','--instruct',description,'--max-new','160','--seed','42','--codec-chunk-dur','0.8','-o','-']
  started=time.perf_counter()
  import signal,psutil
  peak=0;first_pcm=None
  with log.open('w') as f,target.open('wb') as audio_out:
   p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=audio_out,stderr=f,cwd=ROOT,start_new_session=True)
   try:
    p.stdin.write((text+'\n').encode());p.stdin.close()
    while p.poll() is None:
     try:peak=max(peak,psutil.Process(p.pid).memory_info().rss)
     except psutil.Error:pass
     if first_pcm is None and target.stat().st_size>4096:first_pcm=time.perf_counter()-started
     if cancel_event and cancel_event.is_set():raise InterruptedError('Voice Design cancelled')
     if psutil.virtual_memory().available<700*2**20:raise RuntimeError('Voice Design stopped at700MiB RAM floor')
     if time.perf_counter()-started>240:raise TimeoutError('Voice Design timeout')
     time.sleep(.04)
   finally:
    if p.poll() is None:
     os.killpg(p.pid,signal.SIGTERM)
     try:p.wait(3)
     except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
  elapsed=time.perf_counter()-started
  if p.returncode or not target.exists():raise RuntimeError(f'Voice Design failed exit {p.returncode}; {log.relative_to(ROOT)}')
  tail=log.read_text()[-8000:]
  rewrapped=target.with_suffix('.rewrapped.wav')
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(target),'-c:a','pcm_s16le',str(rewrapped)],check=True,capture_output=True,timeout=30)
  rewrapped.replace(target)
  stats=analyze(target)
  # A token cap can produce an apparently valid truncated WAV. Preserve the
  # sample but do not automatically mark it as a complete generation.
  import re
  eos=re.search(r'EOS at step (\d+)',tail)
  if eos is None:raise RuntimeError(f'No EOS confirmation; reject possible truncation. See {log.relative_to(ROOT)}')
  capped=False
  result={**stats,'id':rid,'model_id':'qwen-voicedesign-q4','runtime_variant':binary.name,'codec_streaming':True,'voice':style,'text':text,'preset':'original','device':device,'description':description,'worker_peak_rss_mb':peak/2**20,'first_audio_seconds':first_pcm,'metric_scope':'cold CLI end-to-end; model load included, not persistent warm latency','path':str(target.relative_to(ROOT)),'total_seconds':elapsed,'rtf':elapsed/stats['duration_seconds'],'cold':True,'load_included':True,'token_cap':160,'truncation_status':'EOS_CONFIRMED','eos_step':int(eos.group(1)),'audio_cache':False,'timestamp':time.time(),'log':str(log.relative_to(ROOT))}
  from .anomalies import scan
  result['anomalies']=scan(result)['flags']
  atomic_json(target.with_suffix('.json'),result)
  d=read_json(ROOT/'reports/voice-design.json',{'status':'SMOKE_PASS','rows':[],'human_validated':False});d['rows'].append(result);atomic_json(ROOT/'reports/voice-design.json',d)
  return result
 finally:
  fcntl.flock(lease,fcntl.LOCK_UN);lease.close()
