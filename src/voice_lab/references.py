import hashlib
from pathlib import Path
import shutil
import time
import uuid
import unicodedata
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd
from .paths import ROOT, inside, atomic_json, read_json

SOURCE_KINDS = {
    'own_voice': 'Gravação da própria voz',
    'third_party': 'Voz de terceiro com autorização',
    'licensed': 'Referência licenciada',
    'synthetic': 'Referência sintética com direitos de uso compatíveis',
}
SOURCE_DETAILS = {
    'third_party': 'Informe quem autorizou e o registro da autorização para clonagem ou conversão.',
    'licensed': 'Informe a licença e a origem que permitem clonagem ou conversão.',
    'synthetic': 'Informe o gerador, a origem e os direitos de uso da referência sintética.',
}

class ReferenceValidationError(ValueError):
    def __init__(self, errors):
        self.errors = errors
        super().__init__(' '.join(errors.values()))

def clean_text(value):
    return ' '.join(unicodedata.normalize('NFC', value or '').split())

def reference_authorization(rights='', consent=False, source_kind=''):
    rights = clean_text(rights)
    source_kind = clean_text(source_kind)
    errors = {}
    # FormData serializes booleans as strings. Never treat "false" as truthy.
    if isinstance(consent, str):
        value = clean_text(consent).casefold()
        consent = value in ('true', '1', 'on', 'yes')
        if value not in ('true', '1', 'on', 'yes', 'false', '0', 'off', 'no', ''):
            errors['consent'] = 'Confirmação inválida. Marque a autorização explicitamente.'
    if consent is not True:
        errors.setdefault('consent', 'Confirme que tem autorização para usar esta referência em clonagem ou conversão.')
    if not source_kind:
        # Compatibility with the old API/CLI and decomposed Portuguese input.
        key = ''.join(c for c in unicodedata.normalize('NFKD', rights.casefold()) if not unicodedata.combining(c))
        if key in ('propria', 'voz propria', 'minha voz', 'gravacao da propria voz'):
            source_kind = 'own_voice'
        elif len(rights) >= 8:
            source_kind = 'legacy_documented'
        else:
            errors['source_kind'] = 'Selecione a origem da referência; no formato antigo, documente a autorização (mínimo de 8 caracteres).'
    elif source_kind not in SOURCE_KINDS:
        errors['source_kind'] = 'Selecione uma das quatro origens disponíveis.'
    if source_kind in SOURCE_DETAILS and not rights:
        errors['rights'] = SOURCE_DETAILS[source_kind]
    if errors:
        raise ReferenceValidationError(errors)
    return {'source_kind': source_kind, 'rights': rights or SOURCE_KINDS[source_kind], 'consent': True}

def audio_error(message):
    return ReferenceValidationError({'file': message})

def import_reference(source, rights='', consent=False, transcript='', source_kind=''):
    authorization = reference_authorization(rights, consent, source_kind)
    source=Path(source).resolve()
    if source.stat().st_size>40*2**20:raise audio_error('O áudio deve ter no máximo 40 MB.')
    try:info=sf.info(source)
    except (RuntimeError,OSError) as e:raise audio_error('Não foi possível ler o áudio. Use MP3, WAV, FLAC, OGG ou outro formato compatível com libsndfile.') from e
    if not 1<=info.duration<=120:raise audio_error('O áudio deve durar entre 1 e 120 segundos.')
    if info.channels>8:raise audio_error('O áudio deve ter no máximo 8 canais.')
    try:x,sr=sf.read(source,dtype='float32',always_2d=True)
    except (RuntimeError,OSError) as e:raise audio_error('O áudio está danificado ou não pôde ser decodificado.') from e
    if not 1<=len(x)/sr<=120 or not np.isfinite(x).all():raise audio_error('O áudio deve conter entre 1 e 120 segundos de amostras válidas.')
    x=x.mean(axis=1)
    if np.max(np.abs(x))<1e-4:raise audio_error('O áudio está silencioso. Selecione uma referência com voz audível.')
    rid=uuid.uuid4().hex
    target=ROOT/'references'/f'{rid}.wav'
    sf.write(target,x,sr,subtype='PCM_16')
    data={'id':rid,'path':str(target.relative_to(ROOT)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
          **authorization,'authorization_schema':2,'input_format':info.format,'timestamp':time.time(),'duration_seconds':len(x)/sr,'sample_rate':sr,'transcript':unicodedata.normalize('NFC',transcript).strip(),'technical_validation':{'finite':True,'channels':1,'rms':float(np.sqrt(np.mean(x*x))),'clipping_fraction':float(np.mean(np.abs(x)>=.999)),'warnings':['clipping'] if np.mean(np.abs(x)>=.999)>.001 else []}}
    atomic_json(target.with_suffix('.json'),data)
    return data

def list_references():
    return [read_json(p) for p in (ROOT/'references').glob('*.json')]

def authorized(ref):
    path=inside(ref,'references')
    meta=read_json(path.with_suffix('.json'),{})
    if not path.is_file() or meta.get('consent') is not True or meta.get('sha256')!=hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('Reference missing valid authorization/integrity record')
    return path,meta

def segment_reference(reference,start,end,text,normalize=False):
    path,meta=authorized(reference)
    if not isinstance(text,str) or not text.strip() or len(text)>4000:raise ValueError('Reviewed transcript required')
    if not 0<=start<end<=meta['duration_seconds']+.001 or end-start<1:raise ValueError('Segment must last at least 1 second within the reference')
    x,sr=sf.read(path,dtype='float32',always_2d=True);x=x[round(start*sr):round(end*sr)].mean(axis=1)
    if normalize and np.max(np.abs(x))>0:x=x/np.max(np.abs(x))*.85
    temp=ROOT/'references'/f'.segment-{uuid.uuid4().hex}.wav'
    try:
        sf.write(temp,x,sr,subtype='PCM_16')
        result=import_reference(temp,meta['rights'],True,text.strip(),source_kind=meta.get('source_kind','') if meta.get('source_kind')!='legacy_documented' else '')
        result.update(parent_reference=meta['id'],segment_start=start,segment_end=end,volume_normalized=normalize)
        atomic_json(ROOT/result['path'].replace('.wav','.json'),result);return result
    finally:temp.unlink(missing_ok=True)

def prepare_dataset(items,name='demo'):
    if not name.replace('-','').isalnum() or len(name)>50:raise ValueError('Invalid dataset name')
    if not items or len(items)>500:raise ValueError('Use 1–500 clips')
    target=inside(ROOT/'datasets'/name,'datasets')
    if target.exists():
        name=name+'-'+uuid.uuid4().hex[:8];target=inside(ROOT/'datasets'/name,'datasets')
    # Validate the entire request before producing any dataset files.
    for item in items:
        path,meta=authorized(item['path']);text=item.get('text',meta.get('transcript','')).strip()
        if not text or '|' in text or '\n' in text:raise ValueError('Transcript required, without pipe/newline')
    target.mkdir(parents=True,exist_ok=True)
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
