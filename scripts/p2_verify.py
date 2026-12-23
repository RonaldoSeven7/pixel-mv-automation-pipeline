"""Final P2 submission checks; never grant GATE-L or mutate protected inputs."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,hashlib,urllib.request,subprocess
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-review';OLD=R.with_name('泪桥_像素MV')
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
txt=(A/'lyrics.txt').read_text('utf-8');raw=txt.split('[LINES]')[1].split('[SCORE_EVENTS]')[0];lines={x.split('\t')[0]:x.split('\t')[1] for x in raw.splitlines() if x.startswith('L')};timeline=read(A/'word-timing.json');events=timeline['events'];summary=timeline['lines']
def seconds(s):
 a,b,c,d=map(int,re.split('[:,]',s));return 3600*a+60*b+c+d/1000
srt=[]
for block in re.split(r'\n\s*\n',(A/'lyrics.srt').read_text('utf-8').strip()):
 rows=block.splitlines();s,e=rows[1].split(' --> ');srt.append({'index':int(rows[0]),'start':seconds(s),'end':seconds(e),'text':''.join(rows[2:])})
grid=[]
for bar in range(1,55):
 start=5.3+(bar-1)*3.6364;end=start+3.6364
 grid.append({'bar':bar,'score_row':(bar-1)//4+1,'start':round(start,5),'end':round(end,5),'nonlexical_la':47<=bar<=50,'syllables_starting_here':[{'line_id':e['line_id'],'char_index':e['char_index'],'beat':e['beat'],'duration_beats':e['duration_beats']} for e in events if e['bar']==bar]})
fresh(A/'p2-alignment/bar-grid.json',{'status':'pending_GATE-L','text_is_in':'analysis/lyrics.txt only','bars':grid,'limits':'Lexical syllable grid, not full pitch-note MIDI transcription. Melisma notes linked to same syllable are represented by total duration.'})
state=read(R/'docs/stage-state.json');state.update(current_stage='P2',p2_status='submitted_waiting_GATE-L',next_stage='Wait for explicit user GATE-L confirmation; read saved edits before incorporation; do not begin P3 yet');state['gates']['GATE-L']={'status':'submitted_waiting_user','approved':False,'review_url':'http://127.0.0.1:8775/'}
(R/'docs/stage-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n','utf-8')
fresh(R/'docs/p2-gate-l-submission.json',{'client_date':'2026-11-03','user_instruction':'继续 P2，到 GATE-L 停止','status':'submitted_waiting_user','scope':'Lyrics, score/voice time candidates only. No story/art/film approval.','line_count':25,'character_count':237,'question_count':7,'approved':False})
sources=[]
for old in read(A/'p0-old-audit/inputs-before.json')['files']:
 p=Path(old['path']);sources.append({'path':str(p),'sha256':sha(p),'matches_P0':sha(p)==old['sha256']})
old_before=read(A/'p0-old-audit/old-before.json')['files'];old_after=[{'path':p.relative_to(OLD).as_posix(),'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(OLD.rglob('*')) if p.is_file()]
fresh(O/'preservation.json',{'inputs':sources,'old_files':len(old_after),'old_project_unchanged':old_before==old_after})
page=json.load(urllib.request.urlopen('http://127.0.0.1:8775/data'));qa=read(O/'page-qa-r2.json');roundtrip=read(O/'save-roundtrip-test.json')
checks={
 '25_lines':len(lines)==25 and list(lines)==[f'L{i:02}' for i in range(1,26)],
 '237_chars':sum(len(t) for t in lines.values())==237 and len(events)==237,
 'unique_char_coverage':{(e['line_id'],e['char_index']) for e in events}=={(lid,i) for lid,t in lines.items() for i in range(len(t))},
 'all_positive_word_durations':all(e['end']>e['start'] for e in events),
 'score_quarter_beat_grid':all(1<=e['bar']<=46 and 1<=e['beat']<5 and abs(e['beat']*4-round(e['beat']*4))<1e-7 for e in events),
 'exact_score_formula':all(abs(e['score_start']-(5.3+(e['bar']-1)*3.6364+(e['beat']-1)*.9091))<1e-4 for e in events),
 'monotonic_char_onsets':all(events[i]['start']<=events[i+1]['start']+.001 for i in range(len(events)-1)),
 'srt_25_cues_same_text':len(srt)==25 and all(c['index']==i+1 and c['text']==lines[f'L{i+1:02}'] for i,c in enumerate(srt)),
 'srt_no_overlap':all(srt[i]['end']<=srt[i+1]['start']+.001 for i in range(24)),
 'captions_cover_candidates':all(c['start']<=min(e['start'] for e in events if e['line_id']==f'L{i+1:02}')+.001 and c['end']>=max(e['end'] for e in events if e['line_id']==f'L{i+1:02}')-.001 for i,c in enumerate(srt)),
 'no_captions_in_structural_wordless_intervals':all(not(c['start']<b-.001 and c['end']>a+.001) for a,b in [(0,8.9364),(99.8464,112.5738),(172.5744,205.662041)] for c in srt),
 'all_candidates_pending':all(not e['approved'] for e in events) and all(not s['approved'] for s in summary),
 'bounded_corrections_only':all(abs(e['acoustic_delta_s'])<=.25001 and e['acoustic_probability']>=.35 for e in events if e['time_source']=='bounded_acoustic_correction'),
 'repeat_extra_two_chars_preserved':len(lines['L17'])-len(lines['L07'])==2,
 '54_bars_14_rows':len(grid)==54 and grid[-1]['score_row']==14,
 'question_groups7':len(read(O/'questions.json'))==7,
 'review_page_latest_payload':len(page['lines'])==25 and sum(len(l['words']) for l in page['lines'])==237 and abs(page['lines'][0]['start']-srt[0]['start'])<.001,
 'browser_12_checks_pass':qa['all_pass'] and len(qa['checks'])==12,
 'save_roundtrip_pass':roundtrip['roundtrip_pass'] and roundtrip['restored_bytes'],
 'no_test_or_user_approval_created':'[USER_PROPOSED_LINES]' not in txt and not(O/'user-review.json').exists(),
 'protected_assets_unchanged':all(x['matches_P0'] for x in sources),
 'old_project_unchanged':old_before==old_after,
 'gates_not_approved':all(not g['approved'] for g in state['gates'].values()),
 'no_new_story_or_final_film':not(R/'story/story.md').exists() and not list((R/'final').glob('*.mp4')),
}
# Enforce the user's lyric-storage rule in generated text metadata/documents.
leaks=[]
scan=[A/'song.md',A/'song-analysis.json',A/'lyrics-review.md',A/'word-timing.json']
for directory in ['p2-review','p2-alignment','p2-music','p2-score-audit']:
 scan += [p for p in (A/directory).rglob('*') if p.is_file() and p.suffix in ['.json','.md','.html','.py','.mjs']]
for p in scan:
 text=p.read_text('utf-8')
 for lid,line in lines.items():
  if line in text:leaks.append({'path':str(p.relative_to(R)),'line_id':lid})
checks['no_lyric_lines_in_reports_metadata']=not leaks
required=['analysis/song.md','analysis/song-analysis.json','analysis/lyrics.txt','analysis/lyrics.srt','analysis/word-timing.json','analysis/lyrics-review.md','analysis/p2-review/index.html','analysis/p2-review/questions.json','analysis/p2-music/README.md','PROJECT_STATUS.md','HANDOFF.md','QUALITY_REPORT.md','ART_DIRECTION.md','README.md','CHANGELOG.md','docs/stage-state.json']
checks['required_artifacts_exist']=all((R/p).is_file() for p in required)
receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'client_date':'2026-11-03','scope':'P2 draft preparation and GATE-L submission, not lyric/timing artistic acceptance','all_pass':all(checks.values()),'checks':checks,'lyric_storage_leaks':leaks,'artifacts':[{'path':p,'sha256':sha(R/p),'bytes':(R/p).stat().st_size} for p in required],'listening_limits':'No human listening certification. All word/timing candidates remain unapproved.','review_url':'http://127.0.0.1:8775/'}
fresh(O/'validation.json',receipt)
print(json.dumps({'all_pass':receipt['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'leaks':leaks,'old_files':len(old_after)},ensure_ascii=False));assert receipt['all_pass']
