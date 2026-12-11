import json

import numpy as np
import pytest

from voice_lab.adapters.chatterbox_onnx import select_token
from voice_lab.controls import controls_for_model, normalize_controls
from voice_lab.evaluations import update
from voice_lab.paths import ROOT, atomic_json


def test_chatterbox_control_matrix_marks_only_implemented_backend_controls():
    controls = controls_for_model('chatterbox-onnx-q4')

    assert controls['temperature']['supported']
    assert controls['top_p']['supported']
    assert controls['top_k']['supported']
    assert controls['repetition_penalty']['supported']
    assert controls['exaggeration']['supported']
    assert controls['seed']['supported']
    assert not controls['cfg_weight']['supported']
    assert controls['threads']['inter_op_default'] == 1
    assert controls['temperature']['default'] == 0.0


def test_control_normalization_rejects_controls_not_supported_by_selected_model():
    with pytest.raises(ValueError, match='temperature'):
        normalize_controls('piper-cadu', {'temperature': 0.8})

    values = normalize_controls('chatterbox-onnx-q4', {})
    assert values['temperature'] == 0.0
    assert values['repetition_penalty'] == 1.2
    assert values['exaggeration'] == 0.5


def test_sampling_uses_seed_when_temperature_is_nonzero_but_preserves_greedy_baseline():
    logits = np.array([[0.0, 3.0, 2.32, 1.0]], dtype=np.float32)
    seen = np.array([[0]], dtype=np.int64)

    greedy_a = select_token(logits, seen, seed=42, temperature=0.0, top_p=1.0, top_k=0, repetition_penalty=1.2)
    greedy_b = select_token(logits, seen, seed=43, temperature=0.0, top_p=1.0, top_k=0, repetition_penalty=1.2)
    assert greedy_a.tolist() == greedy_b.tolist() == [[1]]

    sampled_a = select_token(logits, seen, seed=42, temperature=0.8, top_p=1.0, top_k=0, repetition_penalty=1.2)
    sampled_b = select_token(logits, seen, seed=43, temperature=0.8, top_p=1.0, top_k=0, repetition_penalty=1.2)
    assert sampled_a.shape == sampled_b.shape == (1, 1)
    assert sampled_a.tolist() != sampled_b.tolist()


def test_assessment_keeps_independent_voice_and_pronunciation_dimensions():
    rid = 'r5btest-independent-dimensions'
    path = ROOT / 'outputs' / f'{rid}.json'
    atomic_json(path, {'id': rid})
    try:
        result = update(rid, {
            'pronunciation_score': 4,
            'voice_identity_score': 2,
            'naturalness_score': 3,
            'intelligibility_score': 5,
        })
        assert result['pronunciation_score'] == 4
        assert result['voice_identity_score'] == 2
        assert result['naturalness_score'] == 3
        assert result['intelligibility_score'] == 5
        assert 'score' not in result
    finally:
        path.unlink(missing_ok=True)

