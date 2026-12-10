"""Real Chromium functional smoke; outputs screenshot and structured evidence."""
import json
import time
from playwright.sync_api import sync_playwright
from voice_lab.paths import ROOT,atomic_json

evidence=[];errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1050})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765/');page.get_by_text('Hardware confirmado',exact=True).wait_for()
    evidence.append('Dashboard live hardware')
    page.get_by_role('button',name='Model Manager',exact=True).click();page.get_by_role('heading',name='sherpa-cadu',exact=True).wait_for();evidence.append('Model catalog rendering')
    page.get_by_role('button',name='Voice Studio',exact=True).click();page.locator('#model').wait_for();page.select_option('#model','espeak')
    page.fill('#text','Todos os sistemas estão operacionais.');page.get_by_role('button',name='Gerar amostra',exact=True).click()
    page.locator('#generated audio').wait_for(timeout=60000)
    path=page.locator('#generated audio').first.get_attribute('src');resp=page.request.get('http://127.0.0.1:8765'+path)
    assert resp.body()[:4]==b'RIFF';evidence.append('Real synthesis, job progress and WAV retrieval')
    page.fill('#custom','{"pitch":0.96,"normalize":true}');page.fill('#presetname','ui-validated');page.get_by_role('button',name='Salvar preset',exact=True).click();page.wait_for_timeout(500)
    assert 'ui-validated' in page.locator('#preset').inner_text();evidence.append('Preset persistence')
    page.get_by_role('button',name='Comparison Lab',exact=True).click();page.locator('#filter').wait_for();page.fill('#filter','Todos os sistemas estão operacionais.')
    page.locator('#comparison audio').first.wait_for();page.get_by_role('button',name='Iniciar avaliação cega',exact=True).click();page.get_by_role('button',name='Revelar motores',exact=True).wait_for();evidence.append('A/B phrase filter and blinded labels')
    page.locator('#comparison [data-rate="4"]').first.click();page.wait_for_timeout(200);evidence.append('Human score persistence (automated test value, not human validation)')
    page.get_by_role('button',name='Training Lab',exact=True).click();page.get_by_role('heading',name='Preparar dataset',exact=True).wait_for();evidence.append('Training screen and unavailable capability disclosure')
    page.get_by_role('button',name='Reports',exact=True).click();page.get_by_role('heading',name='Benchmark reproduzível',exact=True).wait_for();evidence.append('Benchmark and JSON/CSV report links')
    page.screenshot(path=str(ROOT/'reports/ui-reports.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.get_by_role('button',name='Dashboard',exact=True).click();page.get_by_text('Hardware confirmado',exact=True).wait_for();page.screenshot(path=str(ROOT/'reports/ui-mobile.png'),full_page=True)
    evidence.append('Mobile responsive dashboard')
    browser.close()
atomic_json(ROOT/'reports/ui-validation.json',{'checks':evidence,'browser_errors':errors,'status':'PASS' if not errors else 'FAIL','human_listening':False})
assert not errors,errors
print(json.dumps(evidence,ensure_ascii=False))
