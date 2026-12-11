"""Execute existing JARVIS release test binary READ ONLY, all outputs in lab."""
import json
import os
from pathlib import Path
import re
import subprocess
import time
import psutil
from voice_lab.paths import ROOT,atomic_json
from voice_lab.hardware import guard

def main():
    guard(ram_mb=1700)
    sibling=ROOT.parent/'jarvis';binary=sibling/'t/release/deps/jarvis_lib-76a56cada3cd2829'
    if not binary.is_file():raise RuntimeError('Pinned pre-existing JARVIS binary is absent; do not rebuild sibling')
    out=ROOT/'outputs/native-baseline';out.mkdir(exist_ok=True)
    env={**os.environ,'JARVIS_TTS_DIR':str(Path.home()/'.local/share/dev.jarvis.os/tts'),'JARVIS_TTS_OUT':str(out),
         'JARVIS_TTS_VOICES':'cadu,miro','JARVIS_TTS_THREADS':'2'}
    env.pop('JARVIS_WHISPER',None)
    logfile=ROOT/'reports/logs/native-baseline.log'
    t=time.monotonic();peak=0
    with logfile.open('w') as log:
        p=subprocess.Popen([str(binary),'speech::tests::speech_samples','--ignored','--exact','--nocapture'],cwd=ROOT,env=env,stdout=log,stderr=log)
        try:
            while p.poll() is None:
                try:peak=max(peak,psutil.Process(p.pid).memory_info().rss)
                except psutil.Error:pass
                if time.monotonic()-t>360:raise TimeoutError('Native baseline timeout')
                if psutil.virtual_memory().available<500*2**20:raise RuntimeError('Native memory guard')
                time.sleep(.05)
        finally:
            if p.poll() is None:p.terminate();p.wait(5)
    text=logfile.read_text();rows=[]
    pattern=r'(cadu|miro) (\S+) #(\d+): first ([\d.]+)s; warm avg ([\d.]+)s; audio ([\d.]+)s; RTF ([\d.]+); pitch ([\d.]+) Hz; peak (\d+); clipped (\d+)'
    for m in re.finditer(pattern,text):
        v,s,i,first,warm,seconds,rtf,f0,pk,cl=m.groups()
        rows.append({'voice':v,'speed':s,'phrase':int(i),'first_call_seconds':float(first),'warm_mean_two_calls_seconds':float(warm),
                     'audio_seconds_rounded':float(seconds),'rtf_rounded':float(rtf),'estimated_f0_hz':float(f0),'peak_pcm16':int(pk),'clipped_samples':int(cl)})
    report={'runtime':'existing Rust/Sherpa release binary','binary':str(binary),'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-t,
            'peak_process_rss_mb':peak/2**20,'rows':rows,'historical_cadu_rtf':[.30,.33],'historical_miro_rtf':[.24,.26],
            'scope':'5 upstream phrases × 2 speeds × 3 calls; warm statistic is mean of last 2, not lab median over 45',
            'workspace_write_scope':str(ROOT),'sibling_rebuilt':False}
    atomic_json(ROOT/'reports/native-baseline.json',report)
    print('NATIVE',p.returncode,len(rows),'rows',round(peak/2**20),'MB',flush=True)
    if p.returncode or len(rows)!=20:raise RuntimeError(f'Native baseline failed: exit {p.returncode}, {len(rows)} rows; see {logfile.relative_to(ROOT)}')
if __name__=='__main__':main()
