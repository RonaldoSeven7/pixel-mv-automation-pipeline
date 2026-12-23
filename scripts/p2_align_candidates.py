"""Compare user-provided score transcription with local singing ASR, using indices."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-alignment'
def sections():
 out={};key=None
 for line in (A/'lyrics.txt').read_text('utf-8').splitlines():
  if line.startswith('[') and line.endswith(']'):key=line[1:-1];out[key]=[]
  elif key and line and not line.startswith('#'):out[key].append(line.split('\t'))
 return out
def chinese(x):return ''.join(re.findall(r'[\u4e00-\u9fff]',x))
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
s=sections();lines=[{'id':x[0],'text':x[1]} for x in s['LINES']]
expected=[]
for line in lines:
 for i,ch in enumerate(line['text']):expected.append({'line_id':line['id'],'char_index':i,'char':ch})
observed=[]
for index,start,end,prob,text in s['ASR_RAW_WORDS']:
 chars=chinese(text)
 for j,ch in enumerate(chars):
  observed.append({'char':ch,'word_index':int(index),'start':float(start)+(float(end)-float(start))*j/len(chars),'end':float(start)+(float(end)-float(start))*(j+1)/len(chars),'probability':float(prob),'subword_index':j,'interpolated_within_word':len(chars)>1})
# Full edit-distance backtrace preserves chronology through repeated verses.
n,m=len(expected),len(observed);dp=[[0]*(m+1) for _ in range(n+1)]
for i in range(n+1):dp[i][0]=i
for j in range(m+1):dp[0][j]=j
for i in range(1,n+1):
 for j in range(1,m+1):dp[i][j]=min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(expected[i-1]['char']!=observed[j-1]['char']))
i,j=n,m;ops=[]
while i or j:
 if i and j and dp[i][j]==dp[i-1][j-1]+(expected[i-1]['char']!=observed[j-1]['char']):ops.append(('equal' if expected[i-1]['char']==observed[j-1]['char'] else 'replace',i-1,j-1));i-=1;j-=1
 elif i and dp[i][j]==dp[i-1][j]+1:ops.append(('missing_in_asr',i-1,None));i-=1
 else:ops.append(('extra_in_asr',None,j-1));j-=1
ops.reverse();events=[];differences=[]
for op,i,j in ops:
 record={'operation':op,'score_global_index':i,'asr_global_index':j}
 if i is not None:
  e=expected[i];record.update(line_id=e['line_id'],char_index=e['char_index'])
  entry={'line_id':e['line_id'],'char_index':e['char_index'],'asr_operation':op,'asr_global_index':j,'timing_status':'unreviewed_candidate'}
  if j is not None:entry.update({k:v for k,v in observed[j].items() if k!='char'})
  events.append(entry)
 if op!='equal':differences.append(record)
summary=[]
for line in lines:
 es=[x for x in events if x['line_id']==line['id']];timed=[x for x in es if 'start'in x]
 summary.append({'line_id':line['id'],'characters':len(line['text']),'equal_chars':sum(x['asr_operation']=='equal' for x in es),'different_chars':sum(x['asr_operation']!='equal' for x in es),'first_asr_s':min(x['start'] for x in timed) if timed else None,'last_asr_s':max(x['end'] for x in timed) if timed else None,'zero_or_negative_duration':sum(x.get('end',0)<=x.get('start',0) for x in timed),'low_probability_count':sum(x.get('probability',0)<.65 for x in timed)})
fresh(O/'text-comparison.json',{'status':'not_approved','method':'Levenshtein global monotonic character alignment; substitution/deletion/insertion cost=1; punctuation removed. Text is only in lyrics.txt, metadata references indices.','score_chars':n,'asr_chars':m,'edit_distance':dp[n][m],'differences':differences,'line_summary':summary,'char_candidates':events,'limits':['This is text matching, not acoustic forced alignment.','Multi-character ASR word intervals are uniformly subdivided and explicitly marked.','Substituted or missing characters require review; score notes must be checked separately.']})
print(json.dumps(summary,ensure_ascii=False))
