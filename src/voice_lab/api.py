import json
import re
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
from .references import import_reference,list_references,prepare_dataset,ReferenceValidationError,reference_authorization

app=FastAPI(title='JARVIS Voice Lab',version='0.1.0')

@app.middleware('http')
async def local_only(request:Request,call_next):
    host=request.headers.get('host','').split(':')[0]
    if host not in ['127.0.0.1','localhost','testserver']:return JSONResponse({'detail':'Local host required'},403)
    origin=request.headers.get('origin')
    if origin and (urlparse(origin).hostname not in ['127.0.0.1','localhost'] or urlparse(origin).netloc != request.headers.get('host')):
        return JSONResponse({'detail':'Cross-origin operations denied'},403)
    if int(request.headers.get('content-length','0'))>42*2**20:
        if request.url.path=='/references':return JSONResponse({'detail':'O áudio deve ter no máximo 40 MB.','errors':{'file':'O áudio deve ter no máximo 40 MB.'}},413)
        return JSONResponse({'detail':'Request too large'},413)
    return await call_next(request)

@app.exception_handler(ValueError)
async def bad_input(request,exc):return JSONResponse({'detail':str(exc)},400)

@app.exception_handler(ReferenceValidationError)
async def bad_reference(request,exc):
    return JSONResponse({'detail':str(exc),'errors':exc.errors},400)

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
    pronunciation_mode:str="original"
    seed:int=Field(default=42,ge=0,le=2147483647)
    temperature:float|None=Field(default=None,ge=0,le=2)
    top_p:float|None=Field(default=None,gt=0,le=1)
    top_k:int|None=Field(default=None,ge=0,le=1000)
    repetition_penalty:float|None=Field(default=None,ge=1,le=3)
    exaggeration:float|None=Field(default=None,ge=0,le=1)

class Benchmark(BaseModel):
    model_id:str='sherpa-cadu'
    voice:str=''
    threads:int=Field(default=2,ge=1,le=6)
    repetitions:int=Field(default=3,ge=1,le=20)
    limit:int=Field(default=0,ge=0,le=15)
    reference:str|None=None

@app.get('/')
def home():return FileResponse(ROOT/'studio/index.html')

@app.get('/studio/r1.js')
def studio_extension():return FileResponse(ROOT/'studio/r1.js',media_type='application/javascript')

@app.get('/health')
def health():return {'status':'ok',**runtime.health(),'resources':snapshot(),'network_required':False}

@app.get('/hardware')
def hardware():return {'static':read_json(ROOT/'reports/hardware.json',{}),'live':snapshot()}

@app.get('/mission')
def mission():return read_json(ROOT/'reports/progress.json',{'percent':0,'basis':'Checkpoint unavailable'})

@app.get('/models')
def models():return listing()

@app.get('/voices')
def voices():return [{'model_id':m['id'],'voice':v,'installed':m['installed']} for m in listing() for v in m['voices']]

@app.post('/models/{model_id}/prepare',status_code=202)
def model_prepare(model_id:str):
    get(model_id)
    return jobs.submit('prepare',lambda p,c:prepare(model_id,cancel_event=c))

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
    from .controls import controls_for_model,normalize_controls
    requested={k:v for k,v in body.model_dump().items() if k in ['temperature','top_p','top_k','repetition_penalty','exaggeration'] and v is not None}
    if controls_for_model(body.model_id)['seed']['supported']:requested['seed']=body.seed
    normalize_controls(body.model_id,requested)
    return jobs.submit('synthesize',lambda p,c:runtime.synthesize(**body.model_dump(),request_id=c.job_id,cancel_event=c))

class Design(BaseModel):
    model_config=ConfigDict(extra='forbid')
    text:str=Field(min_length=1,max_length=600)
    style:str='formal'
    device:str='CPU'
    description:str|None=Field(default=None,max_length=1000)

@app.post('/design',status_code=202)
def voice_design(body:Design):
    from .design import generate,STYLES
    available={r['device'] for r in read_json(ROOT/'reports/voice-design.json',{}).get('rows',[])}
    if not (ROOT/'models/qwen-voicedesign/qwen-talker-1.7b-voicedesign-Q4_K_M.gguf').is_file():raise ValueError('Voice Design weights retired for disk; prepare known artifacts first')
    if body.device not in available or body.style not in STYLES:raise ValueError('Choose a validated device and style')
    def work(p,c):
        runtime.unload();return generate(**body.model_dump(),cancel_event=c)
    return jobs.submit('voice-design',work)

