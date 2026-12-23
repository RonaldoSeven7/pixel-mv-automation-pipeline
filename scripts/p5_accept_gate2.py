"""Record the user's explicit GATE-2 approval and open P5; never approve GATE-3."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
target=R/'docs/gate2-approval-20261105.json'
if target.exists():raise SystemExit('GATE-2 receipt already exists; do not repeat state mutation')
names=['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md']
history=R/'docs/history/p4-gate2';history.mkdir(parents=True,exist_ok=True)
for name in names:shutil.copyfile(R/name,history/name)
paths=['story/p4-r1/shots.json','art/p4-r1/storyboard-current.json','analysis/p4-character/manifest.json','assets/p4-source-manifest.json','render/p4-r1/sample-current.json','render/p4-r1/opening-current.json','analysis/p4-final/validation.json','scripts/p4_engine.py','scripts/p4_character.py','scripts/p3_art.py']
stamp=datetime.now(timezone.utc).isoformat()
receipt={'gate':'GATE-2','approved':True,'client_date':'2026-11-05','approved_utc':stamp,'user_statement':'认可本版，通过 GATE-2，进入 P5','scope':'P4 characters/actions/scenes/formal storyboard/sample/opening; authorize P5 full-film rendering and QA only','limits':'Stop at GATE-3 for user acceptance of full first cut; not final delivery approval','approved_files':[{'path':p,'sha256':sha(R/p)} for p in paths]}
save(target,receipt)
state=read(R/'docs/stage-state.json');state['gates']['GATE-2'].update({'approved':True,'status':'approved_by_user','approval_reference':'docs/gate2-approval-20261105.json','approved_utc':stamp});state['current_stage']='P5';state['p4_status']='approved_by_user';state['p5_status']='in_progress';state['next_stage']='Complete P5 full first cut and actual full QA; stop at GATE-3';save(R/'docs/stage-state.json',state)
shots=read(R/'story/p4-r1/shots.json');shots['version']='p5-r1';shots['status']='Approved GATE-2 formal plan, P5 implementation in progress';shots['gate2_approved']=True;shots['gate2_approval_reference']='docs/gate2-approval-20261105.json'
for s in shots['shots']:s['approved']=True
save(R/'story/p5-r1/shots.json',shots)
prefix='# P5当前状态 · GATE-2已通过\n\n2026-11-05。用户明确“认可本版，通过 GATE-2，进入 P5”。批准凭据docs/gate2-approval-20261105.json。正在制作全片初版及完整质检，下一停止点GATE-3；不要重复P4审核。P4提交时根文档快照保存docs/history/p4-gate2/。下文暂留上一阶段历史内容，以此段为当前状态。\n\n---\n\n'
for name in names:(R/name).write_text(prefix+(R/name).read_text('utf-8'),'utf-8')
print(json.dumps({'current_stage':'P5','gate2_approved':True,'gate3_approved':False,'approval_reference':str(target)},ensure_ascii=False))
