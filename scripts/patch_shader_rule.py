"""Override only the generated constant-data compile recipe, no inference code."""
from pathlib import Path
import shlex
from voice_lab.paths import ROOT
path=ROOT/'external/qwentts.cpp/build-vulkan/ggml/src/ggml-vulkan/CMakeFiles/ggml-vulkan.dir/build.make'
lines=path.read_text().splitlines();n=0
for i,line in enumerate(lines):
 if line.startswith('\t') and ' -c ' in line and 'mul_mm.comp.cpp.o' in line and ' -o ' in line:
  lines[i]='\t'+shlex.join([str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/embed_shader.py')]);n+=1
if n:path.write_text('\n'.join(lines)+'\n')
print('Generated shader recipe overrides',n)
