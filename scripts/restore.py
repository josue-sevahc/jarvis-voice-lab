"""Validate and restore a private export into a new empty directory only."""
from __future__ import annotations
import argparse, hashlib, json, shutil
from pathlib import Path
def sha(p):
 h=hashlib.sha256();
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('backup',type=Path); ap.add_argument('destination',type=Path); a=ap.parse_args(); b=a.backup.resolve(); d=a.destination.resolve()
 if not (b/'manifest.json').exists() or d.exists(): raise SystemExit('destination must be absent and backup must contain manifest.json')
 sums=(b/'SHA256SUMS').read_text().splitlines(); bad=[]
 for line in sums:
  digest,rel=line.split('  ',1); p=b/rel
  if not p.is_file() or sha(p)!=digest: bad.append(rel)
 if bad: raise SystemExit('checksum failure: '+', '.join(bad[:5]))
 shutil.copytree(b,d)
 print(json.dumps({'status':'PASS','destination':str(d),'verified_files':len(sums),'manifest':json.loads((b/'manifest.json').read_text())},indent=2))
if __name__=='__main__': main()
