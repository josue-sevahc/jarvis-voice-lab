import argparse
import json
from .paths import ROOT,atomic_json

def main():
    p=argparse.ArgumentParser(prog='voice-lab');s=p.add_subparsers(dest='command',required=True)
    serve=s.add_parser('serve');serve.add_argument('--port',type=int,default=8765)
    s.add_parser('preflight');s.add_parser('models');s.add_parser('results')
    prep=s.add_parser('prepare');prep.add_argument('model_id')
    synth=s.add_parser('synthesize');synth.add_argument('text');synth.add_argument('--model',default='sherpa-cadu');synth.add_argument('--voice',default='');synth.add_argument('--threads',type=int,default=2);synth.add_argument('--speed',type=float,default=1);synth.add_argument('--preset',default='original')
    bench=s.add_parser('benchmark');bench.add_argument('--model',default='sherpa-cadu');bench.add_argument('--voice',default='');bench.add_argument('--threads',type=int,default=2);bench.add_argument('--repetitions',type=int,default=3);bench.add_argument('--limit',type=int,default=0)
    ref=s.add_parser('import-reference');ref.add_argument('path');ref.add_argument('--rights',required=True);ref.add_argument('--consent',action='store_true');ref.add_argument('--transcript',default='')
    synth.add_argument('--reference',default=None);bench.add_argument('--reference',default=None)
    synth.add_argument('--pronunciation-mode',choices=['original','normalized','model'],default='original')
    synth.add_argument('--seed',type=int,default=42)
    convert=s.add_parser('convert');convert.add_argument('source');convert.add_argument('--reference',required=True);convert.add_argument('--threads',type=int,default=2);convert.add_argument('--tau',type=float,default=.3)
    design=s.add_parser('design');design.add_argument('text');design.add_argument('--style',choices=['formal','assistant'],default='formal');design.add_argument('--device',choices=['CPU','Vulkan0'],default='CPU');design.add_argument('--description')
    args=p.parse_args()
    if args.command=='serve':
        import uvicorn
        uvicorn.run('voice_lab.api:app',host='127.0.0.1',port=args.port,access_log=False);return
    if args.command=='preflight':
        from .hardware import preflight
        r=preflight();atomic_json(ROOT/'reports/hardware.json',r)
    elif args.command=='models':
        from .registry.models import listing
        r=listing()
    elif args.command=='prepare':
        from .registry.models import prepare
        r=prepare(args.model_id)
    elif args.command=='synthesize':
        from .runtime import runtime
        r=runtime.synthesize(args.text,args.model,args.voice,args.threads,args.speed,args.preset,reference=args.reference,pronunciation_mode=args.pronunciation_mode,seed=args.seed)
    elif args.command=='convert':
        from .runtime import runtime
        r=runtime.convert(args.source,args.reference,args.threads,args.tau)
    elif args.command=='design':
        from .design import generate
        r=generate(args.text,args.style,args.device,args.description)
    elif args.command=='benchmark':
        from .bench import run
        r=run(args.model,args.voice,args.threads,args.repetitions,args.limit,progress=lambda d,t:print(f'{d}/{t}',flush=True),reference=args.reference)
    elif args.command=='results':
        from .bench import summaries
        r=summaries()
    else:
        from .references import import_reference
        r=import_reference(args.path,args.rights,args.consent,args.transcript)
    print(json.dumps(r,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
