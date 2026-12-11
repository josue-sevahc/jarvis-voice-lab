"""Lightweight synthesis diagnostics, separate from human assessments."""
import collections,re
import numpy as np
import soundfile as sf
from .paths import ROOT,inside

def scan(row):
    path=inside(row['path'],'outputs');text=row.get('engine_text',row.get('text',''));words=re.findall(r'\w+',text.lower())
    flags=[];data={'flags':flags,'expected_seconds_range':[max(.3,len(words)/5),max(4,len(words)/1.1+2)],'source':'automatic diagnostics, not human assessment'}
    sentences=[s.strip().casefold() for s in re.split(r'(?<=[.!?])\s+',text) if s.strip()]
    counts=collections.Counter(sentences);most=max(counts.values(),default=0)
    if most>=4 and most/len(sentences)>.4:flags.append('repeated-input');data['repeated_input_count']=most
    try:
        x,sr=sf.read(path,dtype='float32',always_2d=True);dur=len(x)/sr
        if not len(x) or not np.isfinite(x).all():flags.append('invalid-or-empty')
        rms=float(np.sqrt(np.mean(x*x))) if len(x) else 0
        clip=float(np.mean(np.abs(x)>=.999)) if len(x) else 0
        silence=float(np.mean(np.abs(x)<.0001)) if len(x) else 1
        data.update(duration_seconds=dur,rms=rms,clipping_fraction=clip,near_silence_fraction=silence)
        if rms<.0001 or silence>.995:flags.append('silent-output')
        if clip>.001:flags.append('clipping')
        if words and (dur>max(12,len(words)/1.1+4)/row.get('speed',1) or dur<max(.25,len(words)/8)):
            flags.append('duration-outlier')
        if dur>60 and most>=4:flags.append('long-repeated-input')
    except Exception as e:flags.append('invalid-file');data['error']=str(e)
    asr=row.get('asr',{})
    if asr and asr.get('wer',0)>.5:flags.append('possible-text-divergence');data['asr_wer']=asr['wer']
    actual=re.findall(r'\w+',asr.get('transcript','').lower())
    a=collections.Counter(tuple(actual[i:i+4]) for i in range(max(0,len(actual)-3)))
    b=collections.Counter(tuple(words[i:i+4]) for i in range(max(0,len(words)-3)))
    if any(n>=4 and n>b[k]+2 for k,n in a.items()):flags.append('possible-output-repetition')
    if asr:data['asr_caveat']='ASR can misrecognize names, English terms, numbers or silence; flags require listening.'
    return data

