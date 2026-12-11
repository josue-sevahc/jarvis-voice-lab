"""Measure conditioning on the repaired MP3 path, without generating more audio."""
import fcntl
import hashlib
import os

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

import numpy as np
import soundfile as sf
from voice_lab.paths import ROOT, read_json, atomic_json
from voice_lab.hardware import guard
from voice_lab.registry.models import get
from voice_lab.adapters.openvoice import OpenVoiceConverter


def main():
    guard(ram_mb=1600, disk_mb=250)
    report = read_json(ROOT/'reports/r2-validation.json')
    assert report['status'] == 'PASS'
    a = report['runs'][0]['rows'][-1]
    b = report['controlled_conversion']
    assert a['raw_path'] == b['raw_path'] and a['text'] == b['text'] == report['new_text']
    assert a['seed'] == b['seed'] == 42 and a['tau'] == b['tau']
    assert a['reference_sha256'] != b['reference_sha256']
    with (ROOT/'.cache/runtime.lock').open('a') as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        converter = OpenVoiceConverter(get('openvoice-v2'), 2)
        def embedding(path):
            return converter.embedding(ROOT/path)[0].detach().numpy().ravel()
        def cosine(x, y):
            return float(np.dot(x, y)/(np.linalg.norm(x)*np.linalg.norm(y)))
        targets = [embedding(r['path']) for r in report['references']]
        rows = []
        for index, row in enumerate((a, b)):
            wave, sr = sf.read(ROOT/row['path'], dtype='float32')
            assert np.isfinite(wave).all() and len(wave)/sr > 1
            scores = [cosine(embedding(row['path']), target) for target in targets]
            rows.append({'id': row['id'], 'path': row['path'], 'reference': row['reference'],
                         'pcm_sha256': hashlib.sha256(wave.tobytes()).hexdigest(),
                         'duration_seconds': len(wave)/sr, 'target_cosines': scores,
                         'selected_reference_preferred': int(np.argmax(scores)) == index})
        x, _ = sf.read(ROOT/a['path'], dtype='float32'); y, _ = sf.read(ROOT/b['path'], dtype='float32')
        assert x.shape == y.shape
        result = {'status': 'PASS' if all(r['selected_reference_preferred'] for r in rows) else 'REVIEW',
                  'controlled_variables': {'source': a['raw_path'], 'text': a['text'], 'seed': a['seed'], 'tau': a['tau'], 'threads': 2},
                  'different_pcm': rows[0]['pcm_sha256'] != rows[1]['pcm_sha256'],
                  'pcm_rmse': float(np.sqrt(np.mean((x-y)**2))),
                  'reference_cosine': cosine(*targets), 'rows': rows,
                  'interpretation': 'Different authorized MP3 conditioning, same source PCM/text/seed/tau. Converter embeddings are a biased acoustic proxy, not human identity or quality approval.',
                  'human_homologated': False}
        assert result['different_pcm']
        atomic_json(ROOT/'reports/r2-influence.json', result)
        print({k: result[k] for k in ('status', 'different_pcm', 'pcm_rmse', 'reference_cosine')})


if __name__ == '__main__': main()
