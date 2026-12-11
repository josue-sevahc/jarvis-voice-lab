"""Run upstream training/export modules without installing or rebuilding inference."""
from pathlib import Path
import runpy
import sys
import piper_tts

root=Path(__file__).resolve().parents[1]
piper_tts.__path__.insert(0,str(root/'external/piper1-gpl/src/piper_tts'))
module=sys.argv.pop(1)
runpy.run_module(module,run_name='__main__')
