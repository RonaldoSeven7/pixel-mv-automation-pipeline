"""Read-only P4 submission verification; writes a new evidence receipt only."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, json, re, urllib.request
from PIL import Image
import numpy as np
import p4_engine as E
from p4_render import sha

R=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--out-dir',default='analysis/p4-final/current-r3');args=ap.parse_args()
O=R/args.out_dir;O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8'))
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def rows(txt,key):return [x.split('\t') for x in txt.split('['+key+']')[1].split('\n[')[0].splitlines() if x and not x.startswith('#')]
state=read(R/'docs/stage-state.json');gate1=read(R/'docs/gate1-approval-20261104.json');gl=read(R/'docs/gate-l-approval-20261103.json')
story=read(R/'story/p4-r1/shots.json');board=read(R/'art/p4-r1/storyboard-current.json');units=read(R/'analysis/p4-character/manifest.json')
media=read(O/'media-motion-validation.json');browser=read(O/'browser-qa.json')
checks={};evidence={}
checks['gate_L_and_1_approved_2_and_3_unapproved']=all(state['gates'][g]['approved'] for g in ['GATE-L','GATE-1']) and all(not state['gates'][g]['approved'] for g in ['GATE-2','GATE-3'])
checks['P4_grid_story_title_locked']=state['current_stage']=='P4' and state['production_defaults']['grid']==[384,216,5] and state['production_defaults']['story_locked'] and state['production_defaults']['title']=='A'
timing=read(R/'analysis/word-timing.json');txt=(R/'analysis/lyrics.txt').read_text('utf-8');lyrics={x[0]:x[1] for x in rows(txt,'LINES')}
time_sha=hashlib.sha256(json.dumps([(e['line_id'],e['char_index'],e['start'],e['end']) for e in timing['events']]).encode()).hexdigest()
checks['approved_lyrics_and_timing_unchanged']=sha(R/'analysis/lyrics.txt')==gl['lyrics_sha256'] and sha(R/'analysis/lyrics.srt')==gl['srt_sha256'] and time_sha==gl['timing_values_sha256']
checks['25_lines239_events_retained']=len(lyrics)==25 and sum(map(len,lyrics.values()))==239 and len(timing['events'])==239
p3=read(R/'art/p3-r1/manifest.json');p3sources=read(R/'assets/p3-source-manifest.json')
checks['approved_P3_manifests_unchanged']=sha(R/'art/p3-r1/manifest.json')==gate1['approved_art_manifest_sha256'] and sha(R/'assets/p3-source-manifest.json')==gate1['approved_source_assets_manifest_sha256']
checks['all80_approved_P3_images_unchanged']=len(p3['assets'])==80 and all(sha(R/x['path'])==x['sha256'] for x in p3['assets'])
checks['approved_P3_source_assets_unchanged']=all(sha(R/x['path'])==x['sha256'] for x in p3sources['files'])
sources=[]
for f in read(R/'analysis/p0-old-audit/inputs-before.json')['files']:
 p=Path(f['path']);sources.append({'path':str(p),'sha256':sha(p),'matches_P0':sha(p)==f['sha256']})
checks['three_protected_originals_unchanged']=all(x['matches_P0'] for x in sources);evidence['protected_inputs']=sources
old=read(R/'analysis/p0-old-audit/old-before.json');oldroot=Path(old['root']);expected={x['path']:x for x in old['files']};actual={p.relative_to(oldroot).as_posix():{'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(oldroot.rglob('*')) if p.is_file()}
changes=[k for k in expected.keys()&actual.keys() if any(expected[k][field]!=actual[k][field] for field in ['size','sha256'])]
evidence['old_project']={'before':len(expected),'after':len(actual),'added':sorted(actual.keys()-expected.keys()),'removed':sorted(expected.keys()-actual.keys()),'changed':changes}
checks['old883_files_full_SHA_unchanged']=len(actual)==883 and actual.keys()==expected.keys() and not changes
shots=story['shots'];checks['28_formal_contiguous_shots']=len(shots)==28 and shots[0]['start']==0 and abs(shots[-1]['end']-205.662041)<1e-6 and all(abs(a['end']-b['start'])<1e-6 for a,b in zip(shots,shots[1:]))
needed=['keyframe','action_phases','camera_start','camera_end','prop_state','continuity','music','audience_reading']
checks['each_formal_shot_has_actions_contacts_camera_continuity']=all(all(k in s for k in needed) and s['action_phases'] and s['keyframe']['recipe'] for s in shots)
pngs=[];palette=set(E.MASTER)
for rec in board['records']:
 im=Image.open(R/rec['file']).convert('RGB');large=Image.open(R/rec['large']).convert('RGB');s=next(x for x in shots if x['id']==rec['shot_id']);computed,_=E.static_keyframe(s)
 pngs.append({'shot':s['id'],'hash_matches':sha(R/rec['file'])==rec['sha256'],'native_size':im.size==(384,216),'palette':not ({v for _,v in im.getcolors(100000)}-palette),'nearest5':large.size==(1920,1080) and np.array_equal(np.asarray(large),np.repeat(np.repeat(np.asarray(im),5,0),5,1)),'current_code_reproduces':computed.tobytes()==im.tobytes()})
checks['28_native_and_nearest5_keyframes_current']=len(pngs)==28 and all(all(v for k,v in p.items() if k!='shot') for p in pngs);evidence['keyframes']=pngs
checks['contact_sheet_exists']=Image.open(R/board['contact_sheet']).size==(1536,1764)
strips=[]
for rec in units['records']:
 im=Image.open(R/rec['strip']);rgba=np.asarray(im.convert('RGBA'));colours={tuple(c) for c in rgba[:,:,:3][rgba[:,:,3]>0]};strips.append({'who':rec['who'],'action':rec['action'],'indexed':im.mode=='P','binary_alpha':set(np.unique(rgba[:,:,3]))<={0,255},'palette':not(colours-palette),'files_exist':all((R/rec[k]).is_file() for k in ['video','strip','metadata'])})
checks['28_indexed_action_strips_videos_metadata']=len(strips)==28 and all(all(v for k,v in p.items() if k not in ['who','action']) for p in strips);evidence['strips']=strips
checks['unit_minimum_drawings_and_plants']=units['validation']['all_action_minimums_met'] and units['validation']['all_tested_plants_below1']
equivalence={};receipts={}
for kind,count in [('sample',709),('opening',268)]:
 receipt=read(R/f'render/p4-r1/{kind}-current.json');receipts[kind]=receipt;frames=read(R/receipt['metadata']);bad=[];saved_bad=[];function=E.sample_frame if kind=='sample' else E.opening_frame
 for f in frames:
  im,_=function(f['index']);h=hashlib.sha256(im.tobytes()).hexdigest();native=Image.open(R/receipt['native_dir']/f"{f['index']:04}.png").convert('RGB')
  if h!=f['native_sha256']:bad.append(f['index'])
  if hashlib.sha256(native.tobytes()).hexdigest()!=f['native_sha256']:saved_bad.append(f['index'])
 equivalence[kind]={'frames_verified':len(frames),'current_code_bad_frames':bad,'saved_native_bad_frames':saved_bad,'current_engine_sha256':sha(R/'scripts/p4_engine.py'),'video_sha256':sha(R/receipt['file'])}
 checks[kind+'_all_native_frames_current_and_saved']=len(frames)==count and not bad and not saved_bad
 checks[kind+'_receipt_video_hashes_match']=sha(R/receipt['file'])==receipt['video_sha256'] and sha(R/receipt['original_file'])==receipt['original_sha256']
 checks[kind+'_media_QA_matches_current_file']=media['media'][kind]['variants'][0]['path']==receipt['file'] and media['media'][kind]['variants'][1]['path']==receipt['original_file']
checks['media18_actual_checks_pass']=media['all_pass'] and len(media['checks'])==18
checks['browser18_actual_checks_pass']=browser['all_pass'] and len(browser['checks'])==18
opening=read(R/receipts['opening']['metadata']);checks['opening_enters_S02_before_first_vocal']=opening[-1]['transition']['revealed_width']==384 and opening[-1]['no_lyrics'] and opening[-1]['global_time']<timing['events'][0]['start']
# Pixel evidence of the same past-memory border used by S02; no new text card.
final_image=Image.open(R/receipts['opening']['native_dir']/'0267.png').convert('RGB');expected_border=E.background('front',267);E.memory(expected_border.im)
checks['opening_recalled_scene_has_memory_border']=all(final_image.getpixel(p)==expected_border.im.getpixel(p) for p in [(0,0),(383,0),(0,215),(383,215)])
fresh(O/'current-engine-equivalence.json',{'scope':'Current source and saved rasters reproduce every native frame; old sample encoder fingerprint retained because raster bytes are unchanged','all_pass':all(checks[k+'_all_native_frames_current_and_saved'] for k in ['sample','opening']),'clips':equivalence})
root_names=['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md'];checks['six_current_root_docs_P4_Gate2']=all((R/n).exists() and 'GATE-2' in (R/n).read_text('utf-8')[:1800] for n in root_names)
checks['P3_root_history_preserved']=all((R/'docs/history/p3-gate1'/n).is_file() for n in root_names)
checks['no_new_final_film']=not list((R/'final').glob('*.mp4'))
leaks=[];candidates=set()
for folder in ['story/p4-r1','art/p4-r1','render/p4-r1','analysis/p4-final']:
 candidates.update(p for p in (R/folder).rglob('*') if p.suffix in ['.json','.md','.html','.py','.mjs'])
candidates.update(R/n for n in root_names);candidates.update((R/'scripts').glob('p4*.*'))
for p in candidates:
 text=p.read_text('utf-8')
 if any(line in text for line in lyrics.values()):leaks.append(p.relative_to(R).as_posix())
checks['no_full_lyric_lines_in_P4_docs_code_metadata']=not leaks;evidence['lyric_storage_leaks']=leaks
with urllib.request.urlopen('http://127.0.0.1:8777/data',timeout=10) as r:live=json.load(r)
checks['server_current_P4_and_latest_media']=live['stage']=='P4' and not live['approved'] and live['opening']['video_sha256']==receipts['opening']['video_sha256'] and live['sample']['video_sha256']==receipts['sample']['video_sha256'] and len(live['storyboard']['records'])==28
evidence['root_documents']=[{'path':n,'sha256':sha(R/n),'bytes':(R/n).stat().st_size} for n in root_names]
result={'client_date':'2026-11-05','created_utc':datetime.now(timezone.utc).isoformat(),'scope':'P4 bounded previews and formal storyboard technical/preservation verification, not artistic gate acceptance','all_pass':all(checks.values()),'checks':checks,'evidence':evidence,'review_url':'http://127.0.0.1:8777/','gate2_approved':False,'limitations':['No final full-film render or metrics','No human blind-view test','Final independent auxiliary review unavailable because its call hit usage limit; root visual and technical review recorded separately']}
fresh(O/'validation.json',result)
print(json.dumps({'all_pass':result['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v]},ensure_ascii=False));assert result['all_pass']
