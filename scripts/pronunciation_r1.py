"""Minimal new matched pronunciation demonstrations, resumable and unrated."""
from voice_lab.runtime import runtime
from voice_lab.paths import ROOT,read_json,atomic_json
TEXT='Python, TypeScript, Docker, PostgreSQL, GitHub, Rust, API, HTTP, CPU, GPU, RAM e JARVIS.'
def main():
    rows=read_json(ROOT/'reports/pronunciation-experiment.json',{}).get('rows',[])
    for model,voice in [('piper-cadu','cadu'),('kokoro-onnx-fp32','pm_alex')]:
        for mode in ['original','normalized']:
            if any(r['model_id']==model and r['pronunciation_mode']==mode for r in rows):continue
            r=runtime.synthesize(TEXT,model,voice=voice,pronunciation_mode=mode,seed=42)
            r.update(experiment_variant='R1 technical pronunciation '+mode)
            atomic_json(ROOT/'outputs'/f'{r["id"]}.json',r);rows.append(r)
            atomic_json(ROOT/'reports/pronunciation-experiment.json',{'rows':rows,'status':'GENERATED_FOR_LISTENING','human_validated':False,'conclusion':'Phonetic dictionary is an opt-in hypothesis. Listening and ASR on original terms may disagree; no automatic quality improvement claim.'})
    runtime.unload()
if __name__=='__main__':main()
