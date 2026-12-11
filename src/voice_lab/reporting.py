"""Private human evidence exports, with sample counts and explicit coverage."""
import collections,csv,io,json,statistics
from .paths import ROOT,atomic_json,read_json
from .recordings import listing,phrases
from .evaluations import load

def consolidate():
    rows=listing();ratings=load();groups=collections.defaultdict(list)
    for row in rows:
        score=ratings.get(row['id'],{}).get('score')
        key=(row['model_id'],row.get('voice',''),row.get('backend',''),row.get('precision',''),row.get('preset','original'),row.get('variant',''),row.get('reference') or '')
        groups[key].append((row,score))
    stats=[]
    for key,data in groups.items():
        scored=[(r,s) for r,s in data if s is not None];covered={r['phrase_id'] for r,s in scored if r.get('corpus_index')};scores=[s for r,s in scored]
        stats.append({'model_id':key[0],'voice':key[1],'backend':key[2],'precision':key[3],'preset':key[4],'variant':key[5],'reference':key[6],
                      'quality_ready':all(r.get('quality_ready',True) for r,s in data),'recordings':len(data),'assessed':len(scores),'mean':statistics.mean(scores) if scores else None,
                      'distribution':dict(collections.Counter(scores)),'rated_corpus_phrases':len(covered),'corpus_total':len(phrases()),
                      'coverage':len(covered)/max(1,len(phrases())),'anomalous':sum(bool(r['anomalies']) for r,s in data),
                      'median_rtf':statistics.median([r['rtf'] for r,s in data if isinstance(r.get('rtf'),(int,float))]) if any(isinstance(r.get('rtf'),(int,float)) for r,s in data) else None})
    ranking=sorted([g for g in stats if g['assessed']],key=lambda g:(-g['mean'],-g['assessed']))
    clones=[g for g in ranking if g['reference'] or g['model_id']=='openvoice-v2']
    efficient=sorted([g for g in stats if g['median_rtf'] is not None and g['assessed'] and g['quality_ready']],key=lambda g:g['median_rtf'])
    balance=sorted([g for g in ranking if g['median_rtf'] is not None and g['median_rtf']<1 and g['quality_ready']],key=lambda g:(-g['mean'],-g['rated_corpus_phrases'],g['median_rtf']))
    technical=sorted(read_json(ROOT/'reports/comparison-matrix.json',[]),key=lambda r:r['rtf_median'])
    return {'recordings':len(rows),'scored':sum('score' in v for v in ratings.values()),'notes':sum(bool(v.get('notes')) for v in ratings.values()),
            'groups':stats,'rankings':{'perceived_quality':ranking,'efficiency':technical,'efficiency_of_assessed_samples':efficient,'cloning_conversion':clones,
            'daily_balance_provisional':balance,'custom_evolution':[{'strategy':'Piper exportable training','status':'pipeline and smoke exported; no quality homologation'},{'strategy':'OpenVoice reference conversion','status':'local functional; human identity comparison pending'}]},
            'caveat':'Groups include voice/backend/precision/preset/variant/reference. Unequal coverage and small N do not establish a universal winner. Pending scores remain absent. Overall human homologation remains open.'}

def export(format='json'):
    if format not in ['json','csv']:raise ValueError('Use json or csv')
    ratings=load();data=[]
    for r in listing():
        a=ratings.get(r['id'],{})
        data.append({**{k:r.get(k) for k in ['id','path','phrase_id','corpus_index','original_text','engine_text','model_id','voice','backend','precision','preset','variant','reference','synthesis_type','timestamp','duration_seconds','rtf','first_audio_seconds','worker_peak_rss_mb']},
                     'score':a.get('score'),'notes':a.get('notes',''),'markers':a.get('markers',[]),'favorite':a.get('favorite',False),'finalist':a.get('finalist',False),'anomalies':r['anomalies']})
    if format=='json':return json.dumps({'samples':data,'summary':consolidate()},ensure_ascii=False,indent=2)
    buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=list(data[0]) if data else ['id']);writer.writeheader()
    for r in data:
        r={k:json.dumps(v,ensure_ascii=False) if isinstance(v,list) else v for k,v in r.items()}
        # Spreadsheet-safe text, preserving literal human text in the JSON export.
        writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in r.items()})
    return buf.getvalue()
