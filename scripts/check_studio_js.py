"""Parse the actual inline Studio JavaScript without executing browser APIs."""
from pathlib import Path
import re,subprocess
from voice_lab.paths import ROOT
html=(ROOT/'studio/index.html').read_text();scripts=re.findall(r'<script>(.*?)</script>',html,re.S)
output=ROOT/'outputs/studio-inline-check.js';output.write_text('\n'.join(scripts));subprocess.run(['node','--check',str(output)],check=True);print('Studio JavaScript syntax PASS')
