"""Logical and unique-inode bytes only within lab-owned artifact areas."""
import os,time
from voice_lab.paths import ROOT,atomic_json
from voice_lab.hardware import snapshot
result={}
for area in ['models','outputs','.venv','external','datasets','reports']:
 seen=set();logical=unique=files=0
 for root,dirs,names in os.walk(ROOT/area,followlinks=False):
  dirs[:]=[d for d in dirs if not ( __import__('pathlib').Path(root)/d).is_symlink()]
  for name in names:
   p=__import__('pathlib').Path(root)/name
   if p.is_symlink():continue
   s=p.stat();logical+=s.st_size;files+=1;key=(s.st_dev,s.st_ino)
   if key not in seen:unique+=s.st_size;seen.add(key)
 result[area]={'logical_bytes':logical,'unique_inode_bytes':unique,'files':files}
atomic_json(ROOT/'reports/disk-accounting.json',{'areas':result,'host_snapshot':snapshot(),'timestamp':time.time(),'scope':'Lab only; hardlink savings reflected, sparse-files/filesystem compression not modeled; initial free8.2GiB'})
print(result)
