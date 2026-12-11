"""Trace actual Piper worker network syscalls; no host firewall changes."""
import os,subprocess,sys
from voice_lab.paths import ROOT,atomic_json
if '--child' in sys.argv:
 from voice_lab.runtime import runtime
 try:
  r=runtime.synthesize('Todos os sistemas estão operacionais.','piper-cadu')
  atomic_json(ROOT/'reports/offline-native-audio.json',r)
 finally:runtime.unload()
else:
 trace=ROOT/'reports/logs/offline-network.strace'
 p=subprocess.run(['strace','-f','-e','trace=network','-o',str(trace),sys.executable,__file__,'--child'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,timeout=60)
 lines=trace.read_text().splitlines();internet=[x for x in lines if ('AF_INET' in x or 'AF_INET6' in x) and any(y in x for y in ['connect(','sendto(','sendmsg('])]
 atomic_json(ROOT/'reports/offline-native.json',{'status':'PASS' if p.returncode==0 and not internet else 'FAIL','exit_code':p.returncode,'internet_transmission_syscalls':internet,'socket_creation_syscalls':[x for x in lines if 'socket(' in x],'trace':str(trace.relative_to(ROOT)),'scope':'Piper Cadu CPU actual worker and descendants, load plus one dynamic synthesis; not a universal proof for every candidate','stderr':p.stderr[-1200:]})
 print('native offline',p.returncode,'internet calls',len(internet))
