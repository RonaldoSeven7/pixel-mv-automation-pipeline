"""Record explicit user GATE-L acceptance, without changing saved text/times."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib
R=Path(__file__).resolve().parents[1];A=R/'analysis'
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=R/'docs/gate-l-approval-20261103.json'
if receipt.exists():raise RuntimeError('Approval receipt already exists; do not repeat')
stamp=datetime.now(timezone.utc).isoformat();txt=(A/'lyrics.txt').read_text('utf-8');sections={};key=None
for s in txt.splitlines():
 if s.startswith('[') and s.endswith(']'):key=s[1:-1];sections[key]=[]
 elif key and s and not s.startswith('#'):sections[key].append(s.split('\t'))
canon={x[0]:x[1] for x in sections['LINES']};proposed={x[0]:x[2] for x in sections['USER_PROPOSED_LINES']}
assert canon==proposed and len(canon)==25 and sum(map(len,canon.values()))==239
meta=read(A/'p2-review/user-review.json');assert len(meta['checked_lines'])==25
before=read(A/'word-timing.json');times_hash=hashlib.sha256(json.dumps([(e['line_id'],e['char_index'],e['start'],e['end']) for e in before['events']]).encode()).hexdigest()
before.update(status='user_approved_GATE-L',approval_reference='docs/gate-l-approval-20261103.json')
for e in before['events']:e['approved']=True
for e in before['lines']:e['approved']=True
save(A/'word-timing.json',before)
meta.update(gate_approved=True,approved_utc=stamp,approval_reference='docs/gate-l-approval-20261103.json',requires_relisten=[]);save(A/'p2-review/user-review.json',meta)
d=read(A/'song-analysis.json');d['status']='user_approved_GATE-L';d['lyrics'].update(approved=True,requires_relisten=[],approval_reference='docs/gate-l-approval-20261103.json');save(A/'song-analysis.json',d)
d=read(R/'docs/p2-gate-l-submission.json');d.update(status='approved_by_user',approved=True,approved_utc=stamp,requires_relisten=[],other_timing_risk_status='user_confirmed_all_no_issue; original timing retained');save(R/'docs/p2-gate-l-submission.json',d)
d=read(R/'docs/stage-state.json');d.update(current_stage='P3',p2_status='approved_by_user',p3_status='in_progress',next_stage='Develop P3 and submit GATE-1; no P4 animation or full-film render before approvals');d['gates']['GATE-L'].update(status='approved_by_user',approved=True,approved_utc=stamp,requires_relisten=[],approval_reference='docs/gate-l-approval-20261103.json',other_timing_risk_resolution='User explicitly confirmed all no issue; kept timings unchanged');save(R/'docs/stage-state.json',d)
result={'gate':'GATE-L','approved':True,'approved_utc':stamp,'user_statement':'这部分完成了，全都没有问题，接下来按照我们规划，继续完成下一步，应该是到p3了','scope':'P2 lyrics and music/timing basis only; P3 creative proposals remain unapproved','saved_review_utc':meta['saved_utc'],'lines':25,'characters':239,'all_user_checked':True,'lyrics_sha256':sha(A/'lyrics.txt'),'srt_sha256':sha(A/'lyrics.srt'),'timing_values_sha256':times_hash,'all_timing_values_unchanged':True,'remaining_algorithm_flags':'Retained as measurement history; user accepted the complete current listening review. No further timing edits made.','source_authority':'docs/leiqiao-master-prompt-v3.md'}
with receipt.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({'gate':'GATE-L','approved':True,'lines':25,'characters':239,'stage':'P3','no_time_or_text_changes':True}))
