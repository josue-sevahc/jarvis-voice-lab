"""Make already measured DSP WAVs accessible in Studio A/B without a fake TTS timing."""
from voice_lab.paths import ROOT,read_json,atomic_json
r=read_json(ROOT/'reports/finalist-experiments.json')
for preset in r['dsp']:
 source=read_json((ROOT/preset['source']).with_suffix('.json'))
 for row in preset['runs']:
  path=ROOT/row['path'];rid=path.stem
  data={'id':rid,'path':row['path'],'raw_path':preset['source'],'model_id':source['model_id'],'voice':source['voice'],'text':source['text'],'preset':preset['preset'],**row,'rtf':None,'worker_peak_rss_mb':None,'first_audio_seconds':None,'timestamp':path.stat().st_mtime,'tts_inference_measured':False,'source_audio_reused_for_dsp_only':True,'notes':'DSP transformation of a previous source. No new TTS inference or cache-speedup claim.'}
  atomic_json(path.with_suffix('.json'),data)
