"""Official pinned XTTS inference files only; training assets not required."""
from voice_lab.paths import ROOT,read_json
from voice_lab.registry.models import download
meta=next(r for r in read_json(ROOT/'reports/candidate-research.json') if r['repo']=='coqui/XTTS-v2')
for name in ['config.json','vocab.json','speakers_xtts.pth','model.pth']:
 item=next(f for f in meta['files'] if f['name']==name)
 print(name,flush=True)
 download(f"https://huggingface.co/coqui/XTTS-v2/resolve/{meta['revision']}/{name}",ROOT/'models/xtts-v2'/name,item.get('sha256'))
