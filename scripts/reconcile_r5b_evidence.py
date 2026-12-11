"""Reconcile the two R5A Chatterbox records without rewriting historical data."""
import hashlib
import json

from voice_lab.paths import ROOT, atomic_json, read_json


REFERENCE_ID = '31f531adb220454a95825ebd78f0e2bc'
REFERENCE_PATH = f'references/{REFERENCE_ID}.wav'
REFERENCE_SHA256 = 'c411f69d979c84b13140992587b92062a5b9d1ce7b6172d3c07f6c381a8f76c9'


def sha256(path):
    h = hashlib.sha256()
    with (ROOT / path).open('rb') as stream:
        for block in iter(lambda: stream.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    ratings = read_json(ROOT / 'reports/ratings.json', {})
    records = [
        ('07daf70ec172440cb1dc2d1c50366360', '916a781d2b6f49019640f2bdac3ae861',
         'controle sem terminação ÃO', '5/5', None),
        ('8c9e9ec758c04ae89fcc3475a6f241ed', '779bf26d0f414c59b3d6f7e3034f8d44',
         'amostra com sons nasais / terminação ÃO', '4/5',
         'O não e estão passa bem, mas os demais ão ficam estranhos.'),
    ]
    rows = []
    for experiment_id, result_id, label, expected_human_result, observation in records:
        experiment = read_json(ROOT / '.private/experiments' / f'{experiment_id}.json', {})
        result = read_json(ROOT / 'outputs' / f'{result_id}.json', {})
        assessment = ratings.get(result_id, {})
        rows.append({
            'experiment_id': experiment_id,
            'legacy_name': experiment.get('name'),
            'disambiguated_name': f"{experiment.get('name')} · {label} · {result_id[:8]}",
            'result_id': result_id,
            'text': result.get('original_text', result.get('text')),
            'model_id': result.get('model_id'),
            'voice_label': result.get('voice'),
            'reference_path': result.get('reference'),
            'reference_id_from_path': (result.get('reference') or '').split('/')[-1].rsplit('.', 1)[0],
            'reference_sha256_in_result': result.get('reference_sha256'),
            'reference_sha256_manifest': read_json(ROOT / f'references/{REFERENCE_ID}.json', {}).get('sha256'),
            'human_assessment_preserved': assessment,
            'diagnostic_expected_human_result': expected_human_result,
            'diagnostic_observation': observation,
            'dimension_scores': {k: assessment[k] for k in ['pronunciation_score','voice_identity_score','naturalness_score','intelligibility_score'] if k in assessment},
            'audio_path': result.get('path'),
        })
    report = {
        'mission': 'JVL-01R5B',
        'scope': 'R5A human pronunciation reconciliation; no inference',
        'source_report': 'reports/JVL-01R5A_PTBR_PRONUNCIATION.md',
        'historical_data_changed': False,
        'historical_notes_changed': False,
        'reference': {'id': REFERENCE_ID, 'path': REFERENCE_PATH, 'sha256_reported': REFERENCE_SHA256,
                      'sha256_manifest': read_json(ROOT / f'references/{REFERENCE_ID}.json', {}).get('sha256'),
                      'sha256_measured': sha256(REFERENCE_PATH)},
        'identifier_finding': 'The two records use the same legacy experiment name but distinct experiment IDs, result IDs and texts. Result JSONs identify the reference by path and voice label; reference_sha256 is absent in these historical JSONs. The manifest/audio SHA matches R5A/R4.',
        'identity_naturalness_intelligibility_pronunciation_separation': 'Historical overall scores and notes are preserved; no dimension score was inferred. New dimensions remain pending human scoring.',
        'records': rows,
    }
    atomic_json(ROOT / 'reports/JVL-01R5B_RECONCILIATION.json', report)
    print(json.dumps({'records': len(rows), 'historical_data_changed': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()

