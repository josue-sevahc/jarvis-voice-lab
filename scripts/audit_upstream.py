"""Read-only, selective provenance and interface audit of OpenJarvis."""
import ast
import hashlib
import subprocess
from voice_lab.paths import ROOT,atomic_json

base=ROOT/'external/OpenJarvis'
paths=['src/openjarvis/speech/tts.py','src/openjarvis/speech/kokoro_tts.py','src/openjarvis/speech/_tts_discovery.py',
       'src/openjarvis/speech/faster_whisper.py','src/openjarvis/speech/voice_io.py','src/openjarvis/core/registry.py',
       'src/openjarvis/cli/_voice_chat.py','src/openjarvis/tools/text_to_speech.py','src/openjarvis/telemetry/instrumented_engine.py',
       'docs/user-guide/benchmarks.md','tests/server/test_speech_routes.py']
paths += [str(p.relative_to(base)) for p in (base/'tests/speech').glob('*.py')]
rows=[]
for name in paths:
    p=base/name
    if not p.exists():rows.append({'path':name,'present':False});continue
    source=p.read_text();entry={'path':name,'present':True,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':len(source.splitlines())}
    if p.suffix=='.py':
        tree=ast.parse(source)
        entry.update(classes=[n.name for n in ast.walk(tree) if isinstance(n,ast.ClassDef)],
            public_functions=[n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and not n.name.startswith('_')],
            signals={k:source.count(k) for k in ['RLock','OrderedDict','warm','cache','cancel','health','openai','cartesia','elevenlabs']})
    rows.append(entry)
commit=subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip()
report={'repository':'https://github.com/josue-sevahc/OpenJarvis','commit':commit,'expected_commit':'a5d7e75c56eef882298f54b265cb41f2fe0561cf',
        'license':'Apache-2.0','notice_present':(base/'NOTICE').exists(),'files':rows,
        'reused_code':['src/openjarvis/speech/tts.py'],'adapted_concepts':['registry','lazy loading','bounded model cache','inference lock','sentence segmentation','telemetry'],
        'cloud_fallback_imported':False}
atomic_json(ROOT/'reports/upstream-audit.json',report)
print(commit,len(rows),'audited paths',sum(r['present'] for r in rows),'present')
