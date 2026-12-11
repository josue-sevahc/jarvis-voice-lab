"""Compile large generated SPIR-V array with clang to reduce parser memory.
C++ ABI remains libstdc++; the generated file contains data, not ggml compute.
"""
import os,subprocess,shlex,json
from pathlib import Path
from voice_lab.paths import ROOT,atomic_json
build=ROOT/'external/qwentts.cpp/build-vulkan'
p=subprocess.run(['cmake','-S',str(ROOT/'external/qwentts.cpp'),'-B',str(build),'-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
p.check_returncode()
commands=json.loads((build/'compile_commands.json').read_text())
entry=next(x for x in commands if x['file'].endswith('/mul_mm.comp.cpp'))
args=shlex.split(entry['command']);args[0]='/usr/bin/clang++';args=['-O0' if x=='-O3' else x for x in args]
index=args.index('-o')+1;args[index]=str(Path(entry['directory'])/args[index])
print('Compile shader arrays via clang -O0',flush=True)
p=subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/bounded.py'),'--seconds','180','--',*args],cwd=entry['directory'])
atomic_json(ROOT/'reports/vulkan-array-compile.json',{'exit_code':p.returncode,'compiler':'clang++ -O0 for generated mul_mm.comp.cpp data only','source_bytes':os.path.getsize(entry['file']),'rest_of_backend':'GCC -O3 unchanged'})
raise SystemExit(p.returncode)
