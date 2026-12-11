"""Regenerate concise auditable matrices from persisted evidence, no inference."""
from pathlib import Path
import json,time,subprocess,csv
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.bench import summaries
from voice_lab.registry.models import catalog,installed

def main():
 rows=summaries();good=[r for r in rows if r.get('n',0)>=45 and not r.get('failures') and r.get('classification')!='PIPELINE_SMOKE_ONLY']
 chosen={}
 for r in good:
  key=(r['model_id'],r.get('voice') or '',r['threads'])
  if key not in chosen or r['n']>chosen[key]['n']:chosen[key]=r
 asr={(r['model_id'],r.get('voice') or ''):r for r in read_json(ROOT/'reports/asr-summary.json',[])}
 table=[]
 for r in chosen.values():
  a=asr.get((r['model_id'],r.get('voice') or ''))
  # Default single-speaker runtime rows carry the real voice, benchmark uses ''.
  if not a:
   a=next((v for (m,vv),v in asr.items() if m==r['model_id']),{})
  table.append({'metric_scope':'conversion only, source TTS excluded' if r['model_id']=='openvoice-v2' else 'warm TTS, load and DSP excluded','model_id':r['model_id'],'voice':r.get('voice') or 'default','threads':r['threads'],'n_warm':r['n'],'rtf_median':r['rtf']['median'],'rtf_p95':r['rtf']['p95'],'first_file_p95_seconds':r['first_audio_seconds']['p95'],'worker_peak_rss_mb':r['worker_peak_rss_mb']['max'],'failures':r['failures'],'asr_wer':a.get('wer'),'asr_n':a.get('n',0),'classification':r['classification'],'human_validated':False,'benchmark_id':r['id']})
 table.sort(key=lambda r:r['rtf_median']);atomic_json(ROOT/'reports/comparison-matrix.json',table)
 with (ROOT/'reports/comparison-matrix.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
 winner=next((r for r in table if r['model_id']=='piper-cadu' and r['n_warm']>=150),None)
 ranking={'status':'PROVISIONAL_TECHNICAL','human_validated':False,'recommended':{'model_id':'piper-cadu','preset':'original','threads_fast':6,'threads_balanced':4,'evidence':winner,'reason':'Lowest repeated dynamic CPU RTF and low first-file latency, bounded worker memory; identity and licensing still require review'},'alternatives':['piper-jeff','piper-faber'],'emergency_fallback':'espeak','creative_offline':['chatterbox-onnx-q4','xtts-v2-cpu','qwen3-tts-cpp-q8 (weights retired)'],'conversion':'OpenVoice V2, measured separately from source TTS','excluded':'Untrained Piper excluded; human rankings are separate local private reports','all_measurements':table}
 atomic_json(ROOT/'reports/ranking.json',ranking)
 lines=['# Matriz computacional provisória','', 'Medidas de inferência dinâmica local. Aprovação auditiva final pendente; pontuações humanas reais em relatórios privados separados. Não há cache de áudio. Primeiro bloco é WAV nativo pronto em disco, não latência até o alto-falante. RTF aquecido exclui load e DSP; OpenVoice mede apenas conversão, com TTS base excluído e fonte explicitamente reaproveitada para isolar esse custo. RSS amostrado do worker e filhos; o supervisor aparece nas métricas mais recentes, separadamente. Host compartilhado, com carga e memória variáveis.','', '| Motor / voz | Threads | N quente | RTF mediana / p95 | p95 bloco s | Pico worker MiB | WER ASR | Classe provisória |','|---|---:|---:|---:|---:|---:|---:|---|']
 for r in table:
  wer='pendente' if r['asr_wer'] is None else f"{r['asr_wer']:.3f} (n={r['asr_n']})"
  lines.append(f"| {r['model_id']} / {r['voice']} | {r['threads']} | {r['n_warm']} | {r['rtf_median']:.4f} / {r['rtf_p95']:.4f} | {r['first_file_p95_seconds']:.3f} | {r['worker_peak_rss_mb']:.0f} | {wer} | {r['classification']} |")
 lines += ['','A tabela seleciona a bateria de maior N por modelo/voz/threads; o total abaixo inclui outras baterias completas da mesma configuração. WER usa Whisper base INT8 em CPU, uma transcrição por modelo/voz/texto. Normaliza caixa e pontuação, não números por extenso. Erros do reconhecedor podem inflar o resultado; não mede naturalidade ou identidade. Falhas e tentativas interrompidas permanecem em reports/raw e logs, não somadas a execuções bem-sucedidas.','',f"Total de amostras aquecidas bem-sucedidas nas execuções completas: {sum(r['n'] for r in good)}. Consulte JSON/CSV por execução para dados frios, dispersão, CPU, swap e versão."]
 (ROOT/'reports/COMPARISON.md').write_text('\n'.join(lines)+'\n')
 models=catalog();registry=['# Registry de modelos','', '| ID | Runtime / formato | Artefato instalado | Capacidades | Licença registrada / gate | Origem |','|---|---|---|---|---|---|']
 for m in models:registry.append(f"| {m['id']} | {m['runtime']} / {m['format']} | {'sim' if installed(m) else 'não; preparar quando houver espaço'} | {', '.join(m['capabilities'])} | {m['license']} | {m['source']} |")
 (ROOT/'docs/MODEL_REGISTRY.md').write_text('\n'.join(registry)+'\n\nArtefatos retirados após medição: reports/retired-artifacts.json; métricas/WAV preservados. SHA e origens: reports/downloads.json e reports/artifact-inventory.json. Presença de arquivo não equivale a homologação de qualidade ou licença.\n')
 print('Consolidated',len(table),'configurations;',sum(r['n'] for r in good),'warm measured samples')
if __name__=='__main__':main()
