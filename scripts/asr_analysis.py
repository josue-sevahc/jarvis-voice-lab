"""Align persisted ASR transcripts; no second inference or language-quality claim."""
from collections import Counter
from voice_lab.paths import ROOT,read_json,atomic_json
from evaluate_asr import norm,score
TERMS=['API','CPU','RAM','GPU','JSON','Python','TypeScript','Git','Docker','JARVIS','OpenJarvis','Ominara']
def alignment(a,b):
 dp=[[0]*(len(b)+1) for _ in range(len(a)+1)]
 for i in range(len(a)+1):dp[i][0]=i
 for j in range(len(b)+1):dp[0][j]=j
 for i in range(1,len(a)+1):
  for j in range(1,len(b)+1):dp[i][j]=min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(a[i-1]!=b[j-1]))
 i,j=len(a),len(b);deleted=[];inserted=[];subs=[]
 while i or j:
  if i and j and dp[i][j]==dp[i-1][j-1]+(a[i-1]!=b[j-1]):
   if a[i-1]!=b[j-1]:subs.append({'expected':a[i-1],'asr':b[j-1]})
   i-=1;j-=1
  elif i and dp[i][j]==dp[i-1][j]+1:deleted.append(a[i-1]);i-=1
  else:inserted.append(b[j-1]);j-=1
 return {'substitutions':list(reversed(subs)),'omissions':list(reversed(deleted)),'insertions':list(reversed(inserted))}
rows=read_json(ROOT/'reports/asr-rows.json',[]);analysis=[]
for r in rows:
 if 'transcript' not in r:continue
 a,b=norm(r['text']),norm(r['transcript']);ops=alignment(a,b);r.update(score(r['text'],r['transcript']))
 c=Counter(zip(b,b[1:]));expected=Counter(zip(a,a[1:]));repeated=[' '.join(k) for k,v in c.items() if v>1 and v>expected[k]]
 analysis.append({'path':r['path'],'model_id':r['model_id'],'voice':r.get('voice'),**ops,'repeated_bigrams':repeated,'number_tokens':[w for w in a if any(ch.isdigit() for ch in w)],'technical_terms_different_in_asr':[w for w in TERMS if w.lower() in a and w.lower() not in b],'language_validation':'ASR forced Portuguese; independent language correctness and naturalness require listening'})
atomic_json(ROOT/'reports/asr-error-analysis.json',{'scope':'Text alignment discrepancies, not definitive speech defects; digits not normalized and ASR may err','rows':analysis})
atomic_json(ROOT/'reports/asr-rows.json',rows)
summary=[]
for key in sorted({(r['model_id'],r.get('voice') or '') for r in rows if 'wer' in r}):
 rs=[r for r in rows if (r['model_id'],r.get('voice') or '')==key and 'wer' in r]
 summary.append({'model_id':key[0],'voice':key[1],'n':len(rs),'wer':sum(r['word_errors'] for r in rs)/max(1,sum(r['reference_words'] for r in rs)),'cer_mean':sum(r['cer'] for r in rs)/len(rs),'human_validated':False})
atomic_json(ROOT/'reports/asr-summary.json',summary);print('ASR analyzed',len(analysis),'audios')
