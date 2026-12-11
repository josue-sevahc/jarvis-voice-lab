"""Embed unchanged SPIR-V bytes with assembler, avoiding a 73MB C++ array AST.

Only generated constant data symbols are replaced. CPU/Vulkan compute source
and shader bytes remain identical. Verify every byte against the generated TU.
"""
from pathlib import Path
import re,subprocess,hashlib,time,json
from voice_lab.paths import ROOT,atomic_json
base=ROOT/'external/qwentts.cpp/build-vulkan/ggml/src/ggml-vulkan'
source=base/'mul_mm.comp.cpp';output=base/'CMakeFiles/ggml-vulkan.dir/mul_mm.comp.cpp.o'
assembly=base/'mul_mm.constants.S';records=[];lines=['.section .rodata']
start=time.perf_counter()
with source.open() as f:
 for line in f:
  m=re.match(r'const uint64_t (\w+)_len = (\d+);',line)
  if not m:continue
  name,length=m.group(1),int(m.group(2));declaration=next(f)
  assert declaration.startswith(f'const unsigned char {name}_data[')
  data=bytearray()
  for line in f:
   if line.strip()=='};':break
   data.extend(int(h,16) for h in re.findall(r'0x([0-9a-fA-F]+)',line))
  assert len(data)==length
  spv=base/'vulkan-shaders.spv'/f'{name}.spv'
  assert spv.read_bytes()==data, name
  lines += ['.balign 8',f'.globl {name}_len',f'.type {name}_len, @object',f'{name}_len:',f'.quad {length}',f'.size {name}_len, 8','.balign 4',f'.globl {name}_data',f'.type {name}_data, @object',f'{name}_data:',f'.incbin "{spv}"',f'.size {name}_data, {length}']
  records.append({'name':name,'bytes':length,'sha256':hashlib.sha256(data).hexdigest()})
lines += ['.section .note.GNU-stack,"",@progbits']
assembly.write_text('\n'.join(lines)+'\n')
subprocess.run(['/usr/bin/cc','-fPIC','-c',str(assembly),'-o',str(output)],check=True)
atomic_json(ROOT/'reports/vulkan-constants.json',{'status':'PASS','seconds':time.perf_counter()-start,'source_bytes':source.stat().st_size,'object_bytes':output.stat().st_size,'symbols':len(records)*2,'shader_bytes_unchanged':True,'shaders':records,'method':'Assembler incbin of byte-verified original generated SPIR-V; same global C symbols and uint64 lengths; no compute code or shader modification'})
print('EMBED PASS',len(records),'shaders',round(time.perf_counter()-start,2),'s')
