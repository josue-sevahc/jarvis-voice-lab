"""Pinned official alternative artifacts, deterministic downloads and provenance."""
import argparse
from voice_lab.paths import ROOT,read_json
from voice_lab.registry.models import download
p=argparse.ArgumentParser();p.add_argument('candidate',choices=['fish','voice-design','retired-qwen']);a=p.parse_args()
if a.candidate=='retired-qwen':
 for r in read_json(ROOT/'reports/retired-artifacts.json',[]):
  if r['path'].startswith('models/qwen3-tts-gguf/'):download(r['url'],ROOT/r['path'],r['sha256'],expected_source=r.get('digest_source','previous local TOFU SHA'))
else:
 repo='fishaudio/fish-speech-1.5' if a.candidate=='fish' else 'Serveurperso/Qwen3-TTS-GGUF'
 meta=next(r for r in read_json(ROOT/'reports/additional-candidates.json') if r['repo']==repo)
 names=['config.json','special_tokens.json','tokenizer.tiktoken','model.pth','firefly-gan-vq-fsq-8x1024-21hz-generator.pth'] if a.candidate=='fish' else ['qwen-talker-1.7b-voicedesign-Q4_K_M.gguf','qwen-tokenizer-12hz-Q4_K_M.gguf']
 base=ROOT/'models'/('fish-speech-1.5' if a.candidate=='fish' else 'qwen-voicedesign')
 for name in names:
  assert any(f['name']==name for f in meta['files'])
  print(name,flush=True);retired=next((r for r in reversed(read_json(ROOT/'reports/retired-artifacts.json',[])) if r['path']==str((base/name).relative_to(ROOT))),{})
  download(f"https://huggingface.co/{repo}/resolve/{meta['revision']}/{name}",base/name,retired.get('sha256'),expected_source='previous verified local SHA; original TOFU trust')
