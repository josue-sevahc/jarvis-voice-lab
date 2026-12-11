"""Opt-in editable pronunciation experiments; original text always retained."""
import hashlib
import re
from .paths import ROOT,read_json,atomic_json

DEFAULT={'Python':'páiton','TypeScript':'táip script','Docker':'dóquer','PostgreSQL':'póstgres quiu él',
         'GitHub':'guít rãb','Rust':'râst','API':'a pê i','HTTP':'agá tê tê pê','CPU':'cê pê u',
         'GPU':'gê pê u','RAM':'rãm','JARVIS':'djárvis'}
def dictionary():return read_json(ROOT/'reports/pronunciation.json',{'generic':DEFAULT,'models':{}})
def save(data):
    if set(data)!={'generic','models'} or not isinstance(data['generic'],dict) or not isinstance(data['models'],dict):raise ValueError('Use generic and models dictionaries')
    for group in [data['generic'],*data['models'].values()]:
        if not isinstance(group,dict) or len(group)>100:raise ValueError('Dictionary maximum 100 entries per model')
        for k,v in group.items():
            if not isinstance(k,str) or not isinstance(v,str) or not 1<=len(k)<=80 or not 1<=len(v)<=120:raise ValueError('Invalid pronunciation entry')
    atomic_json(ROOT/'reports/pronunciation.json',data);return data
def transform(text,mode='original',model_id=''):
    if mode not in ['original','normalized','model']:raise ValueError('Unknown pronunciation mode')
    data=dictionary();entries={} if mode=='original' else {**data['generic'],**(data['models'].get(model_id,{}) if mode=='model' else {})}
    actual=text
    if entries:
        rx=re.compile(r'(?<!\w)('+ '|'.join(re.escape(k) for k in sorted(entries,key=len,reverse=True))+r')(?!\w)',re.I)
        lower={k.casefold():v for k,v in entries.items()};actual=rx.sub(lambda m:lower[m.group().casefold()],text)
    return {'original_text':text,'engine_text':actual,'pronunciation_mode':mode,
            'pronunciation_dictionary_sha256':hashlib.sha256(__import__('json').dumps(entries,sort_keys=True,ensure_ascii=False).encode()).hexdigest()}
