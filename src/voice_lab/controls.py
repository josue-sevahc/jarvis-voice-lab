"""Backend capability matrices and validation for inference controls."""

from .registry.models import get


def _common():
    return {
        'threads': {'supported': True, 'implemented': True, 'default': 2, 'min': 1, 'max': 6, 'inter_op_default': 1,
                    'description': 'ONNX intra-op threads; inter-op remains 1'},
        'segment': {'supported': True, 'implemented': True, 'default': True,
                    'description': 'Sentence splitting in the worker'},
        'pause_ms': {'supported': True, 'implemented': True, 'default': 120, 'min': 0, 'max': 2000,
                     'description': 'Pause inserted between generated chunks'},
        'seed': {'supported': False, 'implemented': False, 'default': 42,
                 'description': 'Accepted for historical metadata only; no backend sampling control'},
        'temperature': {'supported': False, 'implemented': False, 'default': None,
                        'description': 'Not exposed: backend has no temperature control'},
        'top_p': {'supported': False, 'implemented': False, 'default': None,
                  'description': 'Not exposed: backend has no nucleus sampling control'},
        'top_k': {'supported': False, 'implemented': False, 'default': None,
                  'description': 'Not exposed: backend has no top-k control'},
        'repetition_penalty': {'supported': False, 'implemented': False, 'default': None,
                               'description': 'Not exposed: backend has no caller-controlled repetition penalty'},
        'exaggeration': {'supported': False, 'implemented': False, 'default': None,
                         'description': 'Not exposed: backend has no exaggeration input'},
        'cfg_weight': {'supported': False, 'implemented': False, 'default': None,
                       'description': 'Not exposed: no CFG graph input or equivalent control'},
    }


def controls_for_model(model_id):
    model = get(model_id)
    result = _common()
    if model['runtime'] == 'chatterbox-onnx':
        result.update({
            'seed': {'supported': True, 'implemented': True, 'default': 42, 'min': 0, 'max': 2147483647,
                     'description': 'Sampling seed; effective when temperature is above zero'},
            'temperature': {'supported': True, 'implemented': True, 'default': 0.0, 'min': 0.0, 'max': 2.0,
                            'description': '0 is the existing greedy baseline; >0 enables seeded sampling'},
            'top_p': {'supported': True, 'implemented': True, 'default': 1.0, 'min': 0.01, 'max': 1.0,
                      'description': 'Nucleus sampling cutoff'},
            'top_k': {'supported': True, 'implemented': True, 'default': 0, 'min': 0, 'max': 1000,
                      'description': '0 disables top-k filtering'},
            'repetition_penalty': {'supported': True, 'implemented': True, 'default': 1.2, 'min': 1.0, 'max': 3.0,
                                   'description': 'Applied to previously emitted token IDs'},
            'exaggeration': {'supported': True, 'implemented': True, 'default': 0.5, 'min': 0.0, 'max': 1.0,
                             'description': 'ONNX embed_tokens conditioning input'},
        })
    result['model_id'] = model_id
    result['runtime'] = model['runtime']
    return result


def normalize_controls(model_id, values):
    """Return validated effective values without silently accepting unsupported knobs."""
    values = values or {}
    matrix = controls_for_model(model_id)
    for name, value in values.items():
        if value is None:
            continue
        if name not in matrix:
            raise ValueError(f'Unknown inference control: {name}')
        if not matrix[name]['supported']:
            raise ValueError(f'{name} is not supported by {model_id}')
    effective = {}
    for name, spec in matrix.items():
        if name in ('model_id', 'runtime'):
            continue
        value = values.get(name, spec.get('default'))
        if value is None:
            continue
        if name in ('threads', 'seed', 'top_k', 'pause_ms') and type(value) is not int:
            raise ValueError(f'{name} must be an integer')
        if name == 'segment' and type(value) is not bool:
            raise ValueError('segment must be boolean')
        if name not in ('segment', 'seed') and isinstance(value, (int, float)):
            low, high = spec.get('min'), spec.get('max')
            if (low is not None and value < low) or (high is not None and value > high):
                raise ValueError(f'{name} out of supported range')
        effective[name] = value
    return effective

