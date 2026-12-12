"""Create a private, checksum-verified recovery export without model duplication."""
from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED='c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def files(area): return [p for p in area.rglob('*') if p.is_file()]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--destination',type=Path); ap.add_argument('--include-audio',action='store_true'); a=ap.parse_args()
    stamp=time.strftime('%Y%m%dT%H%M%S%z'); dest=(a.destination or ROOT/'.private'/f'jvl01r6-{stamp}').resolve(); dest.mkdir(parents=True,exist_ok=False)
    ref=ROOT/'references/31f531adb220454a95825ebd78f0e2bc.wav'; ref_hash=sha(ref) if ref.exists() else None
    if ref_hash != EXPECTED: print(f'WARNING: XTTS reference hash={ref_hash}, expected={EXPECTED}')
    copied=[]
    for name in ['.private/jvl01r1-initial','.private/browser-r2','references']:
        src=ROOT/name; out=dest/name.replace('.private/','private/');
        if src.exists(): shutil.copytree(src,out,dirs_exist_ok=True); copied += files(out)
    for name in ['reports/downloads.json','reports/artifact-inventory.json','reports/dependency-check.json','reports/environment.json','reports/disk-accounting.json']:
        src=ROOT/name
        if src.exists(): out=dest/'reports'/src.name; out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,out); copied.append(out)
    output_files=files(ROOT/'outputs') if (ROOT/'outputs').exists() else []
    manifest=[]
    for p in output_files:
        rel=p.relative_to(ROOT); manifest.append({'path':str(rel),'size':p.stat().st_size,'sha256':sha(p)})
    (dest/'outputs-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    meta={'format_version':'jvl-01r6-private-v1','created_at':stamp,'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'coverage':'critical metadata and references copied; generated outputs represented by checksum manifest; models represented by reports only','exclusions':['outputs/*.wav (audio snapshot omitted for disk safety)','models/ (heavy local weights)','venv/cache'],'reference':{'path':'references/31f531adb220454a95825ebd78f0e2bc.wav','sha256':ref_hash,'expected_sha256':EXPECTED,'status':'MATCH' if ref_hash==EXPECTED else 'DIVERGED'},'counts':{'copied_files':len(copied),'output_manifest_files':len(manifest),'references':len(files(dest/'references'))},'status':'RECOVERY_PARTIAL'}
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    checks=[]
    for p in copied+[dest/'outputs-manifest.json',dest/'manifest.json']:
        checks.append(f'{sha(p)}  {p.relative_to(dest)}')
    (dest/'SHA256SUMS').write_text('\n'.join(checks)+'\n')
    print(json.dumps({'backup':str(dest),'size_bytes':sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()),**meta['counts'],'reference':meta['reference'],'status':meta['status']},indent=2))
if __name__=='__main__': main()
