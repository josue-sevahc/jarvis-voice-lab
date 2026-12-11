"""Reproducible local-only Qwen C++ build, with a local Vulkan SDK."""
import argparse,os,subprocess
from voice_lab.paths import ROOT,atomic_json
p=argparse.ArgumentParser();p.add_argument('--cpu-only',action='store_true');p.add_argument('--configure-only',action='store_true');p.add_argument('--no-configure',action='store_true');a=p.parse_args()
sdk=ROOT/'external/vulkan-sdk/usr';build=ROOT/'external/qwentts.cpp'/('build-cpu' if a.cpu_only else 'build-vulkan')
env={**os.environ,'PATH':str(sdk/'bin')+':'+os.environ['PATH'],'LD_LIBRARY_PATH':str(sdk/'lib/x86_64-linux-gnu')}
args=['cmake','-S','external/qwentts.cpp','-B',str(build),'-DGGML_VULKAN='+('OFF' if a.cpu_only else 'ON'),'-DGGML_CUDA=OFF','-DGGML_METAL=OFF','-DGGML_BUILD_TESTS=OFF','-DGGML_BUILD_EXAMPLES=OFF','-DCMAKE_BUILD_TYPE=Release',f'-DVulkan_INCLUDE_DIR={sdk}/include','-DVulkan_LIBRARY=/usr/lib/x86_64-linux-gnu/libvulkan.so.1',f'-DVulkan_GLSLC_EXECUTABLE={sdk}/bin/glslc',f'-DCMAKE_PREFIX_PATH={sdk}']
if not a.no_configure:
 p=subprocess.run(args,env=env);p.check_returncode()
if not a.configure_only:
 if not a.cpu_only:subprocess.run([str(ROOT/'.venv/bin/python'),'scripts/patch_shader_rule.py'],check=True,cwd=ROOT)
 p=subprocess.run([str(ROOT/'.venv/bin/python'),'scripts/bounded.py','--seconds','600','--','cmake','--build',str(build),'--target','qwen-tts','--parallel','1'],env=env)
 atomic_json(ROOT/'reports'/('qwen-cpu-build.json' if a.cpu_only else 'vulkan-build.json'),{'exit_code':p.returncode,'build':str(build.relative_to(ROOT)),'jobs':1,'scope':'No global SDK/install; local compiler/header packages; shader compilation can hit shared RAM floor'})
 raise SystemExit(p.returncode)
