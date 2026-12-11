"""Verify initial R1 assessments and every original audio, without modifying them."""
import hashlib
from voice_lab.paths import ROOT,read_json,atomic_json
def main():
    backup=ROOT/'.private/jvl01r1-initial';old=read_json(backup/'ratings.json');new=read_json(ROOT/'reports/ratings.json',{})
    changed=[rid for rid,v in old.items() if new.get(rid)!=v]
    # Later explicit user edits are separately attributable from private snapshots.
    audio=read_json(backup/'audio-manifest.json');bad=[]
    for r in audio:
        p=ROOT/r['path']
        if not p.is_file() or p.stat().st_size!=r['size'] or hashlib.file_digest(p.open('rb'),'sha256').hexdigest()!=r['sha256']:bad.append(r['path'])
    report={'initial_assessments':len(old),'current_assessments':sum('score'in x for x in new.values()),'initial_values_unchanged':not changed,
            'changed_ids':changed,'initial_audio_files':len(audio),'audio_hashes_preserved':not bad,'audio_failures':bad,
            'private_backup':'.private/jvl01r1-initial','status':'PASS' if not changed and not bad else 'REVIEW_USER_EDITS_OR_FAIL'}
    atomic_json(ROOT/'reports/preservation-audit.json',report);print({k:v for k,v in report.items() if k not in ['changed_ids','audio_failures']})
    return report
if __name__=='__main__':main()
