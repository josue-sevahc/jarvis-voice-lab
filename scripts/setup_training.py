"""Build the upstream alignment extension only inside the lab checkout."""
import subprocess,sys
from voice_lab.paths import ROOT
base=ROOT/'external/piper1-gpl/src/piper_tts/train/vits/monotonic_align'
subprocess.run([sys.executable,'setup.py','build_ext','--inplace'],cwd=base,check=True)
