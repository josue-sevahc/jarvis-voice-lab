import json
import tempfile
from pathlib import Path
from urllib.parse import urlparse
import uuid
from fastapi import FastAPI,HTTPException,Request,UploadFile,File,Form
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,Field,ConfigDict
from .paths import ROOT,inside,atomic_json,read_json
from .hardware import snapshot
from .registry.models import listing,get,prepare
from .runtime import runtime
from .jobs import jobs
from .bench import run,summaries
from .processing.dsp import presets,save_preset
from .references import import_reference,list_references,prepare_dataset

app=FastAPI(title='JARVIS Voice Lab',version='0.1.0')

@app.middleware('http')
async def local_only(request:Request,call_next):
    host=request.headers.get('host','').split(':')[0]
    if host not in ['127.0.0.1','localhost','testserver']:return JSONResponse({'detail':'Local host required'},403)
    origin=request.headers.get('origin')
    if origin and (urlparse(origin).hostname not in ['127.0.0.1','localhost'] or urlparse(origin).netloc != request.headers.get('host')):
        return JSONResponse({'detail':'Cross-origin operations denied'},403)
    if int(request.headers.get('content-length','0'))>42*2**20:return JSONResponse({'detail':'Request too large'},413)
    return await call_next(request)

@app.exception_handler(ValueError)
async def bad_input(request,exc):return JSONResponse({'detail':str(exc)},400)

class Synthesis(BaseModel):
    model_config=ConfigDict(extra='forbid')
    text:str=Field(min_length=1,max_length=12000)
    model_id:str='sherpa-cadu'
    voice:str=''
    threads:int=Field(default=2,ge=1,le=6)
    speed:float=Field(default=1,ge=0.7,le=1.4)
    preset:str='original'
    custom:dict|None=None
    segment:bool=True
    pause_ms:int=Field(default=120,ge=0,le=2000)
    reference:str|None=None

class Benchmark(BaseModel):
    model_id:str='sherpa-cadu'
    voice:str=''
    threads:int=Field(default=2,ge=1,le=6)
    repetitions:int=Field(default=3,ge=1,le=20)
    limit:int=Field(default=0,ge=0,le=15)
    reference:str|None=None

@app.get('/')
def home():return FileResponse(ROOT/'studio/index.html')

@app.get('/health')
def health():return {'status':'ok',**runtime.health(),'resources':snapshot(),'network_required':False}

@app.get('/hardware')
def hardware():return {'static':read_json(ROOT/'reports/hardware.json',{}),'live':snapshot()}

@app.get('/models')
def models():return listing()

@app.get('/voices')
def voices():return [{'model_id':m['id'],'voice':v,'installed':m['installed']} for m in listing() for v in m['voices']]

@app.post('/models/{model_id}/prepare',status_code=202)
def model_prepare(model_id:str):
    get(model_id)
    return jobs.submit('prepare',lambda p,c:prepare(model_id))

@app.post('/models/{model_id}/load',status_code=202)
def model_load(model_id:str):
    get(model_id)
    return jobs.submit('load',lambda p,c:{'cold':runtime.ensure(model_id),'state':runtime.health()})

@app.post('/models/{model_id}/unload',status_code=202)
def model_unload(model_id:str):
    get(model_id)
    def work(p,c):runtime.unload();return runtime.health()
    return jobs.submit('unload',work)

@app.post('/synthesize',status_code=202)
def synthesize(body:Synthesis):
    get(body.model_id)
    return jobs.submit('synthesize',lambda p,c:runtime.synthesize(**body.model_dump(),request_id=c.job_id,cancel_event=c))

@app.post('/batch',status_code=202)
def batch(body:list[Synthesis]):
    if not 1<=len(body)<=50:raise ValueError('Batch size 1–50')
    def work(p,c):
        result=[]
        for i,item in enumerate(body):
            if c.is_set():break
            result.append(runtime.synthesize(**item.model_dump()));p(i+1,len(body))
        return result
    return jobs.submit('batch',work)

@app.post('/benchmark',status_code=202)
def benchmark(body:Benchmark):
    get(body.model_id)
    return jobs.submit('benchmark',lambda p,c:run(**body.model_dump(),progress=p,cancel=c))

@app.get('/jobs')
def list_jobs():return sorted(jobs.jobs.values(),key=lambda j:j['created'],reverse=True)[:100]

class Conversion(BaseModel):
    source:str
    reference:str
    threads:int=Field(default=2,ge=1,le=6)
    tau:float=Field(default=.3,ge=.1,le=.5)

@app.post('/convert',status_code=202)
def convert(body:Conversion):
    from .references import authorized
    inside(body.source,'outputs');authorized(body.reference)
    return jobs.submit('convert',lambda p,c:runtime.convert(**body.model_dump()))

@app.get('/jobs/{jid}')
def job(jid:str):
    if jid not in jobs.jobs:raise HTTPException(404,'Unknown job')
    return jobs.jobs[jid]

