"""Manual score syllable grid + bounded acoustic corrections, all provisional."""
from pathlib import Path
import json, re, math
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-alignment'
def save(p,x):
 with p.open('w',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
def clock(bar,beat):return 5.30+(bar-1)*3.6364+(beat-1)*.9091
def seq(bar,beats,durs):return [(bar,b,d) for b,d in zip(beats,durs)]
M={
 'L01':seq(2,[1,1.25,2,2.5,3,3.5,4,4.5],[.25,.75,.5,.5,.5,.5,.5,.5])+seq(3,[1,2,2.5],[1,.5,1]),
 'L02':seq(4,[1,1.5,2.5,2.75,3,3.5],[.5,.5,.25,.25,.5,.5]),
 'L03':seq(4,[4.5,4.75],[.25,.25])+seq(5,[1,2,2.25,2.75,3],[1,.25,.5,.25,1]),
 'L04':seq(6,[1.5,2,2.5,2.75,4,4.25],[.5,.5,.25,.75,.25,.75])+seq(7,[1,1.5,2,2.25,2.75,3.25,3.5,4.5],[.5,.5,.25,.5,.5,.25,1,.5]),
 'L05':seq(8,[1,1.5,2.5,2.75,3,3.5,4.5,4.75],[.5,.5,.25,.25,.5,.5,.25,.25])+seq(9,[1,2,2.5],[1,.5,2]),
 'L06':seq(10,[3,3.5,4,4.5],[.5]*4)+seq(11,[1,1.5,2,2.5,3,4,4.5],[.5,.5,.5,.5,1,.5,1.5]),
 'L07':seq(12,[3,3.5,4.75],[.5,.5,.75])+seq(13,[1.5,2.5,2.75,3,4,4.5,4.75],[.5,.25,.25,1,.5,.25,.5])+seq(14,[1.25],[.75]),
 'L08':seq(14,[3.5,4,4.5,4.75],[.5,.5,.25,.75]),
 'L09':seq(15,[2,2.25,3,3.5,3.75,4.25,4.5],[.25,.75,.5,.25,.5,.25,.75])+seq(16,[1.25,1.5,2.5],[.25,1,.5]),
 'L10':seq(16,[3,3.5,4.5,4.75],[.5,.5,.25,.25])+seq(17,[1,1.5,2.5,2.75,3,4],[.5,.5,.25,.25,1,1])+seq(18,[1],[1.5]),
 'L11':seq(18,[3.5,4,4.5,4.75],[.5,.5,.25,.75]),
 'L12':seq(19,[3.5,3.75,4,4.25,4.75],[.25,.25,.25,.5,.5])+seq(20,[1.25,1.75,2,2.5],[.5,.25,.5,.5]),
 'L13':seq(20,[3,3.5,4.5,4.75],[.5,.5,.25,.25])+seq(21,[1,1.5,2.5,2.75,3,4],[.5,.5,.25,.25,1,1])+seq(22,[1],[1]),
 'L14':seq(22,[3,3.5,4,4.5],[.5]*4)+seq(23,[1,1.5,2,2.5,3,4,4.5],[.5,.5,.5,.5,1,.5,1.75]),
 'L15':seq(24,[3,3.5,4,4.5],[.5]*4)+seq(25,[1,1.5,2,2.5,3,4],[.5,.5,.5,.5,1,1])+seq(26,[1],[1.5]),
}
for src,dst in [('L06','L16'),('L08','L18'),('L09','L19'),('L11','L21'),('L12','L22')]:M[dst]=[(b+20,p,d) for b,p,d in M[src]]
M['L17']=seq(32,[3,3.5,4.5,4.75],[.5,.5,.25,.25])+seq(33,[1,1.5,2.5,2.75,3,4,4.5,4.75],[.5,.5,.25,.25,1,.5,.25,.25])+seq(34,[1],[1])
M['L20']=[(b+20,p,d) for b,p,d in M['L10'][:9]]+seq(37,[4,4.5],[.5,2])
M['L23']=[(b+20,p,d) for b,p,d in M['L13'][:9]]+seq(41,[4],[2])+seq(42,[2],[1])
M['L24']=seq(43,[1,1.5,2,2.5,3,3.5,4,4.5],[.5]*8)+seq(44,[1,2,2.5],[1,.5,1.75])
M['L25']=seq(45,[1,1.5,2,2.5,3,3.5,4,4.5],[.5]*8)+seq(46,[1,2,3],[1,1,1.5])
override_path=A/'p2-alignment/review-overrides.json'
overrides=json.loads(override_path.read_text('utf-8'))['lines'] if override_path.exists() else {}
for lid,override in overrides.items():M[lid]=[tuple(x) for x in override['grid']]
text=(A/'lyrics.txt').read_text('utf-8');line_section=text.split('[LINES]')[1].split('[SCORE_EVENTS]')[0];lines={l.split('\t')[0]:l.split('\t')[1] for l in line_section.splitlines() if l.startswith('L')}
if '[USER_PROPOSED_LINES]' in text:raise RuntimeError('User review present; reconcile it before rebuilding')
aligned=json.loads((O/'acoustic-candidates.json').read_text('utf-8'));AC={(x['line_id'],c['char_index']):c for x in aligned['lines'] for c in x['chars']}
events=[];summary=[]
for lid,lyric in lines.items():
 assert len(lyric)==len(M[lid]),(lid,len(lyric),len(M[lid]))
 row=[]
 for ci,(bar,beat,duration) in enumerate(M[lid]):
  base=clock(bar,beat);base_end=base+duration*.9091;ac=AC[(lid,ci)];flags=[];delta=ac['start']-base
  accepted=abs(delta)<=.25 and ac['probability']>=.35 and not ac['subdivided_word']
  start=ac['start'] if accepted else base
  end=ac['end'] if accepted and abs(ac['end']-base_end)<=.3 else base_end
  if not accepted:flags.append('score_time_retained_acoustic_not_reliable')
  if abs(delta)>.25:flags.append('acoustic_score_onset_disagreement')
  if ac['probability']<.35:flags.append('low_alignment_token_probability')
  if ac['subdivided_word']:flags.append('acoustic_word_was_subdivided')
  e={'line_id':lid,'char_index':ci,'bar':bar,'beat':beat,'duration_beats':duration,'score_start':round(base,5),'score_end':round(base_end,5),'acoustic_start':ac['start'],'acoustic_end':ac['end'],'acoustic_probability':ac['probability'],'acoustic_delta_s':round(delta,5),'start':round(start,5),'end':round(end,5),'time_source':'bounded_acoustic_correction' if accepted else 'score_formula','review_flags':flags,'approved':False};row.append(e)
 for j,e in enumerate(row):
  if j+1<len(row):e['end']=round(min(e['end'],row[j+1]['start']),5)
  if e['end']<=e['start']:
   e.update(start=e['score_start'],end=e['score_end'],time_source='score_formula');e['review_flags'].append('nonpositive_interval_fell_back_to_score')
 if lid in overrides:row=overrides[lid]['events']
 events+=row
 summary.append({'line_id':lid,'characters':len(lyric),'score_start':row[0]['score_start'],'score_end':row[-1]['score_end'],'candidate_vocal_start':row[0]['start'],'candidate_vocal_end':row[-1]['end'],'display_start':round(max(0,row[0]['start']-.15),3),'display_end':round(row[-1]['end']+.3,3),'acoustic_corrections':sum(x['time_source']=='bounded_acoustic_correction' for x in row),'flagged_chars':sum(bool(x['review_flags']) for x in row),'approved':False})
# Resolve adjacent syllable releases before fitting display windows. Do not
# truncate a sung syllable merely to preserve a subtitle's early appearance.
for current,next_line in zip(summary,summary[1:]):
 if current['candidate_vocal_end']>next_line['candidate_vocal_start']:
  last=next(e for e in reversed(events) if e['line_id']==current['line_id'])
  last['end']=next_line['candidate_vocal_start'];last['review_flags'].append('cross_line_release_trim_candidate')
  assert last['end']>last['start'];current['candidate_vocal_end']=last['end'];current['display_end']=round(last['end']+.3,3)
# Caption windows stay separate and out of instrumentals / nonlexical outro.
for i,s in enumerate(summary):
 if i+1<len(summary) and s['display_end']>summary[i+1]['display_start']:
  nxt=summary[i+1];boundary=(s['candidate_vocal_end']+nxt['candidate_vocal_start'])/2
  s['display_end']=round(max(s['candidate_vocal_end'],min(s['display_end'],boundary)),3)
  nxt['display_start']=round(min(nxt['candidate_vocal_start'],max(nxt['display_start'],boundary)),3)
 if s['line_id']=='L01':s['display_start']=round(max(s['display_start'],clock(2,1)),3)
 if s['line_id']=='L16':s['display_start']=round(max(s['display_start'],clock(30,3)),3)
 if s['line_id']=='L15':s['display_end']=min(s['display_end'],clock(27,1))
 if s['line_id']=='L25':s['display_end']=min(s['display_end'],clock(47,1))
 assert s['display_end']>s['display_start']
sections=[{'id':'intro','bars':[1,1],'start':0,'end':clock(2,1),'lexical_lyrics':False}, {'id':'verse1','bars':[2,9],'start':clock(2,1),'end':clock(10,3),'lines':['L01','L02','L03','L04','L05']}, {'id':'section2a','bars':[10,22],'start':clock(10,3),'end':clock(22,3),'lines':[f'L{i:02}' for i in range(6,14)]}, {'id':'chorus1','bars':[22,26],'start':clock(22,3),'end':clock(27,1),'lines':['L14','L15']}, {'id':'interlude','bars':[27,30],'start':clock(27,1),'end':clock(30,3),'lexical_lyrics':False}, {'id':'section2b','bars':[30,42],'start':clock(30,3),'end':clock(43,1),'lines':[f'L{i:02}' for i in range(16,24)]}, {'id':'chorus2','bars':[43,46],'start':clock(43,1),'end':clock(47,1),'lines':['L24','L25']}, {'id':'nonlexical_la','bars':[47,50],'start':clock(47,1),'end':clock(51,1),'lexical_lyrics':False}, {'id':'outro','bars':[51,54],'start':clock(51,1),'end':clock(55,1),'lexical_lyrics':False}, {'id':'decay','bars':[],'start':clock(55,1),'end':205.66204081632654,'lexical_lyrics':False}]
data={'status':'pending_GATE-L','text_source':'analysis/lyrics.txt LINES; char_index is 0-based Unicode Chinese character index','score_source':'lyrics_sheet.png, 14 rows: 13x4 bars + 2 bars','score_method':'Manually read note beams, ties/melisma and syllable placement. No uniform equal-character interpolation. Some dense sixteenth-note/tie readings remain review candidates.','clock_formula':'5.30+(bar-1)*3.6364+(beat-1)*0.9091','acoustic_rule':'Use supplied-text attention/DTW onset only if |delta|<=0.25s, token probability>=0.35 and not a subdivided multi-character word. Otherwise retain score; all values unapproved.','events':events,'lines':summary,'sections':sections,'limits':['No human listening certification.','Whisper alignment is conditioned on supplied text and cannot validate word choice.','Token probability is a model score, not calibrated timing confidence.','Score sustain ends and actual sung release can differ; GATE-L must review tails.']}
save(A/'word-timing.json',data)
score_text='[SCORE_EVENTS]\n# line_id char_index(0-based) bar beat duration_beats; manual reading, pending_GATE-L\n'+'\n'.join(f"{e['line_id']}\t{e['char_index']}\t{e['bar']}\t{e['beat']:g}\t{e['duration_beats']:g}" for e in events)+'\n\n'
text=text[:text.index('[SCORE_EVENTS]')]+score_text+text[text.index('[ASR_RAW_SEGMENTS]'):];(A/'lyrics.txt').write_text(text,'utf-8')
def ts(t):
 m=round(t*1000);return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
with (A/'lyrics.srt').open('w',encoding='utf-8') as f:
 for i,s in enumerate(summary,1):f.write(f"{i}\n{ts(s['display_start'])} --> {ts(s['display_end'])}\n{lines[s['line_id']]}\n\n")
save(O/'score-grid-checks.json',{'lines':len(lines),'chars':len(events),'unique_char_ids':len({(e['line_id'],e['char_index']) for e in events}),'all_beats_on_quarter_grid':all(abs(e['beat']*4-round(e['beat']*4))<1e-8 for e in events),'all_positive_durations':all(e['duration_beats']>0 and e['end']>e['start'] for e in events),'bounded_acoustic_corrections':sum(e['time_source']=='bounded_acoustic_correction' for e in events),'retained_score_chars':sum(e['time_source']=='score_formula' for e in events),'all_pending':all(not e['approved'] for e in events)})
print(json.dumps({'lines':len(summary),'chars':len(events),'corrected':sum(e['time_source']=='bounded_acoustic_correction' for e in events),'line_ranges':[{k:s[k] for k in ['line_id','score_start','score_end','display_start','display_end']} for s in summary]},ensure_ascii=False))
