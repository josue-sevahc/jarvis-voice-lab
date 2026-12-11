"""Local assessments: compatible partial updates, locked writes and recoverable history."""
import os,hashlib
import fcntl
import re
import time
import uuid
from .paths import ROOT, read_json, atomic_json,inside

STORAGE=inside(os.environ.get('JVL_ASSESSMENT_STORE','reports/ratings.json'))
def load():return read_json(STORAGE,{})

MARKERS = ['Ruído', 'Robotização', 'Pronúncia PT-BR', 'Pronúncia em inglês',
           'Repetição indevida', 'Entonação inadequada', 'Velocidade inadequada',
           'Artefatos sonoros', 'Naturalidade', 'Qualidade vocal satisfatória']

def update(rid, patch):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,96}', rid) or not (ROOT/'outputs'/f'{rid}.json').is_file():
        raise ValueError('Unknown result')
    if set(patch)-{'score','favorite','finalist','notes','markers','pronunciation_score','voice_identity_score','naturalness_score','intelligibility_score'}:raise ValueError('Unknown assessment field')
    if 'score' in patch and (type(patch['score']) is not int or not 1<=patch['score']<=5):raise ValueError('Score 1–5 required')
    if 'notes' in patch and (not isinstance(patch['notes'],str) or len(patch['notes'])>8000):raise ValueError('Notes require at most 8000 characters')
    if 'markers' in patch and (not isinstance(patch['markers'],list) or any(m not in MARKERS for m in patch['markers'])):raise ValueError('Invalid qualitative marker')
    for k in ['pronunciation_score','voice_identity_score','naturalness_score','intelligibility_score']:
        if k in patch and (type(patch[k]) is not int or not 1<=patch[k]<=5):raise ValueError(f'{k} must be 1–5')
    for k in ['favorite','finalist']:
        if k in patch and type(patch[k]) is not bool:raise ValueError('Boolean required')
    with (ROOT/'reports/ratings.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        path=STORAGE;data=read_json(path,{})
        # Snapshot before every edit. Never initialize or recalculate an absent score.
        history=ROOT/'.private/assessment-history/production' if STORAGE==ROOT/'reports/ratings.json' else ROOT/'.private/test-assessment-history'/hashlib.sha256(str(STORAGE).encode()).hexdigest()[:16]
        atomic_json(history/f'{time.time_ns()}-{uuid.uuid4().hex}.json',data)
        value={**data.get(rid,{}),**patch}
        data[rid]=value;atomic_json(path,data)
        return value