@app.get('/jobs/{jid}/chunks')
def job_chunks(jid:str):
    if not jid.isalnum() or jid not in jobs.jobs:raise HTTPException(404,'Unknown job')
    return {'chunks':read_json(ROOT/'reports/progress'/f'{jid}.json',[]),'dsp_applied':False,
            'note':'Native sentence chunks are available before final WAV; DSP is applied to final output only'}

@app.post('/jobs/{jid}/cancel')
def cancel(jid:str):return jobs.cancel(jid)

@app.get('/results')
def results(limit:int=2000):
    if not 1<=limit<=5000:raise ValueError('Result limit 1–5000')
    return [read_json(p) for p in sorted((ROOT/'outputs').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:limit]]

@app.get('/reports')
def reports():return {'benchmarks':summaries(),'research':read_json(ROOT/'reports/candidate-research.json',[]),'ranking':read_json(ROOT/'reports/ranking.json',{}),
                     'intelligibility':read_json(ROOT/'reports/asr-summary.json',[]),'training':read_json(ROOT/'reports/piper-training.json',{}),'conversion':read_json(ROOT/'reports/openvoice.json',{})}

@app.get('/files/{path:path}')
def file(path:str):
    p=inside(path)
    if not any(p.is_relative_to((ROOT/a).resolve()) for a in ['outputs','references','reports/raw']):raise ValueError('File area not accessible')
    if p.suffix not in ['.wav','.json','.csv'] or not p.is_file():raise HTTPException(404,'File not available')
    return FileResponse(p,media_type='audio/wav' if p.suffix=='.wav' else None)

@app.get('/presets')
def get_presets():return presets()

@app.post('/presets/{name}')
def put_preset(name:str,config:dict):save_preset(name,config);return presets()

@app.get('/references')
def refs():return list_references()

@app.post('/references')
async def upload(file:UploadFile=File(...),rights:str=Form(...),consent:bool=Form(False),transcript:str=Form('')):
    temp=ROOT/'references'/f'.upload-{uuid.uuid4().hex}.wav'
    try:
        n=0
        with temp.open('wb') as f:
            while chunk:=await file.read(2**20):
                n+=len(chunk)
                if n>40*2**20:raise ValueError('Maximum upload size 40 MB')
                f.write(chunk)
        return import_reference(temp,rights,consent,transcript)
    finally:temp.unlink(missing_ok=True)

@app.post('/datasets/prepare',status_code=202)
def dataset(body:dict):
    return jobs.submit('dataset',lambda p,c:prepare_dataset(body.get('items',[]),body.get('name','demo')))

@app.get('/datasets')
def datasets():return [{'path':str(p.parent.relative_to(ROOT)),**read_json(p)} for p in (ROOT/'datasets').glob('*/manifest.json')]

@app.get('/training-state')
def training_state():
    logs={}
    for name in ['stage2-piper-training.log','piper-export.log','monotonic-build.log']:
        path=ROOT/'reports/logs'/name
        if path.exists():
            with path.open('rb') as f:
                f.seek(max(0,path.stat().st_size-6000));logs[name]=f.read().decode('utf-8',errors='replace')
    return {'result':read_json(ROOT/'reports/piper-training.json',{}),'export':read_json(ROOT/'reports/piper-export.json',{}),'logs':logs}

@app.post('/ratings/{rid}')
def rate(rid:str,body:dict):
    inside(ROOT/'outputs'/f'{rid}.json','outputs')
    if not rid.isalnum() or not (ROOT/'outputs'/f'{rid}.json').exists():raise ValueError('Unknown result')
    if not isinstance(body.get('score'),int) or not 1<=body['score']<=5:raise ValueError('Score 1–5 required')
    data=read_json(ROOT/'reports/ratings.json',{})
    data[rid]={'score':body['score'],'favorite':bool(body.get('favorite')),'finalist':bool(body.get('finalist')),'notes':str(body.get('notes',''))[:2000]}
    atomic_json(ROOT/'reports/ratings.json',data);return data[rid]

@app.get('/ratings')
def ratings():return read_json(ROOT/'reports/ratings.json',{})

@app.get('/capabilities')
def capabilities():return {'tts':True,'dsp':True,'batch':True,'benchmark':True,'reference_import':True,'dataset_preparation':True,
    'voice_design':{'supported':False,'reason':'No validated local voice-design engine yet'},
    'training':{'supported':False,'reason':'Dataset preparation available. Bounded experimental training is run by scripts/train_piper.py; state/export/logs shown below, no unrestricted browser training launcher.'},
    'voice_conversion':{'supported':(ROOT/'models/OpenVoiceV2/converter/checkpoint.pth').exists() and (ROOT/'reports/openvoice.json').exists(),'reason':'OpenVoice V2 requires installed checkpoint, dependencies, authorized reference and validated smoke'}}
