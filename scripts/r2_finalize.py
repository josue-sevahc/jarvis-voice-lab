"""Reconcile saved evidence; never rerun inference, benchmarks or human scoring."""
import re
from voice_lab.paths import ROOT, atomic_json, read_json
from r1_progress import main as r1_progress


def main():
    ui = read_json(ROOT/'reports/r2-validation.json')
    influence = read_json(ROOT/'reports/r2-influence.json')
    preservation = read_json(ROOT/'reports/preservation-audit.json')
    prior = read_json(ROOT/'reports/r1-validation.json')
    regression = (ROOT/'reports/logs/r2-pytest.log').read_text()
    targeted = (ROOT/'reports/logs/r2-targeted-final.log').read_text()
    assert re.search(r'57 passed', regression) and re.search(r'40 passed', targeted)
    gates = {
        'autorização e formatos': bool(re.search(r'40 passed', targeted)),
        'importação MP3 e jornada real CPU offline': ui['status'] == 'PASS',
        'influência de duas referências em texto novo': influence['status'] == 'PASS' and influence['different_pcm'],
        'recuperação e avaliações pela interface': any('restart recovers' in c for c in ui['checks']),
        'regressão integrada e preservação': bool(re.search(r'57 passed', regression)) and preservation['status'] == 'PASS',
    }
    r1_progress()
    progress = read_json(ROOT/'reports/progress.json')
    passed = sum(gates.values()); total = len(gates)
    progress['mission'] = 'JVL-01R1 / JVL-01R2'
    progress['dimensions']['Correções e validação R2'] = {
        'passed': passed, 'total': total, 'percent': round(100*passed/total),
        'status': 'verificado' if passed == total else 'pendente',
        'criteria': [{'criterion': k, 'pass': v} for k, v in gates.items()]}
    progress['technical_criteria_passed'] += passed
    progress['technical_criteria_total'] += total
    progress['percent'] = round(100*progress['technical_criteria_passed']/progress['technical_criteria_total'])
    progress['closure'] = 'TECHNICALLY_COMPLETE' if progress['percent'] == 100 else 'PARTIALLY_COMPLETE'
    progress['basis'] += ' R2: cinco critérios adicionais com evidência; os candidatos opcionais bloqueados estão classificados no relatório e não contam como sucesso.'
    atomic_json(ROOT/'reports/progress.json', progress)
    status = {
        'mission': 'JVL-01R2 (complemento de R1)', 'status': progress['closure'],
        'requirements': {k: 'PASS' if v else 'FAIL' for k, v in gates.items()},
        'r1_reconciliation': {k: 'PASS' if prior.get(k) else 'PENDING' for k in ('comparison', 'assessment', 'cloning_ui', 'pronunciation', 'training_ui', 'export', 'restart', 'recovery', 'offline')},
        'root_cause': 'Undisclosed eight-character free-text minimum rejected Própria (six characters), despite correct multipart consent=true. The compound error conflated authorization documentation and consent.',
        'real_functional_engines': {'openvoice-v2': 'R2 new identical text, two MP3 references, controlled same baseline PCM; real CPU offline WAVs',
                                   'chatterbox-onnx-q4': 'R1 installed, real conditioned WAVs, paired references and offline proof retained',
                                   'xtts-v2-cpu': 'R1 installed, real dynamic browser cloning and paired reference WAVs retained'},
        'tests': {'integrated': {'passed': 57, 'log': 'reports/logs/r2-pytest.log'},
                  'latest_targeted': {'passed': 40, 'log': 'reports/logs/r2-targeted-final.log'},
                  'browser': ui['status'], 'browser_checks': len(ui['checks']), 'audio_formats': 24,
                  'controlled_reference_preferences': sum(r['selected_reference_preferred'] for r in influence['rows']),
                  'new_real_audio_files': sum(len(r['rows']) for r in ui['runs'])+1,
                  'preservation': preservation['status'], 'assessments': preservation['initial_assessments'], 'original_wavs': preservation['initial_audio_files']},
        'pending': ['Homologação auditiva e aprovação final pelo titular', 'Treinamento de identidade com corpus próprio suficiente e avaliação de qualidade; smoke não é voz pronta'],
        'blocked_optional': ['F5 PT-BR: checkpoint inacessível', 'RVC: falta modelo de identidade autorizado', 'Chatterbox PT-BR V3 / Fish S2-Pro: armazenamento insuficiente', 'Novas gerações Fish1.5 / Qwen VoiceDesign: pesos retirados, restauração não necessária para o fluxo entregue'],
        'fail_preserved': ['Binário Rust nativo preexistente aborta; projeto principal não modificado'],
        'human_homologated': False,
        'evidence': ['reports/r2-validation.json', 'reports/r2-influence.json', 'reports/preservation-audit.json', 'reports/FINAL_REPORT_R1.md', 'reports/FINAL_REPORT_R2.md'],
    }
    atomic_json(ROOT/'reports/r2-final-status.json', status)
    print(status['status'], progress['technical_criteria_passed'], '/', progress['technical_criteria_total'])


if __name__ == '__main__': main()
