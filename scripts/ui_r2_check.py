"""Resumable real CPU/offline MP3→Piper/OpenVoice E2E; private assessments only.

Run serially with other laboratory neural tasks. Reuses R1 fixture provenance;
never reads personal files, rebuilds the corpus or clears any production data.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np
import soundfile as sf
from playwright.sync_api import sync_playwright

from voice_lab.paths import ROOT, atomic_json, read_json

BASE = 'http://127.0.0.1:8766'
PRIVATE = ROOT/'.private/browser-r2'
REPORT = ROOT/'reports/r2-validation.json'
TEXT = 'O relatório de diagnóstico está pronto para revisão, senhor.'


def request(path, data=None):
    payload = json.dumps(data).encode() if data is not None else None
    with urllib.request.urlopen(urllib.request.Request(BASE+path, payload, {'Content-Type': 'application/json'}), timeout=30) as r:
        return json.load(r)


def wait(job, seconds=150):
    end = time.monotonic()+seconds
    while time.monotonic() < end:
        row = request('/jobs/'+job['id'])
        if row['status'] in ('complete', 'failed', 'cancelled', 'interrupted'):
            assert row['status'] == 'complete', row
            return row['result']
        time.sleep(.2)
    raise TimeoutError(job)


def main():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    report = read_json(REPORT, {'checks': [], 'runs': [], 'references': []})
    report.update(status='RUNNING', new_text=TEXT, offline='JVL_OFFLINE=1: worker Python socket connections denied; local browser/API allowed', human_homologated=False)
    checks = report['checks']
    def save(label=None):
        if label and label not in checks: checks.append(label)
        atomic_json(REPORT, report)
        print(label or report['status'], flush=True)
    store = PRIVATE/'ratings.json'
    if not store.exists(): atomic_json(store, read_json(ROOT/'reports/ratings.json', {}))
    production_hash = hashlib.sha256((ROOT/'reports/ratings.json').read_bytes()).hexdigest()
    env = {**os.environ, 'JVL_ASSESSMENT_STORE': str(store.relative_to(ROOT)), 'JVL_JOB_AREA': '.private/browser-r2/jobs',
           'JVL_OFFLINE': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1',
           'HF_HOME': str(ROOT/'.cache/huggingface'), 'TORCH_HOME': str(ROOT/'.cache/torch'),
           'NUMBA_CACHE_DIR': str(ROOT/'.cache/numba'), 'MPLCONFIGDIR': str(ROOT/'.cache/matplotlib')}
    log = (ROOT/'reports/logs/ui-r2-server.log').open('a')
    proc = None
    def start():
        p = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'voice_lab.api:app', '--host', '127.0.0.1', '--port', '8766'], cwd=ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
        for _ in range(100):
            if p.poll() is not None: raise RuntimeError('R2 server failed to start')
            try:
                request('/health')
                return p
            except OSError: time.sleep(.1)
        raise TimeoutError('R2 server startup')
    def stop():
        nonlocal proc
        if proc:
            try:
                wait(request('/models/openvoice-v2/unload', {}), 10)
            except Exception: pass
            proc.terminate()
            try: proc.wait(5)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            proc = None
    try:
        proc = start()
        assert request('/health')['loaded'] is None
        report['resources_before'] = request('/health')['resources']
        fixtures = read_json(ROOT/'reports/cloning-r1.json')['references']
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
            page = browser.new_page(viewport={'width': 1440, 'height': 1000})
            errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
            def cloning():
                page.get_by_role('button', name='Voice Cloning Lab', exact=True).click()
                page.locator('#cl-ref').wait_for()
            def play(locator):
                locator.evaluate('(a)=>a.play()')
                page.wait_for_function('(a)=>a.currentTime>0 && !a.paused', arg=locator.element_handle(), timeout=15000)
                assert locator.evaluate('(a)=>a.readyState>=2 && !a.error')
                locator.evaluate('(a)=>a.pause()')
            page.goto(BASE); page.get_by_text('Hardware confirmado', exact=True).wait_for()
            cloning()
            page.get_by_text('Importação, autorização e validação técnica', exact=True).click()
            page.select_option('#source-kind', 'own_voice')
            assert not page.locator('#rights-label').is_visible()
            assert page.locator('#rights').is_disabled()
            for kind in ('third_party', 'licensed', 'synthetic'):
                page.select_option('#source-kind', kind)
                assert page.locator('#rights-label').is_visible() and page.locator('#rights').is_enabled()
            page.get_by_text('Importação, autorização e validação técnica', exact=True).click()
            save('Origin form requests additional documentation only for the selected category')
            for i, fixture in enumerate(fixtures):
                if len(report['references']) > i:
                    page.select_option('#cl-ref', report['references'][i]['path']); play(page.locator('#cl-reference-detail audio')); save('Browser imports and plays authorized MP3 '+str(i+1)); continue
                assert fixture['consent'] and fixture['transcript'] != TEXT
                x, sr = sf.read(ROOT/fixture['path'], dtype='float32')
                mp3 = PRIVATE/f'authorized-{i}.mp3'; sf.write(mp3, x, sr, format='MP3')
                page.get_by_text('Importação, autorização e validação técnica', exact=True).click()
                page.locator('#referencefile').set_input_files(str(mp3))
                page.select_option('#source-kind', 'synthetic')
                page.fill('#rights', f'R2 authorized synthetic Kokoro {i}; Apache-2.0, local research; original {fixture["id"]}')
                page.fill('#transcript', fixture['transcript'])
                if i == 0:
                    with page.expect_response(lambda r: r.url == BASE+'/references' and r.request.method == 'POST') as response:
                        page.click('#upload')
                    assert response.value.status == 400
                    assert page.locator('#error-consent').inner_text()
                    assert page.locator('#error-rights').inner_text() == ''
                    save('Browser MP3 rejects missing explicit consent at checkbox')
                page.check('#consent')
                with page.expect_response(lambda r: r.url == BASE+'/references' and r.request.method == 'POST') as response:
                    page.click('#upload')
                assert response.value.status == 200, response.value.text()
                meta = response.value.json(); report['references'].append(meta)
                page.wait_for_function('(p)=>document.querySelector("#cl-ref")?.value===p', arg=meta['path'])
                play(page.locator('#cl-reference-detail audio'))
                save('Browser imports and plays authorized MP3 '+str(i+1))
            assert len({r['sha256'] for r in report['references']}) == 2
            page.select_option('#cl-strategy', 'clone')
            assert 'piper-cadu' not in page.locator('#cl-model option').evaluate_all('(els)=>els.map(e=>e.value)')
            save('Conditioned strategy lists compatible cloning engines only')
            for i, ref in enumerate(report['references']):
                if len(report['runs']) > i: continue
                page.select_option('#cl-strategy', 'tts-convert')
                page.select_option('#cl-model', 'piper-cadu')
                page.select_option('#cl-ref', ref['path'])
                page.fill('#cl-text', TEXT)
                page.fill('#cl-name', 'R2 MP3 matched reference '+str(i+1))
                page.click('#cl-run')
                page.wait_for_function('(p)=>lastCloneResults.length===2 && lastCloneResults[1].reference===p && document.querySelectorAll("#cl-output audio").length===2', arg=ref['path'], timeout=180000)
                rows = page.evaluate('lastCloneResults')
                assert rows[0]['text'] == rows[1]['text'] == TEXT
                assert rows[1]['model_id'] == 'openvoice-v2'
                assert rows[1]['reference_sha256'] == ref['sha256']
                for audio in page.locator('#cl-output audio').all(): play(audio)
                assert all(r['id'] not in request('/ratings') for r in rows)
                with page.expect_download() as download: page.click('#cl-save')
                path = PRIVATE/f'experiment-{i}.json'; download.value.save_as(path)
                experiment = read_json(path)
                assert [r['id'] for r in experiment['results']] == [r['id'] for r in rows]
                for row in rows:
                    response = page.request.get(BASE+'/files/'+row['path'])
                    assert response.ok and response.body()[:4] == b'RIFF'
                report['runs'].append({'experiment_id': experiment['id'], 'rows': rows})
                save('Real CPU Piper + OpenVoice output, playback and WAV/config export '+str(i+1))
            # An actual controlled A/B: same source PCM, text, seed and converter
            # parameters. It isolates conditioning from baseline sampling.
            if 'controlled_conversion' not in report:
                source = report['runs'][0]['rows'][0]['path']
                result = wait(request('/convert', {'source': source, 'reference': report['references'][1]['path'], 'threads': 2, 'seed': 42, 'tau': .3}))
                report['controlled_conversion'] = result
                save('Controlled reference comparison uses identical baseline PCM and text')
            run = report['runs'][0]; rid = run['rows'][-1]['id']
            page.select_option('#cl-experiments', run['experiment_id']); page.click('#cl-load')
            card = page.locator('[data-result="'+rid+'"]')
            card.locator('[data-rate="4"]').click()
            card.locator('summary').filter(has_text='Marcadores qualitativos').click()
            card.locator('[data-marker]').first.check()
            card.locator('[data-notes]').fill('R2 isolated browser observation: compare reference timbre; human approval pending.')
            card.locator('[data-save-assessment]').click()
            page.wait_for_function('(id)=>state.ratings[id]?.notes?.startsWith("R2 isolated")', arg=rid)
            assessment = request('/ratings')[rid]
            assert assessment['score'] == 4 and assessment['markers']
            save('Score, editable observation and qualitative marker saved in isolated store')
            exported = request('/export/evaluations')
            sample = next(r for r in exported['samples'] if r['id'] == rid)
            assert sample['score'] == 4 and sample['notes'] == assessment['notes']
            assert rid in page.request.get(BASE+'/export/evaluations?format=csv').text()
            page.get_by_role('button', name='Comparison Lab', exact=True).click()
            page.locator('#cmp-phrase').wait_for()
            phrase = next(r['phrase_id'] for r in request('/results') if r['id'] == rid)
            page.select_option('#cmp-phrase', phrase); page.select_option('#cmp-model', 'openvoice-v2')
            cards = page.locator('#comparison [data-result]').evaluate_all('(els)=>els.map(e=>e.dataset.result)')
            assert rid in cards
            index = {r['id']: r for r in request('/results')}
            assert all(index[i]['phrase_id'] == phrase and index[i]['model_id'] == 'openvoice-v2' for i in cards)
            page.select_option('#cmp-sort', 'score')
            save('Phrase/model filters, score sorting and evaluation JSON/CSV export')
            stop(); proc = start(); page.reload(); page.get_by_text('Hardware confirmado', exact=True).wait_for(); cloning()
            assert request('/ratings')[rid] == assessment
            assert all(any(r['id'] == ref['id'] for r in request('/references')) for ref in report['references'])
            page.select_option('#cl-experiments', run['experiment_id']); page.click('#cl-load')
            page.wait_for_function('(id)=>lastCloneResults.at(-1)?.id===id', arg=rid)
            assert page.locator('#cl-text').input_value() == TEXT
            assert page.locator('#cl-ref').input_value() == report['references'][0]['path']
            assert page.locator('[data-result="'+rid+'"] [data-notes]').input_value() == assessment['notes']
            play(page.locator('#cl-output audio').last)
            save('Service restart recovers references, experiment configuration, results and assessments through UI')
            page.screenshot(path=str(PRIVATE/'cloning-recovered.png'), full_page=False)
            # Reuse valid R1 Chatterbox offline/reference-influence evidence;
            # this run intentionally measures the repaired MP3/OpenVoice path.
            assert not errors, errors
            browser.close()
        stop()
        assert hashlib.sha256((ROOT/'reports/ratings.json').read_bytes()).hexdigest() == production_hash
        report.pop('error', None)
        report.update(status='PASS', browser_errors=errors, production_assessments_unchanged=True)
        save()
    except Exception as exc:
        report.setdefault('attempt_errors', []).append(f'{type(exc).__name__}: {exc}')
        report.update(status='FAIL', error=f'{type(exc).__name__}: {exc}')
        save(); raise
    finally:
        stop(); log.close()


if __name__ == '__main__': main()
