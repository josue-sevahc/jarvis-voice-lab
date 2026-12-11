"""Rebuild public technical evidence and private human reports without inference."""
import csv,io,json,time
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.registry.models import listing
from voice_lab.reporting import consolidate,export
from voice_lab.bench import summaries

def main():
    progress=read_json(ROOT/'reports/progress.json',{});validation=read_json(ROOT/'reports/r1-validation.json',{})
    preservation=read_json(ROOT/'reports/preservation-audit.json',{});clone=read_json(ROOT/'reports/cloning-r1.json',{})
    anomalies=read_json(ROOT/'reports/anomaly-investigation.json',{});matrix=read_json(ROOT/'reports/comparison-matrix.json',[])
    models=listing();human=consolidate();design=read_json(ROOT/'reports/voice-design.json',{});xtts=read_json(ROOT/'reports/xtts.json',{})
    fish=read_json(ROOT/'reports/fish-fp32.json',{});training=read_json(ROOT/'reports/piper-training.json',{})
    complete=[r for r in summaries() if r.get('n',0)>=45 and not r.get('failures') and r.get('classification')!='PIPELINE_SMOKE_ONLY']
    public={'mission':'JVL-01R1','status':progress.get('closure','PARTIALLY_COMPLETE'),'technical_percent':progress.get('percent',0),
            'human_homologation':'IN_PROGRESS_FINAL_APPROVAL_PENDING','initial_assessments':preservation.get('initial_assessments'),
            'current_assessments':human['scored'],'preservation':preservation,'validation':validation,
            'installed_catalog_configurations':sum(m['installed'] for m in models),'catalog_configurations':len(models),
            'matched_clone_results':len(clone.get('rows',[])),'reference_influence_proxy_passes':sum(r.get('target_preferred_by_converter_embedding',False) for r in clone.get('rows',[])),
            'original_benchmark_configurations':len(matrix),'original_warm_samples':sum(r['n_warm'] for r in matrix),'all_complete_warm_samples':sum(r['n'] for r in complete),'complete_batteries':len(complete),
            'new_audio_ratings':'Never assigned automatically','jarvis_integration':'NOT_PERFORMED','timestamp':time.time()}
    atomic_json(ROOT/'reports/r1-final-status.json',public)
    # These include real human values and remain local/ignored.
    atomic_json(ROOT/'reports/human-summary.json',human)
    (ROOT/'reports/human-samples.json').write_text(export('json'))
    (ROOT/'reports/human-samples.csv').write_text(export('csv'))
    hl=['# Evidências humanas privadas — JVL-01R1','',f'{human["scored"]} amostras pontuadas; {human["notes"]} observações. Aprovação final pendente. Não versionar este relatório.',
        '', '| Modelo / voz / preset / referência | N avaliado | Média | Distribuição | Frases corpus /15 | Gravações totais |','|---|---:|---:|---|---:|---:|']
    for g in human['rankings']['perceived_quality']:
        hl.append(f'| {g["model_id"]} / {g["voice"]} / {g["preset"]} / {g["reference"] or "sem referência registrada"} | {g["assessed"]} | {g["mean"]:.2f} | {g["distribution"]} | {g["rated_corpus_phrases"]} | {g["recordings"]} |')
    hl+=['','## Rankings separados','',human['caveat'],'','```json',json.dumps(human['rankings'],ensure_ascii=False,indent=2),'```']
    (ROOT/'reports/HUMAN_RESULTS.md').write_text('\n'.join(hl)+'\n')
    lines=['# JVL-01R1 — Relatório consolidado','',f'**Parecer técnico: {public["status"]}. Homologação humana: EM ANDAMENTO; aprovação auditiva final pendente.**','',
      '## 1. Resumo executivo','',
      'Laboratório local com comparação por frase/modelo, avaliações preservadas, observações e marcadores, diagnóstico de anomalias, pronúncia reversível, Voice Cloning Lab, jornada de corpus e treinamento controlado. Não houve integração, push, deploy, PR ou alteração no JARVIS principal. Não há serviço pago ou inferência remota obrigatória.',
      f'O indicador técnico é {public["technical_percent"]}% dos critérios verificáveis da R1, separado de homologação e prontidão de integração. Ele não representa tempo restante nem qualidade de voz aprovada.',
      '', '## 2. Estado inicial e final','',
      f'Inicial: main em `{(ROOT/".private/jvl01r1-initial/git-head.txt").read_text().strip()}`, alterações locais anteriores preservadas, Dashboard 91% desatualizado. Snapshot Git local em `.private/jvl01r1-initial/git-status.txt`. Snapshot de 1.527 metadados e 4.150 WAVs. A fila anterior já havia terminado. Foram encontradas 53 avaliações reais.',
      f'Final: {public["installed_catalog_configurations"]} configurações instaladas de {len(models)} entradas; {human["recordings"]} gravações indexadas, sem deduplicação que esconda IDs/avaliações. Pesos retirados para retenção serial continuam discriminados em `retired-artifacts.json`; nenhum áudio original foi retirado.',
      '', '## 3. Requisitos anteriores concluídos e pendentes','',
      f'Preservadas {len(matrix)} configurações consolidadas, com {public["original_warm_samples"]} medições warm selecionadas. Total bruto: {public["all_complete_warm_samples"]} medições em {public["complete_batteries"]} baterias completas. A matriz usa a bateria de maior N por modelo/voz/threads; síntese e conversão têm escopos separados. Matrizes e JSON/CSV preservados. Cadu finalista com 150 amostras warm, variantes Piper/Sherpa/Kokoro, Chatterbox com 45 amostras warm, OpenVoice com 45 conversões separadas, clientes Python/Rust HTTP, contrato real OpenJarvis, exportação Piper e variantes INT8/Sherpa.',
      'Permanecem condicionais: RVC sem modelo de identidade autorizado; F5 PT-BR com checkpoint inacessível; Chatterbox PT-BR V3 e Fish S2-Pro fora do orçamento de armazenamento adicional. A matriz CANDIDATES.md distingue variantes, licenças e estado. O binário Rust nativo anterior aborta antes de gerar áudio; isso é FAIL preservado, não uma medição bem-sucedida. Correção/integração no projeto principal ficou fora do escopo autorizado.',
      '', '## 4. Alterações funcionais','',
      '- Comparison Lab: modo inicial por frase, IDs por hash do texto original normalizado apenas em NFC/espaços; modo por modelo/família; filtros combináveis, ordenação, paginação de 30 cards, texto recolhível, reprodução exclusiva/sequencial e persistência de sessão.',
      '- Avaliações: updates parciais sob flock, gravação atômica, histórico anterior reversível; observações editáveis com estado visual e salvamento no blur, marcadores opcionais. Favoritar ou escrever não cria pontuação.',
      '- Voice Cloning Lab: autorização/importação/validação/escuta, referência condicionada Chatterbox/XTTS, conversão existente, TTS+OpenVoice, DSP e voz de treinamento distinguíveis; Voice Design por descrição com CPU/Vulkan comprovados; configuração reproduzível privada e exportações.',
      '- Metadados novos: texto original/enviado, pronúncia, dicionário aplicado, seed, referência/hash e linhagem da conversão. Legados sem referência registrada são sinalizados; não foram atribuídas referências presumidas.',
      '', '## 5. Inventário, licenças e offline','',
      'Inventário de arquivos/hashes em artifact-inventory.json e catálogo detalhado em docs/MODEL_REGISTRY.md. Código/pesos/referências têm direitos distintos: Piper GPL com termos individuais dos dados; Sherpa Apache; Kokoro Apache-2.0; OpenVoice MIT; Chatterbox ONNX MIT; Fish1.5 código Apache e pesos CC-BY-NC-SA4; XTTS CPML; Qwen pesos Apache/runtime MIT. Miro tem conflito de termos NC/ND versus NC/SA documentado. Nenhuma licença geral dos pesos autoriza automaticamente uma voz real de terceiros.',
      'As referências pareadas R1 são Alex e Dora sintéticos produzidos localmente com Kokoro, com consentimento técnico, origem, transcrição e SHA registrados. Referências pessoais, datasets, notas humanas e pesos ficam fora do Git.',
      'CPU é baseline. Piper teve trace nativo sem transmissão Internet; OpenVoice e Chatterbox completaram novas inferências com conexões Python negadas. Esse teste não é prova universal de ausência de qualquer syscall em todos os candidatos. Vulkan funcionou no Qwen, sem alegação geral de aceleração ONNX ou redução de memória total da GPU integrada.',
      '', '## 6. Preservação das avaliações','',
      f'{preservation.get("initial_assessments")}/53 avaliações iniciais com valores idênticos; {preservation.get("current_assessments")} pontuações atuais. {preservation.get("initial_audio_files")}/4150 hashes de WAV originais preservados. Auditoria: **{preservation.get("status")}**. Backup recuperável `.private/jvl01r1-initial`; histórico `.private/assessment-history`. Nenhuma migração destrutiva ou renumeração.',
      'Navegador e testes utilizam avaliações/jobs isolados. Notas simuladas não são usadas na persistência do titular. A reinicialização verificou a conservação de valores anteriores e de observações novas no armazenamento isolado.',
      '', '## 7. Anomalias e causa raiz','',
      'Quatro streamtests têm ~229,8s. A entrada contém 80 repetições da mesma frase; três têm 80 blocos e um tem 81 blocos (bloco adicional de espaço em branco). A soma dos WAVs e pausas coincide com a saída, diferença de 0 s. A causa demonstrada é entrada repetida de teste de streaming apresentada junto às amostras, sem evidência de degeneração neural ou duplicação na concatenação. Os testes futuros usam 12 repetições. Os quatro arquivos, inclusive a avaliação existente, continuam disponíveis e sinalizados.',
      'O ASR da gravação longa avaliada retornou texto vazio (WER 1). Isso é uma limitação observada do reconhecedor sobre esse áudio e não prova de silêncio: PCM, RMS, blocos e duração são válidos. Não foi substituída por uma transcrição inventada. Consulte anomaly-investigation.json, metadados e asr-r1.json.',
      'Detecção leve em novas gerações e scanner incremental: arquivo inválido/vazio, silêncio, clipping, entrada repetida, duração relativa ao número de palavras/velocidade, divergência ASR e repetição adicional na transcrição. Não existe corte universal que invalide falas longas legítimas. Flags automáticas são separadas dos marcadores humanos.',
      '', '## 8. Clonagem e conversão executadas','',
      'Texto pareado: “Todos os sistemas estão operacionais.”, seed 42, duas referências distintas. RTF OpenVoice mede somente conversão; TTS base é excluído. Chatterbox mede a síntese condicionada, portanto os custos têm escopos distintos. Piper Cadu→OpenVoice (2), Kokoro Alex→OpenVoice (2) e Chatterbox (2): seis WAVs reais. Em 6/6, o embedding do resultado ficou mais próximo da referência selecionada. Cosseno entre as referências: 0,633. É evidência de influência do condicionamento, com possível viés do próprio descritor do conversor, não aprovação humana de identidade.',
      '', '| Estratégia | Referência | RTF | Cosseno Alex | Cosseno Dora |','|---|---|---:|---:|---:|']
    for r in clone.get('rows',[]):
        cs=r.get('target_embedding_cosines',[0,0]);lines.append(f'| {r.get("source_model_id",r["model_id"])} → {r["model_id"]} | {r["reference"].split("/")[-1][:8]} | {r["rtf"]:.3f} | {cs[0]:.3f} | {cs[1]:.3f} |')
    lines+=['',f'Fish FP32: {len(fish.get("rows",[]))} smokes, RTFs {[round(r["rtf"],2) for r in fish.get("rows",[])]}, contra 42–59 em BF16 emulado nesta CPU AVX2. Qwen 0.6B Q8 teve 3 clones anteriores. Qwen VoiceDesignQ4: {len(design.get("rows",[]))} gerações completas em CPU/Vulkan, EOS confirmado; CLI frio inclui carregamento; pesos retirados ao final para priorizar XTTS instalado, com restauração conhecida e interface desabilitada. Nenhuma comparação de velocidade GPU é inferida de poucos smokes.',
      f'XTTS: {xtts.get("status",read_json(ROOT/"reports/xtts-failure.json",{}).get("status","não concluído"))}; {len(xtts.get("rows",[]))} WAVs. Evidência detalhada xtts.json/xtts-failure.json e xtts-feasibility.json, sem converter bloqueios anteriores em sucesso. Adaptador instalado no fluxo TTS condicionado do Voice Cloning Lab; duas referências adicionais estão em xtts-matched-reference.json.',
      '', '## 9. Treinamento experimental','',
      'Pipeline inicial: VITS compacto 96/384/4 camadas, batch 1, CPU com 2 threads, quatro passos manuais G/D em duas batches inicialmente; discriminador de escala ativo e cinco de período congelados/pulados. Checkpoint real e ONNX~14MiB. INT8 só MatMul/Gemm (convoluções float), sem redução de tamanho/velocidade presumida. Piper e Sherpa geraram WAV finito; fala não homologada, potencialmente ininteligível. Esses modelos são excluídos de ranking/ASR e da síntese normal.',
      'Jornada R1: importação/autorização, proposta ASR local, revisão, segmento derivado, normalização opcional, validação, manifest e estatísticas, dataset não destrutivo. Ações fixas smoke/resume/export/variants, seleção de dataset preparado, 4–8 passos e limites. Não há executor arbitrário. Warm-start restaura somente pesos, reinicia otimizador/contador; não é retomada exata. Novos checkpoints/configs/exports têm revisão, preservando os anteriores; cadastro personalizado fica privado.',
      f'Último treino: `{training.get("status")}`, global_step={training.get("global_step")}, resumed_from={training.get("resumed_from")}. Logs e estados no Training Lab e reports/TRAINING.md.',
      '', '## 10. Métricas e rankings','',
      'Rankings percebidos, eficiência, clonagem/conversão, equilíbrio diário e evolução personalizada são separados. Pontuações, observações, N, distribuição e cobertura por configuração estão no **HUMAN_RESULTS.md privado**, human-summary.json e human-samples.json/CSV, disponíveis também em Reports. Médias com coberturas distintas não estabelecem vencedor universal. Amostras novas ficam pendentes.',
      'Eficiência warm existente (carga/DSP fora do RTF; bloco WAV disponível, não latência no alto-falante):','',
      '| Modelo / voz / threads | N warm | RTF mediano | p95 primeiro bloco(s) | Pico worker MiB |','|---|---:|---:|---:|---:|']
    for r in matrix[:8]:lines.append(f'| {r["model_id"]} / {r["voice"]} / {r["threads"]} | {r["n_warm"]} | {r["rtf_median"]:.4f} | {r["first_file_p95_seconds"]:.3f} | {r["worker_peak_rss_mb"]:.0f} |')
    lines+=['','Dicionário experimental: lista de 13 termos, n=1 lista por modo/motor; WER Piper 0,769→0,385, Kokoro 0,692→0,231. ASR pode errar termos estrangeiros; resultado não atribui nota humana nem comprova naturalidade. Texto original permanece registrado e a transformação é opcional por modelo.',
      '', '## 11. Testes PASS, FAIL, SKIP e BLOCKED','',
      '- PASS: suíte automatizada final e navegador funcional conforme r1-validation.json; preservação de 53 avaliações/4.150 WAVs; notas/marcadores e exportação; filtros/associação; áudio exclusivo/sequencial; importação/validação; conversão/clonagem pareadas; reinicialização/recuperação; offline local.',
      '- FAIL preservado: binário Rust nativo anterior aborta; tentativas de compilação/RAM históricas antes das correções; uma suíte lançada durante o navegador teve 5 rejeições da trava, seguida de execução serial. Tentativas UI identificaram condições de espera do teste, corrigidas sem editar avaliações reais. Logs e histórico R1 permanecem.',
      '- SKIP justificado: não repetir as baterias/áudios/exports anteriores válidos; nenhuma integração/push/deploy/PR/Actions; não usar vozes desconhecidas de terceiros.',
      '- BLOCKED/condicional: checkpoints F5 inacessíveis, RVC sem modelo autorizado, variantes adicionais maiores que o disco. Guardas continuam podendo bloquear treino/download; nenhuma execução bloqueada é apresentada como qualidade homologada.',
      '', '## 12. Arquivos relevantes','',
      'Código: src/voice_lab/{evaluations,recordings,anomalies,pronunciation,reporting,training,transcription,design}.py; api/runtime/worker/registry; studio/index.html e r1.js. Validação: tests/test_r1.py, scripts/ui_r1_check.py, preservation_audit.py, cloning_r1.py, offline_cloning_r1.py, asr_r1.py. Matrizes: COMPARISON.md, CANDIDATES.md, comparison-matrix.json/CSV, candidate-matrix.json. Corpus e arquivos de voz ficam nas áreas locais ignoradas.',
      '', '## 13. Commits e Git','',
      'Entregas em commits locais coerentes, sem push. Estado inicial preservado em `.private/jvl01r1-initial`. O arquivo local `reports/final-git-state.json` registra HEAD, branch, log e árvore finais após os commits, sem autorreferência do commit. Não inclui dados privados de homologação.',
      '', '## 14. Iniciar e utilizar','',
      '```bash','cd \$PROJECT_ROOT','rtk proxy .venv/bin/python scripts/studio.py start','rtk proxy xdg-open http://127.0.0.1:8765',
      "rtk proxy .venv/bin/voice-lab synthesize 'Às suas ordens, senhor.' --model piper-cadu --threads 6",
      "rtk proxy .venv/bin/voice-lab synthesize 'Python e PostgreSQL no JARVIS.' --model piper-cadu --pronunciation-mode normalized",
      'rtk proxy .venv/bin/voice-lab convert outputs/ID.wav --reference references/REF.wav',
      'rtk proxy .venv/bin/python scripts/preservation_audit.py','rtk proxy .venv/bin/python scripts/studio.py stop','```',
      'Voice Design requer preparar novamente os pesos retirados, conforme README. Substitua IDs pelos arquivos reais exibidos no Studio. A importação autorizada e demais comandos estão no README; API local em /docs. Descarregue o motor da interface antes de usar CLI separado.',
      '', '## 15. Roteiro de homologação','',
      'docs/HUMAN_VALIDATION.md: comparar por frase; escutar referência/base/conversão; avaliar duas referências no mesmo texto; anotar ruído/robô/pronúncia/repetição/entonação; comparar dicionário original/normalizado; escutar textos longos e novos; verificar sessão contínua; escolher finalistas sem apagar defeitos; exportar e aprovar explicitamente voz/direitos.',
      '', '## 16. Recomendação futura','',
      'Cadu Piper FP32 CPU com 6 threads é baseline de eficiência medido: RTF 0,0335, p95 do bloco 0,201 s, pico~427MiB, n150. Para identidade personalizada, comparar Piper/Kokoro+OpenVoice, Chatterbox e XTTS com referência própria autorizada. Escolher a base pelo ranking humano com N/cobertura, sem converter throughput em qualidade. Voice Design oferece alternativa fictícia sem referência. Fish/XTTS/Qwen cloning continuam candidatos de lote, condicionais a licenças e custo real.',
      'A próxima missão de integração deve começar somente após escolha/homologação do titular e revisão das licenças; corrigir/validar o caminho nativo do JARVIS em escopo próprio, implementar contrato de lifecycle/fallback local e medir latência percebida na aplicação real. Nenhuma dessas mudanças foi aplicada ao repositório principal nesta missão.','']
    (ROOT/'reports/FINAL_REPORT_R1.md').write_text('\n'.join(lines))
    (ROOT/'reports/FINAL_REPORT.md').write_text('# JVL-01 / R1\n\nRelatório vigente: [FINAL_REPORT_R1.md](FINAL_REPORT_R1.md). A R1 preserva as evidências anteriores e atualiza a homologação iniciada.\n')
    print(public['status'],human['scored'],len(models))
if __name__=='__main__':main()
