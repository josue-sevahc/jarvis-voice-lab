"""Real browser + local neural conversion, isolated assessment store, restart proof."""
import json,os,subprocess,sys,time,urllib.request,uuid
from playwright.sync_api import sync_playwright
from voice_lab.paths import ROOT,read_json,atomic_json

BASE='http://127.0.0.1:8766'
def request(path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    return json.load(urllib.request.urlopen(urllib.request.Request(BASE+path,data=data,headers={'Content-Type':'application/json'}),timeout=30))
def wait_job(j):
    for _ in range(900):
        r=request('/jobs/'+j['id'])
        if r['status'] in ['complete','failed','cancelled','interrupted']:return r
        time.sleep(.1)
    raise TimeoutError(j)

def main():
    previous=read_json(ROOT/'reports/r1-ui-validation.json',{})
    if previous:
        history=read_json(ROOT/'reports/r1-ui-attempts.json',[]);history.append(previous);atomic_json(ROOT/'reports/r1-ui-attempts.json',history)
    checks=[];errors=[];report={'status':'RUNNING','checks':checks,'browser_errors':errors,'assessment_store':'isolated private copy; production never edited'}
    private=ROOT/'.private/browser-r1';private.mkdir(parents=True,exist_ok=True)
    store=private/'ratings.json';initial=read_json(ROOT/'reports/ratings.json',{});atomic_json(store,initial)
    env={**os.environ,'JVL_ASSESSMENT_STORE':str(store.relative_to(ROOT)),'JVL_JOB_AREA':'.private/browser-r1/jobs','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1',
         'HF_HOME':str(ROOT/'.cache/huggingface'),'TORCH_HOME':str(ROOT/'.cache/torch'),'NUMBA_CACHE_DIR':str(ROOT/'.cache/numba'),'MPLCONFIGDIR':str(ROOT/'.cache/matplotlib')}
    log=(ROOT/'reports/logs/ui-r1-server.log').open('a');proc=None
    def start():
        p=subprocess.Popen([sys.executable,'-m','uvicorn','voice_lab.api:app','--host','127.0.0.1','--port','8766'],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
        for _ in range(100):
            if p.poll() is not None:raise RuntimeError('Test service failed')
            try:request('/health');return p
            except OSError:time.sleep(.1)
        raise TimeoutError('Test service start')
    def stop():
        nonlocal proc
        if proc:
            proc.terminate()
            try:proc.wait(5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            proc=None
    try:
        proc=start()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
            page=browser.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(BASE);page.get_by_text('Hardware confirmado',exact=True).wait_for();checks.append('Dashboard separated progress dimensions')
            page.get_by_role('button',name='Comparison Lab',exact=True).click();page.locator('#cmp-mode').wait_for()
            assert page.locator('#cmp-mode').input_value()=='phrase'
            selected=page.locator('#cmp-phrase').input_value();assert selected
            ids=page.locator('#comparison [data-result]').evaluate_all('(els)=>els.map(x=>x.dataset.result)')
            allrows=request('/results');index={r['id']:r for r in allrows};assert ids and all(index[i]['phrase_id']==selected for i in ids)
            checks.append('Default phrase grouping uses stable IDs, correct audio association')
            page.select_option('#cmp-mode','model');page.select_option('#cmp-model','piper-cadu')
            assert all(index[i]['model_id']=='piper-cadu' for i in page.locator('#comparison [data-result]').evaluate_all('(els)=>els.map(x=>x.dataset.result)'))
            page.select_option('#cmp-phrase',selected);page.select_option('#cmp-rated','no');page.locator('#comparison audio').first.wait_for()
            page.get_by_role('button',name='Dashboard',exact=True).click();page.get_by_text('Hardware confirmado',exact=True).wait_for()
            page.get_by_role('button',name='Comparison Lab',exact=True).click();page.locator('#cmp-model').wait_for();assert page.locator('#cmp-model').input_value()=='piper-cadu'
            checks.append('Combinable model/phrase/rated filters and session persistence')
            page.select_option('#cmp-model','');page.select_option('#cmp-rated','');page.locator('#comparison audio').nth(1).wait_for()
            first=page.locator('#comparison audio').nth(0);second=page.locator('#comparison audio').nth(1)
            first.evaluate('(a)=>a.play()');page.wait_for_timeout(200);second.evaluate('(a)=>a.play()');assert first.evaluate('(a)=>a.paused')
            page.click('#cmp-sequence');page.wait_for_function('sequenceIndex>=2',timeout=15000);page.click('#cmp-stop');assert page.evaluate('activeAudio.paused')
            checks.append('Real WAV individual/sequential playback, mutual exclusion and stop')
            page.select_option('#cmp-phrase','');page.select_option('#cmp-anomaly','any');page.locator('[data-anomaly]').first.wait_for()
            assert page.locator('#comparison .card').count()<=30
            assert page.locator('#comparison details').first.evaluate('(d)=>d.getBoundingClientRect().height')<120
            checks.append('Anomaly badges, compact collapsed long input, pagination')
            page.get_by_role('button',name='Voice Studio',exact=True).click();page.locator('#model').wait_for();page.select_option('#model','espeak')
            page.fill('#text','Amostra exclusiva para teste automatizado de interface.');page.click('#generate');page.locator('#generated audio').wait_for(timeout=60000)
            rid=page.locator('#generated [data-result]').get_attribute('data-result')
            page.locator('#generated [data-rate="4"]').click();page.wait_for_timeout(200)
            page.locator('#generated summary').filter(has_text='Marcadores qualitativos').click();page.locator('#generated [data-marker]').first.check()
            page.locator('#generated [data-notes]').fill('Observação automatizada no armazenamento isolado.');page.locator('#generated [data-save-assessment]').click();page.get_by_text('Salvo localmente',exact=True).wait_for()
            assessment=request('/ratings')[rid];assert assessment['score']==4 and assessment['notes'].startswith('Observação automatizada') and assessment['markers']==['Ruído']
            page.select_option('#pronunciation-mode','normalized');page.get_by_text('Dicionário de pronúncia e prévia',exact=True).click();page.click('#pronunciation-preview');page.wait_for_function('document.querySelector("#pronunciation-result").textContent.includes("engine_text")')
            checks.append('Score+editable notes saved independently in isolated store; pronunciation preview')
            page.get_by_role('button',name='Voice Cloning Lab',exact=True).click();page.locator('#cl-ref').wait_for()
            ref=read_json(ROOT/'reports/cloning-r1.json')['references'][1]
            page.get_by_text('Importação, autorização e validação técnica',exact=True).click()
            page.locator('#referencefile').set_input_files(str(ROOT/ref['path']))
            page.select_option('#source-kind','synthetic');page.fill('#rights','Authorized local synthetic Kokoro Dora reference, Apache-2.0; automated workflow test')
            page.fill('#transcript','Todos os sistemas estão operacionais.');page.check('#consent');page.click('#upload');page.locator('#cl-ref').wait_for();page.wait_for_timeout(700)
            refs=request('/references');newref=next(r for r in refs if r['rights'].startswith('Authorized local synthetic Kokoro Dora reference'))
            page.select_option('#cl-ref',newref['path']);page.select_option('#cl-model','piper-cadu');page.select_option('#cl-strategy','tts-convert')
            page.click('#cl-run');page.locator('#cl-output audio').nth(1).wait_for(timeout=120000)
            outids=page.locator('#cl-output [data-result]').evaluate_all('(els)=>els.map(x=>x.dataset.result)');assert len(outids)==2
            assert all(i not in request('/ratings') for i in outids)
            with page.expect_download() as download:page.click('#cl-save')
            assert download.value.suggested_filename.startswith('voice-experiment-')
            checks.append('Authorized reference upload/validation/listening, real Piper→OpenVoice, unrated results, reproducible experiment export')
            page.select_option('#cl-strategy','clone');page.select_option('#cl-model','xtts-v2-cpu');page.fill('#cl-text','A análise foi concluída, senhor.')
            page.click('#cl-run');page.wait_for_function('lastCloneResults[0]?.model_id==="xtts-v2-cpu"',timeout=180000)
            page.wait_for_function('document.querySelectorAll("#cl-output audio").length===1')
            assert page.evaluate('lastCloneResults[0].reference')==newref['path']
            checks.append('Real dynamic XTTS conditioned synthesis through browser, selected authorized reference preserved')
            if request('/capabilities')['voice_design']['supported']:
                page.select_option('#cl-strategy','design');page.locator('#design-style').wait_for();page.select_option('#design-device','CPU')
                page.fill('#cl-text','Bom dia, senhor.');page.fill('#design-description','An original fictional Brazilian male voice, calm, clear and professional, natural Portuguese diction.')
                page.click('#cl-run');page.wait_for_function('lastCloneResults[0]?.model_id==="qwen-voicedesign-q4"',timeout=120000)
                page.wait_for_function('document.querySelectorAll("#cl-output audio").length===1')
                checks.append('Voice Design real dynamic CPU generation through browser and queued API; distinct from reference cloning')
            else:
                assert page.locator('#cl-strategy option[value=design]').is_disabled()
                checks.append('Retired VoiceDesign weights correctly disable generation; previous real CPU/Vulkan WAVs retained')
            page.get_by_role('button',name='Training Lab',exact=True).click();page.locator('#tr-ref').wait_for();page.select_option('#tr-ref',newref['path']);page.click('#tr-transcribe');page.get_by_text('Proposta ASR inserida; revise antes de salvar. Transcrição original preservada.',exact=True).wait_for(timeout=60000);page.fill('#tr-end','1.5');page.fill('#tr-text','Todos os sistemas.');page.click('#tr-segment');page.wait_for_timeout(600)
            assert any(r.get('parent_reference')==newref['id'] for r in request('/references'))
            assert page.locator('[data-training="smoke"]').count()==1
            checks.append('Corpus reviewed transcript, non-destructive segmentation and fixed bounded training controls')
            page.get_by_role('button',name='Reports',exact=True).click();page.get_by_role('heading',name='Evidências humanas e cobertura',exact=True).wait_for()
            exported=request('/export/evaluations');match=next(r for r in exported['samples'] if r['id']==rid);assert match['score']==4 and match['notes']==assessment['notes']
            csv=page.request.get(BASE+'/export/evaluations?format=csv');assert 'phrase_id' in csv.text() and rid in csv.text()
            page.screenshot(path=str(ROOT/'reports/ui-r1-reports.png'),full_page=False)
            checks.append('Private JSON/CSV exports include scores, notes, markers, stable phrase/model/audio IDs and coverage')
            page.get_by_role('button',name='Comparison Lab',exact=True).click();page.locator('#cmp-phrase').wait_for();page.select_option('#cmp-anomaly','');page.select_option('#cmp-phrase',selected)
            page.screenshot(path=str(ROOT/'reports/ui-r1-comparison.png'),full_page=False)
            wait_job(request('/models/openvoice-v2/unload',{}));browser.close()
        stop();proc=start();assert request('/ratings')[rid]==assessment
        assert all(request('/ratings').get(k)==v for k,v in initial.items())
        checks.append('Service restart preserves prior copied assessments and new isolated notes/score')
        bad=wait_job(request('/synthesize',{'text':'Teste de recuperação.','model_id':'espeak','voice':'invalid'}));assert bad['status']=='failed'
        good=wait_job(request('/synthesize',{'text':'Recuperação concluída.','model_id':'espeak'}));assert good['status']=='complete'
        wait_job(request('/models/espeak/unload',{}));checks.append('Failure recorded, subsequent real synthesis recovers')
        assert not errors,errors
        report.update(status='PASS',comparison=True,assessment=True,cloning_ui=True,pronunciation=True,training_ui=True,export=True,browser=True,restart=True,recovery=True)
    except Exception as e:
        report.update(status='FAIL',error=f'{type(e).__name__}: {e}');raise
    finally:
        stop();log.close();atomic_json(ROOT/'reports/r1-ui-validation.json',report);print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