@app.post('/batch',status_code=202)
def batch(body:list[Synthesis]):
    if not 1<=len(body)<=50:raise ValueError('Batch size 1–50')
    def work(p,c):
        result=[]
        for i,item in enumerate(body):
            if c.is_set():break
            result.append(runtime.synthesize(**item.model_dump(),cancel_event=c));p(i+1,len(body))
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
    seed:int=Field(default=42,ge=0,le=2147483647)

@app.post('/convert',status_code=202)
def convert(body:Conversion):
    from .references import authorized
    inside(body.source,'outputs');authorized(body.reference)
    return jobs.submit('convert',lambda p,c:runtime.convert(**body.model_dump(),cancel_event=c))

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
def results(limit:int=5000):
    from .recordings import listing as recording_list
    if not 1<=limit<=10000:raise ValueError('Result limit 1–10000')
    return recording_list()[:limit]

@app.get('/phrases')
def corpus_phrases():
    from .recordings import phrases
    return phrases()

@app.get('/pronunciation')
def pronunciation_dictionary():
    from .pronunciation import dictionary
    return dictionary()

@app.post('/pronunciation')
def pronunciation_save(body:dict):
    from .pronunciation import save
    return save(body)

@app.post('/pronunciation/preview')
def pronunciation_preview(body:dict):
    from .pronunciation import transform
    text=body.get('text','')
    if not isinstance(text,str) or not 1<=len(text)<=12000:raise ValueError('Text 1–12000 required')
    return transform(text,body.get('mode','normalized'),body.get('model_id',''))

