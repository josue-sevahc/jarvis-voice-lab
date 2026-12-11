"""Launch only a specified lab experiment; kill that process tree on limits.

Usage: python scripts/bounded.py --seconds 300 --min-free-mb 700 -- python ...
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
import psutil

p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=300);p.add_argument('--min-free-mb',type=int,default=700);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
cmd=a.command[1:] if a.command and a.command[0]=='--' else a.command
root=Path(__file__).resolve().parents[1]
env={**os.environ,'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','HF_HOME':str(root/'.cache/huggingface'),
     'TORCH_HOME':str(root/'.cache/torch'),'NUMBA_CACHE_DIR':str(root/'.cache/numba'),'MPLCONFIGDIR':str(root/'.cache/matplotlib')}
process=subprocess.Popen(cmd,cwd=root,env=env,start_new_session=True)
peak=0;start=time.monotonic();reason=None
while process.poll() is None:
    try:peak=max(peak,sum(p.memory_info().rss for p in [psutil.Process(process.pid)]+psutil.Process(process.pid).children(recursive=True)))
    except psutil.Error:pass
    if time.monotonic()-start>a.seconds:reason='timeout'
    if psutil.virtual_memory().available<a.min_free_mb*2**20:reason='RAM floor'
    if reason:
        import signal
        # Workers deliberately own sessions; include descendants explicitly.
        try:descendants=psutil.Process(process.pid).children(recursive=True)
        except psutil.Error:descendants=[]
        for child in reversed(descendants):
            try:child.terminate()
            except psutil.Error:pass
        os.killpg(process.pid,signal.SIGTERM)
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
        _,alive=psutil.wait_procs(descendants,timeout=2)
        for child in alive:
            try:child.kill()
            except psutil.Error:pass
        break
    time.sleep(.1)
print(f'BOUNDARY: exit={process.returncode} seconds={time.monotonic()-start:.2f} peak_tree_rss_mb={peak/2**20:.2f} stop={reason}',flush=True)
sys.exit(process.returncode if not reason else 124)
