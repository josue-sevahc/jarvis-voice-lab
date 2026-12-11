"""JVL-01R5B: six sequential Chatterbox controls/CPU measurements.

The script is intentionally narrow: one authorized reference, one short text,
one loaded neural worker at a time, and no automatic quality judgment.
"""
import hashlib
import json
import time

from voice_lab.hardware import guard, preflight, snapshot
from voice_lab.paths import ROOT, atomic_json, read_json
from voice_lab.runtime import runtime


TEXT = 'Os sistemas estão em operação. A execução foi concluída com precisão.'
REFERENCE = 'references/31f531adb220454a95825ebd78f0e2bc.wav'
REFERENCE_SHA256 = 'c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9'


CASES = [
    {'id': 'baseline-greedy-2t', 'role': 'baseline', 'threads': 2, 'segment': True,
     'seed': 42, 'temperature': 0.0, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5},
    {'id': 'seed-42-sampling-2t', 'role': 'control-seed-base', 'threads': 2, 'segment': True,
     'seed': 42, 'temperature': 0.8, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5},
    {'id': 'seed-43-sampling-2t', 'role': 'variant', 'threads': 2, 'segment': True,
     'seed': 43, 'temperature': 0.8, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5,
     'comparison': 'seed-42-sampling-2t'},
    {'id': 'unsplit-greedy-2t', 'role': 'variant', 'threads': 2, 'segment': False,
     'seed': 42, 'temperature': 0.0, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5,
     'comparison': 'baseline-greedy-2t'},
    {'id': 'baseline-greedy-1t', 'role': 'variant', 'threads': 1, 'segment': True,
     'seed': 42, 'temperature': 0.0, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5,
     'comparison': 'baseline-greedy-2t'},
    {'id': 'baseline-greedy-6t', 'role': 'variant', 'threads': 6, 'segment': True,
     'seed': 42, 'temperature': 0.0, 'top_p': 1.0, 'top_k': 0, 'repetition_penalty': 1.2, 'exaggeration': 0.5,
     'comparison': 'baseline-greedy-2t'},
]


def audio_hash(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    if len(CASES) > 6:
        raise RuntimeError('R5B inference limit exceeded')
    reference = ROOT / REFERENCE
    if not reference.is_file() or audio_hash(REFERENCE) != REFERENCE_SHA256:
        raise RuntimeError('Authorized R5B reference is missing or has unexpected SHA-256')
    guard(ram_mb=3200, disk_mb=120)
    hardware_before = snapshot()
    rows = []
    started = time.time()
    try:
        for case in CASES:
            guard(ram_mb=3200, disk_mb=120)
            r = runtime.synthesize(TEXT, model_id='chatterbox-onnx-q4', voice='authorized-reference',
                                   threads=case['threads'], segment=case['segment'], pause_ms=120,
                                   reference=REFERENCE, seed=case['seed'], temperature=case['temperature'],
                                   top_p=case['top_p'], top_k=case['top_k'],
                                   repetition_penalty=case['repetition_penalty'], exaggeration=case['exaggeration'])
            r.update({'benchmark_id': case['id'], 'benchmark_role': case['role'],
                      'comparison': case.get('comparison'), 'benchmark_text': TEXT,
                      'benchmark_parameters': {k: case[k] for k in ['threads','segment','seed','temperature','top_p','top_k','repetition_penalty','exaggeration']},
                      'reference_sha256': REFERENCE_SHA256, 'hardware_threads': hardware_before['threads'],
                      'benchmark_recorded_at': time.time()})
            r['audio_sha256'] = audio_hash(r['path'])
            atomic_json(ROOT / 'outputs' / f"{r['id']}.json", r)
            rows.append(r)
            atomic_json(ROOT / 'reports' / 'JVL-01R5B_BENCHMARK.json', {
                'mission': 'JVL-01R5B', 'status': 'RUNNING', 'new_inference_limit': 6,
                'inferences_completed': len(rows), 'reference': REFERENCE,
                'reference_sha256': REFERENCE_SHA256, 'text': TEXT, 'hardware_before': hardware_before,
                'rows': rows,
            })
    finally:
        runtime.unload()
    report = {
        'mission': 'JVL-01R5B', 'status': 'MEASURED', 'new_inference_limit': 6,
        'inferences_completed': len(rows), 'started': started, 'elapsed_seconds': time.time() - started,
        'reference': REFERENCE, 'reference_sha256': REFERENCE_SHA256, 'text': TEXT,
        'hardware_before': hardware_before, 'hardware_after': snapshot(),
        'rows': rows,
        'human_validation': 'PENDING; no score inferred from metrics or ASR',
        'notes': ['Sequential cases only', 'One ONNX worker at a time', 'Playback start was not measured by the browser'],
    }
    atomic_json(ROOT / 'reports' / 'JVL-01R5B_BENCHMARK.json', report)
    print(json.dumps({'status': report['status'], 'rows': [r['id'] for r in rows]}, ensure_ascii=False))


if __name__ == '__main__':
    main()

