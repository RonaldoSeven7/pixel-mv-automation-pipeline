"""Apply only authorized L07 text and L07/L17 timing corrections; preserve review."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,copy,re
from p2_timing_constraints import jointly_select
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-review/q03-r2'
def read(p):return json.loads(p.read_text('utf-8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def parse(s):
 out={};key=None
 for l in s.splitlines():
  if l.startswith('[') and l.endswith(']'):key=l[1:-1];out[key]=[]
  elif key and l and not l.startswith('#'):out[key].append(l.split('\t'))
 return out
def clock(bar,beat):return 5.3+(bar-1)*3.6364+(beat-1)*.9091
def stamp(t):
 m=round(t*1000);return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
txt_path=A/'lyrics.txt';original=txt_path.read_bytes();snapshot=read(O/'input-snapshot.json');assert sha(original)==snapshot['lyrics_sha256'],'Concurrent saved edit: stop and reconcile'
src=original.decode('utf-8').replace('\r\n','\n');parts=parse(src);canon={x[0]:x[1] for x in parts['LINES']};proposed={x[0]:x[2] for x in parts['USER_PROPOSED_LINES']};assert len(canon['L07'])==11 and len(proposed['L07'])==13
timeline=read(A/'word-timing.json');before=copy.deepcopy(timeline);raw=read(O/'acoustic-candidates.json');acoustic={x['line_id']:x['chars'] for x in raw['lines']}
# L07's added syllables are reconstructed from its own audio, using the first
# pass's existing melody clock. The first-pass pickups differ from L17.
l07=[(12,3,.5),(12,3.5,.5),(12,4,.5),(12,4.5,.5),(13,1,.5),(13,1.5,.5),(13,2.5,.25),(13,2.75,.25),(13,3,1),(13,4,.5),(13,4.5,.25),(13,4.75,.5),(14,1.25,.75)]
replacement={};logs=[]
for lid in ['L07','L17']:
 old=[e for e in before['events'] if e['line_id']==lid]
 grid=l07 if lid=='L07' else [(e['bar'],e['beat'],e['duration_beats']) for e in old]
 base=[clock(b,p) for b,p,d in grid];accepted,rejected=jointly_select(base,acoustic[lid]);row=[]
 for i,((bar,beat,duration),ac,ok) in enumerate(zip(grid,acoustic[lid],accepted)):
  b=base[i];be=b+duration*.9091;flags=[]
  if not ok:flags.append('base_grid_retained_after_review')
  if any(i in r['rejected_acoustic_indices'] for r in rejected):flags.append('neighbour_interval_collapse_rejected')
  if lid=='L07':flags.append('user_text_first_pass_reconstruction_pending_listening')
  e={'line_id':lid,'char_index':i,'bar':bar,'beat':beat,'duration_beats':duration,'score_start':round(b,5),'score_end':round(be,5),'acoustic_start':ac['start'],'acoustic_end':ac['end'],'acoustic_probability':ac['probability'],'acoustic_delta_s':round(ac['start']-b,5),'start':round(ac['start'] if ok else b,5),'end':round(ac['end'] if ok and abs(ac['end']-be)<=.3 else be,5),'time_source':'bounded_acoustic_correction' if ok else 'score_formula','review_flags':flags,'approved':False,'grid_position_origin':'first_pass_audio_reconstruction_for_user_text' if lid=='L07' else 'original_second_pass_score','revision':'q03-r2'};row.append(e)
 for i,e in enumerate(row[:-1]):e['end']=min(e['end'],row[i+1]['start'])
 assert all(e['end']>e['start'] for e in row)
 replacement[lid]=row;logs.append({'line_id':lid,'characters':len(row),'acoustic_corrections':sum(accepted),'joint_rejections':rejected,'first_pass_only':lid=='L07'})
timeline['events']=[e for s in before['lines'] for e in replacement.get(s['line_id'],[x for x in before['events'] if x['line_id']==s['line_id']])]
for s in timeline['lines']:
 if s['line_id'] in replacement:
  row=replacement[s['line_id']];s.update(characters=len(row),score_start=row[0]['score_start'],score_end=row[-1]['score_end'],candidate_vocal_start=row[0]['start'],candidate_vocal_end=row[-1]['end'],acoustic_corrections=sum(e['time_source']=='bounded_acoustic_correction' for e in row),flagged_chars=sum(bool(e['review_flags']) for e in row),approved=False,revision='q03-r2')
timeline['revision']='q03-r2';timeline['adjacency_rule']='For revised L07/L17 jointly accept onsets only when adjacent gaps remain >= max(0.10s, 0.65*working-grid gap); reject conflicting acoustic proposals and re-evaluate. Threshold is a conservative review safeguard, not proof of sung timing.'
timeline['limits'].append('L07 now follows user-corrected 13-character text; its two added syllable grid positions are first-recording audio reconstructions, not literal original-score syllable labels.')
canon['L07']=proposed['L07'];newlines='[LINES]\n'+'\n'.join(f'{lid}\t{text}' for lid,text in canon.items())+'\n\n'
start=src.index('[LINES]');end=src.index('[SCORE_EVENTS]');src=src[:start]+newlines+src[end:]
score='[SCORE_EVENTS]\n# line_id char_index(0-based) bar beat duration_beats; q03-r2 pending_GATE-L\n'+'\n'.join(f"{e['line_id']}\t{e['char_index']}\t{e['bar']}\t{e['beat']:g}\t{e['duration_beats']:g}" for e in timeline['events'])+'\n\n'
start=src.index('[SCORE_EVENTS]');end=src.index('[ASR_RAW_SEGMENTS]');src=src[:start]+score+src[end:]
# Keep every saved proposal/note, but the two revised timing rows need re-listening.
pending=[]
for line in parts['USER_PROPOSED_LINES']:
 if line[0] in replacement:line[1]='0'
 pending.append(line)
review='[USER_PROPOSED_LINES]\n# line_id checked proposed_text; saved edits retained; L07/L17 timing revised\n'+'\n'.join('\t'.join(x) for x in pending)+'\n\n'
start=src.index('[USER_PROPOSED_LINES]');end=src.index('[USER_REVIEW_NOTES]');src=src[:start]+review+src[end:]
src+='\n[PRIOR_LINE_TEXT_R1]\n# Historical canonical text kept only in lyrics.txt; not active captions\nL07\t'+parts['LINES'][6][1]+'\n'
assert sha(txt_path.read_bytes())==snapshot['lyrics_sha256']
txt_path.write_text(src,'utf-8');write(A/'word-timing.json',timeline)
# Only the L07 caption text changes; all 25 display windows are preserved.
with (A/'lyrics.srt').open('w',encoding='utf-8') as f:
 for i,s in enumerate(timeline['lines'],1):f.write(f"{i}\n{stamp(s['display_start'])} --> {stamp(s['display_end'])}\n{canon[s['line_id']]}\n\n")
meta=read(A/'p2-review/user-review.json');meta.update(lyrics_sha256=sha(txt_path.read_bytes()),checked_lines=[x[0] for x in pending if x[1]=='1'],changed_lines=[],original_user_changed_lines=meta.get('changed_lines',[]),incorporated_text_lines=['L07'],timing_revised_lines=['L07','L17'],requires_relisten=['L07','L17'],gate_approved=False,last_agent_revision='q03-r2');write(A/'p2-review/user-review.json',meta)
summary=read(A/'song-analysis.json');summary['lyrics'].update(characters=239,revision='q03-r2',requires_relisten=['L07','L17']);write(A/'song-analysis.json',summary)
overrides={'revision':'q03-r2','lines':{lid:{'characters':len(row),'grid':[[e['bar'],e['beat'],e['duration_beats']] for e in row],'events':row,'basis':row[0]['grid_position_origin']} for lid,row in replacement.items()},'all_unapproved':True};write(A/'p2-alignment/review-overrides.json',overrides)
ac=read(A/'p2-alignment/acoustic-candidates.json');ac['lines']=[({'line_id':l['line_id'],'crop':next(x['crop'] for x in raw['lines'] if x['line_id']==l['line_id']),'expected_chars':13,'aligned_chars':13,'chars':acoustic[l['line_id']],'zero_durations':0,'low_token_probability':sum(c['probability']<.3 for c in acoustic[l['line_id']]),'revision':'q03-r2'} if l['line_id'] in replacement else l) for l in ac['lines']];write(A/'p2-alignment/acoustic-candidates.json',ac)
bargrid=read(A/'p2-alignment/bar-grid.json')
for bar in bargrid['bars']:bar['syllables_starting_here']=[{k:e[k] for k in ['line_id','char_index','beat','duration_beats']} for e in timeline['events'] if e['bar']==bar['bar']]
bargrid['revision']='q03-r2';write(A/'p2-alignment/bar-grid.json',bargrid)
check=read(A/'p2-alignment/score-grid-checks.json');check.update(chars=239,unique_char_ids=239,bounded_acoustic_corrections=sum(e['time_source']=='bounded_acoustic_correction' for e in timeline['events']),retained_score_chars=sum(e['time_source']=='score_formula' for e in timeline['events']),revision='q03-r2');write(A/'p2-alignment/score-grid-checks.json',check)
fresh(O/'correction-report.json',{'revision':'q03-r2','source_review_sha256':snapshot['lyrics_sha256'],'lyrics_sha256_after':sha(txt_path.read_bytes()),'affected_lines':['L07','L17'],'other23_lines_unchanged':all([e for e in before['events'] if e['line_id']==s['line_id']]==[e for e in timeline['events'] if e['line_id']==s['line_id']] for s in before['lines'] if s['line_id'] not in replacement),'display_windows_unchanged':all((b['display_start'],b['display_end'])==(a['display_start'],a['display_end']) for a,b in zip(before['lines'],timeline['lines'])),'line_reports':logs,'all_gate_approvals_unchanged_false':True})
print(json.dumps({'characters':len(timeline['events']),'corrected':check['bounded_acoustic_corrections'],'line_reports':logs},ensure_ascii=False))