@app.get('/reports')
def reports():return {'benchmarks':summaries(),'research':read_json(ROOT/'reports/candidate-research.json',[]),'ranking':read_json(ROOT/'reports/ranking.json',{}),
                     'feasibility':read_json(ROOT/'reports/candidate-matrix.json',[]),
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
async def upload(file:UploadFile|None=File(None),rights:str=Form(''),consent:str=Form('false'),transcript:str=Form(''),source_kind:str=Form('')):
    errors={}
    try:reference_authorization(rights,consent,source_kind)
    except ReferenceValidationError as exc:errors.update(exc.errors)
    if file is None:errors['file']='Selecione um arquivo de áudio autorizado.'
    if errors:raise ReferenceValidationError(errors)
    temp=ROOT/'references'/f'.upload-{uuid.uuid4().hex}.wav'
    try:
        n=0
        with temp.open('wb') as f:
            while chunk:=await file.read(2**20):
                n+=len(chunk)
                if n>40*2**20:raise ReferenceValidationError({'file':'O áudio deve ter no máximo 40 MB.'})
                f.write(chunk)
        return import_reference(temp,rights,consent,transcript,source_kind=source_kind)
    finally:temp.unlink(missing_ok=True)

@app.post('/datasets/prepare',status_code=202)
def dataset(body:dict):
    return jobs.submit('dataset',lambda p,c:prepare_dataset(body.get('items',[]),body.get('name','demo')))

@app.post('/references/segment')
def segment_reference(body:dict):
    from .references import segment_reference as segment
    return segment(body.get('reference',''),float(body.get('start',0)),float(body.get('end',0)),body.get('text',''),bool(body.get('normalize',False)))

@app.post('/references/transcribe',status_code=202)
def reference_transcribe(body:dict):
    from .transcription import propose
    from .references import authorized
    ref=body.get('reference','');authorized(ref)
    return jobs.submit('transcription',lambda p,c:propose(ref,c))

@app.post('/training/run',status_code=202)
def training_run(body:dict):
    from .training import run_action
    action=body.get('action')
    if action not in ['smoke','resume','export','variants']:raise ValueError('Unknown fixed training action')
    return jobs.submit('training-'+action,lambda p,c:run_action(action,c,p,body.get('dataset','synthetic-kokoro'),body.get('steps',4)))

@app.get('/datasets')
def datasets():return [{'path':str(p.parent.relative_to(ROOT)),**read_json(p)} for p in (ROOT/'datasets').glob('*/manifest.json')]

@app.get('/training-state')
def training_state():
    logs={}
    for name in ['training-ui-smoke.log','training-ui-resume.log','training-ui-export.log','training-ui-variants.log','stage2-piper-training.log','phase3-training.log','training-retry.log','piper-export.log','monotonic-build.log']:
        path=ROOT/'reports/logs'/name
        if path.exists():
            with path.open('rb') as f:
                f.seek(max(0,path.stat().st_size-6000));logs[name]=f.read().decode('utf-8',errors='replace')
    return {'result':read_json(ROOT/'reports/piper-training.json',{}),'export':read_json(ROOT/'reports/piper-export.json',{}),'logs':logs,
            'experiments':[{'path':str(p.parent.relative_to(ROOT)),**read_json(p)} for p in (ROOT/'outputs').glob('piper-training*/training.json')]}

@app.post('/ratings/{rid}')
def rate(rid:str,body:dict):
    from .evaluations import update
    return update(rid,body)

@app.get('/ratings')
def ratings():
    from .evaluations import load
    return load()

@app.get('/evaluation-markers')
def evaluation_markers():
    from .evaluations import MARKERS
    return MARKERS

@app.get('/export/evaluations')
def export_evaluations(format:str='json'):
    from .reporting import export
    from fastapi.responses import Response
    data=export(format)
    return Response(data,media_type='text/csv' if format=='csv' else 'application/json',headers={'Content-Disposition':f'attachment; filename="voice-evaluations.{format}"'})

@app.get('/human-reports')
def human_reports():
    from .reporting import consolidate
    return consolidate()

@app.get('/experiments')
def experiments():
    reconciliation=read_json(ROOT/'reports/JVL-01R5B_RECONCILIATION.json',{}).get('records',[])
    labels={row['experiment_id']:row['disambiguated_name'] for row in reconciliation}
    return [{**read_json(p),'display_name':labels.get(p.stem,read_json(p).get('name'))} for p in (ROOT/'.private/experiments').glob('*.json')]

@app.post('/experiments')
def save_experiment(body:dict):
    name=body.get('name','').strip()
    if not 1<=len(name)<=100:raise ValueError('Experiment name required')
    ids=body.get('result_ids',[])
    if not ids or len(ids)>100 or any(not re.fullmatch(r'[A-Za-z0-9_-]{1,96}',i) or not (ROOT/'outputs'/f'{i}.json').exists() for i in ids):raise ValueError('Valid result IDs required')
    rows=[read_json(ROOT/'outputs'/f'{i}.json') for i in ids]
    rid=uuid.uuid4().hex
    result={'id':rid,'name':name,'results':rows,'schema_version':1,'reproduce':'Parameters retained per result; original authorized references must remain local. No inherited assessment.'}
    atomic_json(ROOT/'.private/experiments'/f'{rid}.json',result);return result

@app.get('/capabilities')
def capabilities():return {'tts':True,'dsp':True,'batch':True,'benchmark':True,'reference_import':True,'dataset_preparation':True,
    'voice_design':{'supported':bool(read_json(ROOT/'reports/voice-design.json',{}).get('rows')) and (ROOT/'models/qwen-voicedesign/qwen-talker-1.7b-voicedesign-Q4_K_M.gguf').is_file(),'devices':sorted({r['device'] for r in read_json(ROOT/'reports/voice-design.json',{}).get('rows',[])}),'reason':'CPU/Vulkan validated; weights may be retired for serial storage. Prepare with scripts/prepare_extras.py voice-design before generation. Original fictional voice, not reference cloning.'},
    'training':{'supported':True,'reason':'Fixed guarded CPU actions: compact smoke, checkpoint warm-start, ONNX export and INT8/Sherpa checks. No quality voice claim; current RAM/disk guards apply.'},
    'voice_conversion':{'supported':(ROOT/'models/OpenVoiceV2/converter/checkpoint.pth').exists() and (ROOT/'reports/openvoice.json').exists(),'reason':'OpenVoice V2 requires installed checkpoint, dependencies, authorized reference and validated smoke'}}

@app.get('/controls/{model_id}')
def inference_controls(model_id:str):
    from .controls import controls_for_model
    return controls_for_model(model_id)
