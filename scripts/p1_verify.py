"""Validate P1 evidence, protected inputs and next-stage state without old writes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,re
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'analysis/p1-reference';OLD=R.with_name('泪桥_像素MV')
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
sources=[]
for row in read(R/'analysis/p0-old-audit/inputs-before.json')['files']:
 p=Path(row['path']);v=sha(p);sources.append({'path':str(p),'sha256_before_p0':row['sha256'],'sha256_now':v,'same':v==row['sha256']})
base=read(R/'analysis/p0-old-audit/old-before.json')['files'];current=[{'path':p.relative_to(OLD).as_posix(),'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(OLD.rglob('*')) if p.is_file()]
fresh(O/'source-preservation.json',{'sources':sources,'old_files':len(current),'old_project_all_sha256_same':base==current,'limits':'Content and path set equality. Access times are not a preservation criterion.'})
ff=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe')
cmd=[str(ff),'-v','error','-xerror','-i',str(R.parent/'song.mp3'),'-map','0:a:0','-f','null','-'];p=subprocess.run(cmd,capture_output=True)
fresh(O/'logs/song-readability.json',{'purpose':'P1 source readability only; no song timing/lyric analysis','command':cmd,'exit_code':p.returncode,'stderr':p.stderr.decode('utf-8','replace')})
with Image.open(R.parent/'lyrics_sheet.png') as im:im.load();score_size=list(im.size)
state=read(R/'docs/stage-state.json');state.update(current_stage='P1',p1_status='complete',p1_completed_local_date='2026-11-03',next_stage='P2 song/score timing and correction list; stop at GATE-L',p0_reuse_decisions='approved_by_user')
(R/'docs/stage-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n','utf-8')
samples=sorted((O/'samples').glob('ref-*.png'));detail=read(O/'details/frame-index.json');metrics=read(O/'metrics.json');series=read(O/'color-series.json')['frames'];info=read(O/'decode-and-sampling.json');px=read(O/'pixel-density/pixel-density.json')
required=['analysis/reference-analysis.md','analysis/reference-style-guide.md','analysis/reference-contact-sheet.png','analysis/reference-overview.jpg','analysis/p1-reference/plots/color-timeline.png','analysis/p1-reference/plots/event-intervals.png','analysis/p1-reference/pixel-density/README.md','analysis/p1-reference/audio/README.md']
checks={
 'required_outputs_exist':all((R/s).is_file() for s in required),
 'reference_full_decode':read(O/'logs/full-decode.json')['returncode']==0,
 'designated_song_full_decode':p.returncode==0,
 'score_loads':score_size==[1148,1049],
 'crop_checked':read(O/'crop-check.json')['bounds']==[86,0,2398,1294],
 'crop_precedes_scale':'crop=2312:1294:86:0,select' in read(O/'logs/halfsecond-samples.json')['command'][read(O/'logs/halfsecond-samples.json')['command'].index('-vf')+1],
 'all8096_frames_read':info['video_frames_decoded']==8096,
 '540_halfsecond_samples':len(samples)==540 and len(series)==540,
 'sample_grid_complete':all(x['frame']==i*15 and x['time_s']==i*.5 for i,x in enumerate(series)),
 'twelve_contact_pages':len(list((O/'sheets').glob('contact-*.jpg')))==12,
 '175_detail_frames':len(detail['frames'])==175 and len(list((O/'details/frames').glob('b*.png')))==175,
 'all_detail_batches_success':all(x['exit_code']==0 for x in read(O/'logs/details-extraction-batched.json')),
 '35_merged_events':len(metrics['scene_detection']['clustered_events'])==35,
 'color_percentages_sum100':abs(sum(metrics['color_category_pct'].values())-100)<1e-6,
 'three_inputs_unchanged':all(x['same'] for x in sources),
 'old_project_unchanged':base==current,
 'no_creative_gates_approved':all(not g['approved'] for g in state['gates'].values()),
 'no_new_final_film':not list((R/'final').glob('*.mp4')),
}
# Decode every P1 image header and pixels, not only its extension.
bad=[]
for q in [R/'analysis/reference-contact-sheet.png',R/'analysis/reference-overview.jpg']+list(O.rglob('*.png'))+list(O.rglob('*.jpg')):
 try:
  with Image.open(q) as im:im.load()
 except Exception as e:bad.append({'path':str(q),'error':str(e)})
checks['all_P1_images_load']=not bad
links=[]
for rel in ['analysis/reference-analysis.md','analysis/reference-style-guide.md','PROJECT_STATUS.md','HANDOFF.md','README.md','QUALITY_REPORT.md']:
 path=R/rel
 for value in re.findall(r'\]\(([^)]+)\)',path.read_text('utf-8')):
  if '://' in value or value.startswith('#') or value.endswith('validation.json'):continue
  if not (path.parent/value.split('#')[0]).exists():links.append({'file':rel,'target':value})
checks['document_links_resolve']=not links
files=[{'path':s,'bytes':(R/s).stat().st_size,'sha256':sha(R/s)} for s in required+['PROJECT_STATUS.md','HANDOFF.md','ART_DIRECTION.md','QUALITY_REPORT.md','CHANGELOG.md','README.md','docs/stage-state.json']]
receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'client_date':'2026-11-03','scope':'P1 reference analysis completion, not song lyric approval or creative gate acceptance','checks':checks,'all_pass':all(checks.values()),'broken_images':bad,'broken_links':links,'expected_recovered_issue':'One FFmpeg long-select parse failure retained; successful 60-frame batches generated final details.','artifacts':files}
fresh(O/'validation.json',receipt)
print(json.dumps({'all_pass':receipt['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'old_files':len(current),'sample_count':len(samples),'detail_count':len(detail['frames'])},ensure_ascii=False))
assert receipt['all_pass']
