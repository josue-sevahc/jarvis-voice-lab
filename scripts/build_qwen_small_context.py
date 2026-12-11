"""Optional bounded-context runtime variant; reuses verified ggml libraries."""
import subprocess
from pathlib import Path
from voice_lab.paths import ROOT,atomic_json
base=ROOT/'external/qwentts.cpp';build=base/'build-vulkan';source=base/'src/pipeline-tts.cpp'
old='pt->talker.head_dim, 4096, pt->max_batch, kv_type, pt->backend)'
new='pt->talker.head_dim, 1024, pt->max_batch, kv_type, pt->backend)'
s=source.read_text()
if old in s:source.write_text(s.replace(old,new))
else:assert new in s
subprocess.run(['cmake',f'-DSRC_DIR={base}',f'-DOUTPUT={build}/version.h','-P',str(base/'tools/version.cmake')],check=True)
args=['g++','-O2','-std=c++17','-DGGML_MAX_NAME=128','-DQWEN_STATIC','-I'+str(base/'src'),'-I'+str(base),'-I'+str(build),'-I'+str(base/'ggml/include'),*[str(base/p) for p in ['src/qwen.cpp','src/pipeline-tts.cpp','src/pipeline-codec.cpp','tools/qwen-tts.cpp']],'-L'+str(build),'-Wl,-rpath,'+str(build),'-lggml','-lggml-base','-lggml-cpu','-lggml-vulkan','-pthread','-o',str(build/'qwen-tts-context1024')]
p=subprocess.run(args);atomic_json(ROOT/'reports/qwen-small-context-build.json',{'exit_code':p.returncode,'context_tokens':1024,'default_upstream':4096,'expected_kv_reduction_fraction':.75,'graph_weights_unchanged':True,'source_patch':'Only cache capacity changed; this is not upstream default runtime. Reject input/generation beyond context bound.'})
raise SystemExit(p.returncode)
