"""Regression for the human MP3 import failure; no production assessments touched."""
import io
import unicodedata

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from voice_lab.api import app
from voice_lab.paths import ROOT, read_json, atomic_json
from voice_lab.references import authorized, reference_authorization, ReferenceValidationError


@pytest.fixture
def imports():
    client = TestClient(app)
    created = []
    def upload(data, payload=None, name='test.wav'):
        files = {'file': (name, payload, 'audio/mpeg' if name.endswith('.mp3') else 'application/octet-stream')} if payload is not None else None
        response = client.post('/references', data=data, files=files)
        if response.status_code == 200:
            created.append(ROOT / response.json()['path'])
        return response
    yield client, upload
    for path in created:
        path.unlink(missing_ok=True)
        path.with_suffix('.json').unlink(missing_ok=True)


def fixture_audio(format='WAV'):
    reference = read_json(ROOT/'reports/cloning-r1.json')['references'][0]
    x, sr = sf.read(ROOT/reference['path'], dtype='float32')
    stream = io.BytesIO()
    sf.write(stream, x, sr, format=format)
    return stream.getvalue()


@pytest.mark.parametrize('origin', ['Própria', '  Própria\u00a0', unicodedata.normalize('NFD', 'Própria'), 'PRÓPRIA'])
def test_legacy_own_voice_mp3_and_integrity(imports, origin):
    client, upload = imports
    response = upload({'rights': origin, 'consent': 'true', 'transcript': '  Referência sintética de teste.  '}, fixture_audio('MP3'), 'authorized.mp3')
    assert response.status_code == 200, response.text
    meta = response.json()
    assert meta['source_kind'] == 'own_voice' and meta['consent'] is True
    assert meta['input_format'] == 'MP3' and meta['transcript'] == 'Referência sintética de teste.'
    assert authorized(meta['path'])[1] == meta
    assert any(r['id'] == meta['id'] for r in client.get('/references').json())
    wav = client.get('/files/'+meta['path'])
    assert wav.status_code == 200 and wav.content[:4] == b'RIFF'
    # A string in a tampered authorization record cannot grant consent either.
    record = ROOT/meta['path'].replace('.wav', '.json')
    atomic_json(record, {**meta, 'consent': 'false'})
    with pytest.raises(ValueError): authorized(meta['path'])


@pytest.mark.parametrize('value', ['', 'false', '0', 'off', 'no', 'maybe'])
def test_missing_or_false_consent_never_imports(imports, value):
    _, upload = imports
    response = upload({'source_kind': 'own_voice', 'consent': value}, fixture_audio('MP3'), 'authorized.mp3')
    assert response.status_code == 400 and 'consent' in response.json()['errors']


@pytest.mark.parametrize('kind', ['third_party', 'licensed', 'synthetic'])
def test_additional_documentation_required_only_for_relevant_category(imports, kind):
    _, upload = imports
    response = upload({'source_kind': kind, 'consent': 'true', 'rights': ' \u00a0 '}, fixture_audio())
    assert response.status_code == 400 and set(response.json()['errors']) == {'rights'}
    good = upload({'source_kind': kind, 'consent': 'true', 'rights': 'Kokoro-82M · gravação sintética local · Apache-2.0; teste de validação'}, fixture_audio())
    assert good.status_code == 200 and good.json()['source_kind'] == kind


def test_independent_field_errors_and_audio_errors(imports):
    client, upload = imports
    response = client.post('/references', headers={'content-length': str(43*2**20)})
    assert response.status_code == 413 and set(response.json()['errors']) == {'file'}
    response = upload({})
    assert response.status_code == 400 and set(response.json()['errors']) == {'file', 'source_kind', 'consent'}
    response = upload({'source_kind': 'invalid', 'consent': 'true'}, fixture_audio())
    assert set(response.json()['errors']) == {'source_kind'}
    response = upload({'source_kind': 'own_voice', 'consent': 'true'}, b'not audio', 'bad.mp3')
    assert set(response.json()['errors']) == {'file'}
    silent = io.BytesIO(); sf.write(silent, np.zeros(24000), 24000, format='WAV')
    response = upload({'source_kind': 'own_voice', 'consent': 'true'}, silent.getvalue())
    assert 'silencioso' in response.json()['errors']['file']


# Exercise every self-describing container that this installed libsndfile can
# encode with a default subtype. RAW requires external metadata and was never
# accepted by the existing automatic sf.info decoder. SD2 needs a separate
# resource fork and cannot be imported as a standalone multipart file.
FORMATS = [f for f in sf.available_formats() if f not in ('RAW', 'SD2') and sf.default_subtype(f)]


@pytest.mark.parametrize('format', FORMATS)
def test_existing_audio_containers_remain_supported(imports, format):
    _, upload = imports
    response = upload({'source_kind': 'synthetic', 'rights': 'Local Kokoro Alex synthetic fixture; Apache-2.0, authorized research', 'consent': 'true'}, fixture_audio(format), 'fixture.'+format.lower())
    assert response.status_code == 200, (format, response.text)
    assert response.json()['technical_validation']['finite']


def test_string_false_is_not_direct_python_consent():
    with pytest.raises(ReferenceValidationError):
        reference_authorization('Própria', 'false')
