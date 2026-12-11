import hashlib,json,uuid
from concurrent.futures import ThreadPoolExecutor
import pytest
from voice_lab.paths import ROOT,atomic_json,read_json
from voice_lab.recordings import phrase_id
from voice_lab.pronunciation import transform
from voice_lab.evaluations import update,load,MARKERS

def test_assessment_partial_and_concurrent_updates_preserve_scores():
    rid='r1test'+uuid.uuid4().hex;path=ROOT/'outputs'/f'{rid}.json';atomic_json(path,{'id':rid})
    try:
        update(rid,{'score':2,'favorite':True})
        with ThreadPoolExecutor(2) as pool:list(pool.map(lambda patch:update(rid,patch),[{'notes':'Termo Python; entonação a revisar.'},{'markers':[MARKERS[0]]}]))
        assert load()[rid]=={'score':2,'favorite':True,'notes':'Termo Python; entonação a revisar.','markers':[MARKERS[0]]}
        update(rid,{'notes':'Observação editada'});assert load()[rid]['score']==2
        with pytest.raises(ValueError):update(rid,{'score':True})
        with pytest.raises(ValueError):update(rid,{'markers':['automatically approved']})
    finally:path.unlink()

def test_notes_without_score_remain_unrated():
    rid='r1test'+uuid.uuid4().hex;path=ROOT/'outputs'/f'{rid}.json';atomic_json(path,{'id':rid})
    try:
        assert 'score' not in update(rid,{'notes':'Aguardando escuta'})
        assert 'score' not in update(rid,{'favorite':True})
    finally:path.unlink()

def test_phrase_ids_never_merge_different_input():
    assert phrase_id('Teste.\n Outra frase.')==phrase_id('Teste. Outra frase.')
    assert phrase_id('Teste.')!=phrase_id('Teste!')
    assert phrase_id('Teste. '*80)!=phrase_id('Teste.')

def test_pronunciation_is_opt_in_and_boundary_aware():
    text='Python e API no Pythonista, PostgreSQL e JARVIS.'
    original=transform(text);normalized=transform(text,'normalized','piper-cadu')
    assert original['engine_text']==text==normalized['original_text']
    assert 'Pythonista' in normalized['engine_text'] and 'páiton' in normalized['engine_text']
    assert original['engine_text']!=normalized['engine_text']

def test_initial_evidence_not_erased():
    old=read_json(ROOT/'.private/jvl01r1-initial/ratings.json');new=read_json(ROOT/'reports/ratings.json')
    assert all(new.get(k)==v for k,v in old.items())
    assert len(old)==53

def test_anomaly_length_is_relative_not_universal():
    from voice_lab.anomalies import scan
    r=read_json(ROOT/'outputs/streamtest1796919734976033462.json');diagnosis=scan(r)
    assert 'repeated-input' in diagnosis['flags'] and 'long-repeated-input' in diagnosis['flags']
    assert 'duration-outlier' not in diagnosis['flags']

def test_clone_reference_influence_has_actual_evidence():
    report=read_json(ROOT/'reports/cloning-r1.json');assert report['status']=='PASS'
    assert len({r['sha256'] for r in report['references']})==2
    assert len(report['rows'])==6 and all(r['target_preferred_by_converter_embedding'] for r in report['rows'])
    for r in report['rows']:assert (ROOT/r['path']).read_bytes()[:4]==b'RIFF'

def test_training_rejects_unprepared_paths_and_arbitrary_actions():
    from voice_lab.training import locations,run_action
    import threading
    with pytest.raises(ValueError):locations('../jarvis')
    with pytest.raises(ValueError):locations('--help')
    with pytest.raises(ValueError):run_action('shell',threading.Event(),lambda *a:None)
    data,out,mid=locations('synthetic-kokoro')
    assert (data/'manifest.json').exists() and out==ROOT/'outputs/piper-training'
    assert mid=='piper-training-smoke'
