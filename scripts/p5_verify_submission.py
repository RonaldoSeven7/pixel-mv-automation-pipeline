"""Final P5 evidence/source/preview verification. Never accept GATE-3."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,inspect,json,urllib.request
from PIL import Image
import p5_render as V
P=V.P;R=P.R;O=R/'analysis/p5-review'
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return V.sha(p)
state=read(R/'docs/stage-state.json');movie=read(R/'render/p5-r1/current.json');media=read(O/'r2/media-qa.json');motion=read(O/'motion.json');browser=read(O/'browser/browser-qa.json');env=read(O/'environment.json');preserve=read(O/'preservation.json');base=read(R/'render/p5-r1/base-current.json');units=read(R/'render/p5-r1/shot-current.json');rows=read(R/movie['frame_metadata']);plan=read(R/movie['subtitle_plan']);submission=read(R/'docs/p5-gate3-submission.json')
checks={
 'stage_P5_submitted_gate3_unapproved':state['current_stage']=='P5' and state['p5_status']=='submitted_awaiting_user_gate3' and not state['gates']['GATE-3']['approved'],
 'three_prior_gates_explicitly_approved':all(state['gates'][g]['approved'] for g in ['GATE-L','GATE-1','GATE-2']),
 'locked_384216x5_1080P30':state['production_defaults']['grid']==[384,216,5] and movie['grid']==[384,216,5] and movie['fps']==30,
 'exact_6170_global_frames':movie['frames']==6170 and len(rows)==6170 and [m['index'] for m in rows]==list(range(6170)),
 'media17_all_pass':media['all_pass'] and len(media['checks'])==17,
 'motion27_all_pass':motion['all_pass'] and len(motion['checks'])==27,
 'browser19_all_pass':browser['all_pass'] and len(browser['checks'])==19,
 'environment4_all_pass':env['all_pass'] and len(env['checks'])==4,
 'preservation18_final_scan_all_pass':preserve['all_pass'] and len(preserve['checks'])==18 and preserve['evidence']['P5_lyric_storage_scan'].get('final_scan_requested',False),
 'submission_files_match_current':submission['movie']==movie['file'] and submission['original']==movie['original_file'] and not submission['approved'],
 'independent_SRT_bytes_match_approved':sha(R/movie['srt'])==sha(R/'analysis/lyrics.srt'),
 '28_shots_contiguous_global_frame_partition':len(base['records'])==28 and sum(r['frame_count'] for r in base['records'])==6170 and all(a['end_frame_exclusive']==b['start_frame'] for a,b in zip(base['records'],base['records'][1:])),
 'no_final_MP4_before_gate3':not list((R/'final').glob('*.mp4')),
}
for key in ['gain19','original-level']:
 rec=movie['variants'][key];checks[key+'_current_file_SHA_matches']=sha(R/rec['file'])==rec['sha256'];checks[key+'_media_report_matches_current']=media['variants'][key]['path']==rec['file']
checks['submission_SHA_matches_actual']=submission['movie_sha256']==sha(R/movie['file']) and submission['original_sha256']==sha(R/movie['original_file'])
source_graph=[]
for s,b in zip(P.SHOTS,base['records']):
 fp,_=V.source_id(s);source_graph.append({'shot':s['id'],'current_function_graph_matches_render':fp==b['fingerprint'],'saved_base_receipt_valid':V.verify_base(b)})
checks['all28_current_function_graphs_and_saved_base_bytes']=all(all(v for k,v in x.items() if k!='shot') for x in source_graph)
caps={n:inspect.getsource(getattr(P,n)) for n in ['line_at','caption_layer','caption_style','collision','subtitle_plan','add_caption']};unitchecks=[]
for b,u in zip(base['records'],units['records']):
 sid=b['shot_id'];lp={k:v for k,v in plan.items() if k.startswith(sid+':')};fp=V.digest({'base':b['fingerprint'],'plan':lp,'caption_sources':caps,'lyrics':sha(R/'analysis/lyrics.txt'),'timing':sha(R/'analysis/word-timing.json'),'codec':'H264 High CRF17 yuv420p nearest5 fps30'});unitchecks.append({'shot':sid,'current_caption_graph':u['fingerprint']==fp,'video_bytes':sha(R/u['video'])==u['video_sha256']})
checks['all28_encoded_cache_content_graphs_match']=all(x['current_caption_graph'] and x['video_bytes'] for x in unitchecks)
samples=[]
for s in P.SHOTS:
 a,b=P.bounds(s)
 for n in sorted({a,(a+b-1)//2,b-1}):
  im,m=P.raw_frame(n);again,m2=P.raw_frame(n);im,m=P.add_caption(im,m,plan);again,m2=P.add_caption(again,m2,plan);h=hashlib.sha256(im.tobytes()).hexdigest();samples.append({'shot':s['id'],'index':n,'repeat_exact':im.tobytes()==again.tobytes(),'current_code_matches_saved':h==rows[n]['native_sha256']})
checks['84_deterministic_current_source_samples_match_saved']=len(samples)==84 and all(x['repeat_exact'] and x['current_code_matches_saved'] for x in samples)
source=read(R/'assets/p5-source-manifest.json');checks['P5_asset_source_index_actual_SHA']=all(sha(R/x['path'])==x['sha256'] for x in source['files'])
rootnames=['PROJECT_STATUS.md','README.md','HANDOFF.md','QUALITY_REPORT.md','ART_DIRECTION.md','CHANGELOG.md'];checks['six_root_docs_current_Gate3']=all('GATE-3' in (R/n).read_text('utf-8')[:1800] for n in rootnames);checks['P4_approved_doc_history_retained']=all((R/'docs/history/p4-gate2'/n).is_file() for n in rootnames)
checks['actual_visual_review_and_cross_reports_exist']=all((O/n).is_file() and (O/n).stat().st_size>300 for n in ['visual-review.md','visual-cross-a.md','visual-cross-b.md'])
manifest=read(O/'review-manifest.json');checks['28_actual_shot_images_12_silent_nodes']=len(manifest['shots'])==28 and len(read(O/'narrative-nodes-actual.json')['nodes'])==12 and all((R/s['file']).is_file() for s in manifest['shots'])
checks['18_actual_encoded_contact_pages_and27_cut_tables']=len(media['contact_pages'])==18 and len(media['cut_pages'])==27 and all((R/p).is_file() for p in media['contact_pages']) and all((R/p['file']).is_file() for p in media['cut_pages'])
checks['same_HSV_method_targets_met']=media['encoded_colour']['warm_pct']>=30 and media['encoded_colour']['cool_pct']<=55 and media['encoded_colour']['bright_meanV_over045_pct']>=30
# A contained negative fixture tests that missing native output is not a cache
# hit. It never removes or alters a production file.
fixture=O/'cache-negative';fixture.mkdir(exist_ok=True);meta=fixture/'metadata.json';V.save(meta,[{'base_file':'analysis/p5-review/cache-negative/does-not-exist.png','base_file_sha256':'0'*64}]);fake={'metadata':meta.relative_to(R).as_posix(),'metadata_sha256':sha(meta),'frame_count':1};checks['missing_native_file_rejected_as_cache']=not V.verify_base(fake)
cameras=[]
for s in P.SHOTS:
 group=[m for m in rows if m['shot_id']==s['id']];positions={(m['camera']['x'],m['camera']['y']) for m in group};cameras.append({'shot':s['id'],'planned_start':s['camera_start'],'planned_end':s['camera_end'],'actual_first':group[0]['camera'],'actual_last':group[-1]['camera'],'distinct_actual_positions':len(positions),'note':'Actual staging deliberately holds stable where contact/readability benefits; original approved plan retained for comparison.'})
V.save(O/'camera-plan-versus-actual.json',{'shots':cameras,'scope':'Plan and actual separated; no claim that all planned camera moves were executed'})
with urllib.request.urlopen('http://127.0.0.1:8778/data',timeout=10) as r:live=json.load(r)
checks['review_serves_current_film_and_unapproved_gate3']=live['stage']=='P5' and not live['approved'] and live['movie']['variants']['gain19']['sha256']==movie['variants']['gain19']['sha256']
links={}
for path in ['/review/quality-summary.md','/review/visual-review.md','/story/continuity-actual.md']:
 with urllib.request.urlopen('http://127.0.0.1:8778'+path,timeout=10) as r:links[path]=r.status==200 and len(r.read())>100
checks['review_readable_reports_resolve']=all(links.values())
result={'client_date':'2026-11-06','created_utc':datetime.now(timezone.utc).isoformat(),'scope':'P5 full first-cut submission and actual evidence/source preservation. Not user artistic acceptance or final delivery.','all_pass':all(checks.values()),'checks':checks,'root_documents':[{'path':n,'sha256':sha(R/n)} for n in rootnames],'source_graphs':source_graph,'encoded_units':unitchecks,'deterministic_samples':samples,'movie_files':{k:{'path':r['file'],'sha256':r['sha256']} for k,r in movie['variants'].items()},'review_url':'http://127.0.0.1:8778/','gate3_approved':False,'limitations':['No external human blind-view test','Frame/contact review is not a claim of complete real-time human listening and playback','Some planned pans deliberately implemented as held compositions; actual camera record disclosed','P6/final deliverables still await GATE-3']}
V.save(O/'validation.json',result);print(json.dumps({'all_pass':result['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v]},ensure_ascii=False));assert result['all_pass']
