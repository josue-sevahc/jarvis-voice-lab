"""Evidence checklist, separate technical closure, coverage and integration readiness."""
from voice_lab.paths import ROOT,read_json,atomic_json
def main():
    v=read_json(ROOT/'reports/r1-validation.json',{});p=read_json(ROOT/'reports/preservation-audit.json',{})
    clone=read_json(ROOT/'reports/cloning-r1.json',{});training=read_json(ROOT/'reports/piper-training.json',{})
    dimensions={
      'Implementação técnica': [('comparação por frase/modelo',v.get('comparison')),('observações e marcadores',v.get('assessment')),('fluxo de clonagem',v.get('cloning_ui')),('dicionário de pronúncia',v.get('pronunciation')),('corpus e treinamento controlado',v.get('training_ui')),('relatórios e exportação',v.get('export')),('relatório consolidado R1',v.get('final_report')),('inventário final',v.get('inventory'))],
      'Validação automatizada':[('testes',v.get('tests')),('navegador',v.get('browser')),('reinicialização',v.get('restart')),('recuperação',v.get('recovery')),('inferência offline',v.get('offline')),('avaliações preservadas',p.get('status')=='PASS'),('áudios preservados',p.get('audio_hashes_preserved'))],
      'Experimentos executados':[('baterias originais',bool(read_json(ROOT/'reports/comparison-matrix.json',[]))),('referências pareadas',len(clone.get('rows',[]))==6),('pronúncia demonstrada',len(read_json(ROOT/'reports/pronunciation-experiment.json',{}).get('rows',[]))==4),('anomalias investigadas',bool(read_json(ROOT/'reports/anomaly-investigation.json',{}).get('long_recordings')))],
      'Clonagem funcional':[('OpenVoice local',any(r.get('model_id')=='openvoice-v2' for r in clone.get('rows',[]))),('Chatterbox local',any(r.get('model_id')=='chatterbox-onnx-q4' for r in clone.get('rows',[]))),('duas referências',len(clone.get('references',[]))==2),('influência medida',all(r.get('target_preferred_by_converter_embedding') for r in clone.get('rows',[])) and len(clone.get('rows',[]))==6)],
      'Treinamento experimental':[('pipeline e smoke',training.get('status')=='TRAINING_SMOKE_PASS'),('exportação ONNX',read_json(ROOT/'reports/piper-export.json',{}).get('status')=='EXPORT_PASS'),('INT8/Sherpa',len(read_json(ROOT/'reports/piper-variants.json',{}).get('rows',[]))==2),('jornada de corpus',v.get('training_ui'))],
      'Prontidão para integração':[('contrato Python/Rust',bool(read_json(ROOT/'reports/final-validation.json',{}).get('python_client_wav_bytes'))),('JARVIS intacto',v.get('jarvis_preserved')),('qualidade final aprovada pelo titular',False)]}
    result={}
    for key,checks in dimensions.items():
        passed=sum(bool(ok) for _,ok in checks);result[key]={'passed':passed,'total':len(checks),'percent':round(100*passed/len(checks)),
        'status':'verificado' if passed==len(checks) else 'pendente','criteria':[{'criterion':label,'pass':bool(ok)} for label,ok in checks]}
    technical=[x for k,x in result.items() if k!='Prontidão para integração'];passed=sum(x['passed'] for x in technical);total=sum(x['total'] for x in technical)
    ratings=read_json(ROOT/'reports/ratings.json',{});n=sum('score'in r for r in ratings.values())
    result['Homologação humana']={'passed':n,'total':None,'percent':None,'status':'EM_ANDAMENTO; 53 avaliações iniciais preservadas. Não inferir aprovação final de notas parciais.'}
    progress={'mission':'JVL-01R1','percent':round(100*passed/total),'technical_criteria_passed':passed,'technical_criteria_total':total,
              'basis':'Percentual de critérios técnicos comprovados, sem estimativa de tempo. Homologação humana e prontidão de integração aparecem separadas; nenhum código foi integrado ao JARVIS.',
              'dimensions':result,'closure':'TECHNICALLY_COMPLETE' if passed==total else 'PARTIALLY_COMPLETE'}
    atomic_json(ROOT/'reports/progress.json',progress);print(progress['percent'],passed,total)
if __name__=='__main__':main()
