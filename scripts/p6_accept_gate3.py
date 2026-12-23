"""Record the user's actual full-film acceptance and open final delivery."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
target=R/'docs/gate3-approval-20261106.json'
if target.exists():raise SystemExit('GATE-3 receipt already exists; continue P6 without re-recording approval')
movie=read(R/'render/p5-r1/current.json');validation=read(R/'analysis/p5-review/validation.json');assert validation['all_pass']
for level,x in movie['variants'].items():assert sha(R/x['file'])==x['sha256']
paths=['render/p5-r1/current.json','render/p5-r1/frame-metadata.json','render/p5-r1/shot-current.json','render/p5-r1/subtitle-plan.json','analysis/lyrics.txt','analysis/lyrics.srt','analysis/word-timing.json','story/p5-r1/shots.json','analysis/p5-review/validation.json','scripts/p3_art.py','scripts/p4_engine.py','scripts/p4_character.py','scripts/p5_engine.py','scripts/p5_part_a.py','scripts/p5_part_b.py','scripts/p5_render.py']
receipt={'gate':'GATE-3','approved':True,'client_date':'2026-11-06','approved_utc':datetime.now(timezone.utc).isoformat(),'user_statement':'完整看过，认可初版，通过 GATE-3，进入 P6','scope':'User completed full playback and accepts P5 first cut; authorize P6 final naming, cover, reports, recovery materials and delivery. No visual/audio changes requested.','accepted_movies':{k:{'path':v['file'],'sha256':v['sha256']} for k,v in movie['variants'].items()},'approved_files':[{'path':p,'sha256':sha(R/p)} for p in paths]};save(target,receipt)
history=R/'docs/history/p5-gate3';history.mkdir(parents=True,exist_ok=True)
for name in ['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md']:
 shutil.copyfile(R/name,history/name)
state=read(R/'docs/stage-state.json');state['gates']['GATE-3'].update({'approved':True,'status':'approved_by_user','approval_reference':'docs/gate3-approval-20261106.json','approved_utc':receipt['approved_utc']});state.update({'current_stage':'P6','p5_status':'approved_by_user','p6_status':'in_progress','last_client_date':'2026-11-06','next_stage':'Complete final delivery of accepted cut; no additional review gate defined'});save(R/'docs/stage-state.json',state)
prefix='# P6当前状态 · GATE-3已通过\n\n2026-11-06。用户完整看过并明确“完整看过，认可初版，通过 GATE-3，进入 P6”。凭据docs/gate3-approval-20261106.json。当前仅整理已认可版本的终版文件、封面、制作报告与可恢复源码，不重新设计或改动画面/音轨。P5批准时根文档快照docs/history/p5-gate3/。下文为历史，以本段为当前状态。\n\n---\n\n'
for name in ['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md']:(R/name).write_text(prefix+(R/name).read_text('utf-8'),'utf-8')
print(json.dumps({'gate3_approved':True,'stage':'P6','accepted_movie_files':len(movie['variants'])},ensure_ascii=False))
