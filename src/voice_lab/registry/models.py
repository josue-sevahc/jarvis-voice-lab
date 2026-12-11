import hashlib
import fcntl
import tarfile
import time
from pathlib import Path
import requests
from ..paths import ROOT, inside, atomic_json, read_json
from ..hardware import guard

def catalog():
    entries=read_json(ROOT/"benchmarks/catalog.json", [])+read_json(ROOT/'.private/trained-models.json',[])
    return list({m['id']:m for m in entries}.values())

def register_trained(model):
    inside(model['path'],'outputs')
    if model.get('preparation')!='local-training' or model.get('quality_ready') is not False:raise ValueError('Experimental training metadata required')
    with (ROOT/'reports/trained-models.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        rows=read_json(ROOT/'.private/trained-models.json',[])+[model]
        atomic_json(ROOT/'.private/trained-models.json',list({m['id']:m for m in rows}.values()))

def get(model_id):
    return next((m for m in catalog() if m["id"] == model_id), None) or (_ for _ in ()).throw(ValueError("Unknown model"))

def installed(model):
    return Path(model["path"]).is_file() if model["runtime"]=="espeak" else (Path(model["path"])/model["model"]).is_file()

def listing():
    return [{**m, "installed": installed(m), "primary_model_bytes": (Path(m["path"])/m["model"]).stat().st_size if m["runtime"]!="espeak" and installed(m) else 0, "size_bytes": sum(p.stat().st_size for p in Path(m['path']).rglob('*') if p.is_file()) if Path(m['path']).is_dir() else 0} for m in catalog()]

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(2**20),b""): h.update(b)
    return h.hexdigest()

def download(url, target, expected=None,cancel_event=None,expected_source='upstream pinned'):
    target=inside(target,"models")
    target.parent.mkdir(parents=True,exist_ok=True)
    manifest=read_json(ROOT/"reports/downloads.json",{})
    key=str(target.relative_to(ROOT))
    prior=manifest.get(key,{})
    if target.exists() and (expected or prior.get("sha256")) == sha256(target):
        return prior
    t=time.monotonic()
    if cancel_event and cancel_event.is_set():raise InterruptedError('Download cancelled')
    part=target.with_suffix(target.suffix+".part")
    try:
        with requests.get(url,stream=True,timeout=(20,60)) as r:
            r.raise_for_status()
            size=int(r.headers.get("content-length",0))
            guard(disk_mb=max(300,size/2**20+300))
            with part.open("wb") as f:
                for chunk in r.iter_content(2**20):
                    if cancel_event and cancel_event.is_set():raise InterruptedError('Download cancelled')
                    guard(disk_mb=200)
                    if time.monotonic()-t > 1200: raise TimeoutError("Download exceeded 20 minutes")
                    f.write(chunk)
        digest=sha256(part)
        if expected and digest!=expected: raise ValueError("Model SHA-256 mismatch")
        part.replace(target)
        record={"url":url,"sha256":digest,"bytes":target.stat().st_size,"seconds":time.monotonic()-t,
                "digest_source":expected_source if expected else "local TOFU; verify upstream before redistribution"}
        # Independent downloads may finish concurrently; merge under a lock.
        with (ROOT/'reports/downloads.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            manifest=read_json(ROOT/'reports/downloads.json',{})
            manifest[key]=record
            atomic_json(ROOT/"reports/downloads.json",manifest)
        return record
    finally:
        part.unlink(missing_ok=True)

def prepare(model_id,cancel_event=None):
    m=get(model_id)
    if installed(m): return {"id":model_id,"status":"installed","path":m['path']}
    if m.get('preparation')=='local-training':raise ValueError('Run the authorized training/export scripts to recreate this experimental artifact')
    if m.get('derived_preparation')=='sherpa_metadata':
        import subprocess,sys
        subprocess.run([sys.executable,str(ROOT/'scripts/runtime_comparison.py')],cwd=ROOT,check=True,capture_output=True,timeout=60)
        if not installed(m):raise RuntimeError('Derived metadata preparation failed')
        return {'id':model_id,'status':'prepared','path':m['path']}
    guard(disk_mb=m["estimated_mb"]+400)
    target=inside(m['path'],"models")
    if m.get("archive"):
        archive=ROOT/"models"/(target.name+".tar.bz2")
        download(m['source'],archive,m.get('sha256'),cancel_event)
        with tarfile.open(archive) as t:
            for member in t.getmembers():
                if member.issym() or member.islnk() or member.isdev(): raise ValueError("Unsupported archive member")
                inside(ROOT/"models"/member.name,"models")
            t.extractall(ROOT/"models",filter="data")
    else:
        for f in m['files']: download(f['url'],target/f['name'],f.get('sha256'),cancel_event)
    if not installed(m): raise RuntimeError("Prepared artifact does not match catalog")
    return {"id":model_id,"status":"prepared","path":str(target)}
