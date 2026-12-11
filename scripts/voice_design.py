"""Original Voice Design CLI; uses the same guarded implementation as the API."""
import argparse,json
from voice_lab.design import generate,STYLES
from voice_lab.paths import ROOT,atomic_json
p=argparse.ArgumentParser();p.add_argument('--device',choices=['CPU','Vulkan0'],default='CPU');p.add_argument('--style',choices=list(STYLES),default='formal');p.add_argument('--text',default='Às suas ordens, senhor.');p.add_argument('--description');a=p.parse_args()
try:print(json.dumps(generate(a.text,a.style,a.device,a.description),ensure_ascii=False))
except Exception as e:atomic_json(ROOT/'reports/voice-design-failure.json',{'status':'FAILED_ATTEMPT','error':str(e),'device':a.device});raise
