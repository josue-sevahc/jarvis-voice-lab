"""Manage only this laboratory's localhost service."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import psutil

ROOT=Path(__file__).resolve().parents[1];PID=ROOT/'reports/server.pid'
def owned():
    try:
        process=psutil.Process(int(PID.read_text()))
        if Path(process.cwd()).resolve()!=ROOT or 'voice_lab.cli' not in process.cmdline():raise RuntimeError('PID does not belong to laboratory Studio')
        return process
    except (FileNotFoundError,psutil.NoSuchProcess,ValueError):return None

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['start','stop','status']);a=p.parse_args();proc=owned()
    if a.action=='stop':
        if proc:
            children=proc.children(recursive=True);proc.terminate()
            try:proc.wait(5)
            except psutil.TimeoutExpired:proc.kill()
            for c in children:
                try:c.terminate()
                except psutil.NoSuchProcess:pass
        PID.unlink(missing_ok=True);print('Studio stopped');return
    if a.action=='status':print('running '+str(proc.pid) if proc else 'stopped');return
    if proc:print('http://127.0.0.1:8765 · PID '+str(proc.pid));return
    try:
        with urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=1):raise RuntimeError('Port 8765 already occupied; do not stop an unknown process')
    except urllib.error.URLError:pass
    env={**os.environ,'HF_HOME':str(ROOT/'.cache/huggingface'),'TORCH_HOME':str(ROOT/'.cache/torch'),
         'NUMBA_CACHE_DIR':str(ROOT/'.cache/numba'),'MPLCONFIGDIR':str(ROOT/'.cache/matplotlib')}
    (ROOT/'reports/logs').mkdir(parents=True,exist_ok=True)
    with (ROOT/'reports/logs/studio.log').open('a') as log:
        child=subprocess.Popen([str(ROOT/'.venv/bin/python'),'-m','voice_lab.cli','serve'],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
    PID.write_text(str(child.pid))
    for _ in range(50):
        if child.poll() is not None:raise RuntimeError('Studio failed; see reports/logs/studio.log')
        try:
            with urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=1) as r:
                if r.status==200:print('http://127.0.0.1:8765 · PID '+str(child.pid));return
        except OSError:pass
        time.sleep(.1)
    child.terminate();raise TimeoutError('Studio startup timeout')
if __name__=='__main__':main()
