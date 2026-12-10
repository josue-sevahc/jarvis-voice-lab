import hashlib
from pathlib import Path
import shutil
import time
import uuid
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd
from .paths import ROOT, inside, atomic_json, read_json

def import_reference(source, rights, consent=False, transcript=''):
    if not consent or len(rights.strip())<8:raise ValueError('Document authorization or license and explicitly confirm consent')
    source=Path(source).resolve()
    if source.stat().st_size>40*2**20:raise ValueError('Maximum reference file size: 40 MB')
    info=sf.info(source)
    if not 1<=info.duration<=120 or info.channels>8:raise ValueError('Use 1–120 seconds, at most 8 channels')
    x,sr=sf.read(source,dtype='float32',always_2d=True)
    if not 1<=len(x)/sr<=120 or not np.isfinite(x).all():raise ValueError('Use 1–120 seconds of finite audio')
    x=x.mean(axis=1)
    if np.max(np.abs(x))<1e-4:raise ValueError('Silent reference')
    rid=uuid.uuid4().hex
    target=ROOT/'references'/f'{rid}.wav'
    sf.write(target,x,sr,subtype='PCM_16')
    data={'id':rid,'path':str(target.relative_to(ROOT)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
          'rights':rights,'consent':True,'timestamp':time.time(),'duration_seconds':len(x)/sr,'sample_rate':sr,'transcript':transcript}
    atomic_json(target.with_suffix('.json'),data)
    return data

def list_references():
    return [read_json(p) for p in (ROOT/'references').glob('*.json')]

def authorized(ref):
    path=inside(ref,'references')
    meta=read_json(path.with_suffix('.json'),{})
    if not meta.get('consent') or meta.get('sha256')!=hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('Reference missing valid authorization/integrity record')
    return path,meta

def prepare_dataset(items,name='demo'):
    if not name.replace('-','').isalnum() or len(name)>50:raise ValueError('Invalid dataset name')
    if not items or len(items)>500:raise ValueError('Use 1–500 clips')
    target=inside(ROOT/'datasets'/name,'datasets');target.mkdir(parents=True,exist_ok=True)
    audio=target/'audio';audio.mkdir(exist_ok=True)
    rows=[];details=[]
    for i,item in enumerate(items):
        path,meta=authorized(item['path'])
        text=item.get('text',meta.get('transcript','')).strip()
        if not text or '|' in text or '\n' in text:raise ValueError('Transcript required, without pipe/newline')
        x,sr=sf.read(path,dtype='float32')
        if sr!=22050:
            g=gcd(sr,22050);x=resample_poly(x,22050//g,sr//g)
        dest=audio/f'{i:04d}.wav';sf.write(dest,x,22050,subtype='PCM_16')
        rows.append(f'{dest.name}|{text}');details.append({'audio':dest.name,'text':text,'authorization':meta,'seconds':len(x)/22050})
    (target/'metadata.csv').write_text('\n'.join(rows)+'\n')
    config={'name':name,'sample_rate':22050,'espeak_voice':'pt-br','clips':details,'training_executed':False,
            'total_seconds':sum(r['seconds'] for r in details),'purpose':'Authorized preprocessing demo; not a production corpus'}
    atomic_json(target/'manifest.json',config)
    return {'path':str(target.relative_to(ROOT)),**config}
