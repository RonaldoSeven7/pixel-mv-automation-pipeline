"""Current P3 receipt: real artifact checks, approved-source freeze, no approval."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,urllib.request
from PIL import Image
import numpy as np
from p3_art import MASTER
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p3-gate-audit';ART=R/'art/p3-r1';OLD=R.with_name('泪桥_像素MV')
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def section_rows(text,key):
 s=text.split('['+key+']')[1].split('\n[')[0]
 return [x.split('\t') for x in s.splitlines() if x and not x.startswith('#')]
d=read(R/'story/story-data.json');shots=d['shots'];state=read(R/'docs/stage-state.json');approval=read(R/'docs/gate-l-approval-20261103.json');timing=read(A/'word-timing.json');meta=read(A/'p2-review/user-review.json');qa=read(ART/'review/browser-qa.json');font=read(ART/'review/font-additional-check.json');manifest=read(ART/'manifest.json')
txt=(A/'lyrics.txt').read_text('utf-8');lyrics={x[0]:x[1] for x in section_rows(txt,'LINES')};proposed={x[0]:x[2] for x in section_rows(txt,'USER_PROPOSED_LINES')}
time_hash=hashlib.sha256(json.dumps([(e['line_id'],e['char_index'],e['start'],e['end']) for e in timing['events']]).encode()).hexdigest()
source=[]
for item in read(A/'p0-old-audit/inputs-before.json')['files']:
 p=Path(item['path']);actual=sha(p);source.append({'path':str(p),'sha256':actual,'matches_P0':actual==item['sha256']})
old_before=read(A/'p0-old-audit/old-before.json')['files'];old_after=[{'path':p.relative_to(OLD).as_posix(),'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(OLD.rglob('*')) if p.is_file()]

png_checks=[]
for x in manifest['assets']:
 p=R/x['path'];im=Image.open(p).convert('RGB');colours={v for n,v in im.getcolors(100000)}
 pair_ok=True
 if p.stem.endswith('-1080'):
  native=p.with_name(p.stem[:-5]+'.png');base=Image.open(native).convert('RGB');factor=4 if 'grid-B-480' in p.name else 5
  pair_ok=im.size==(base.width*factor,base.height*factor) and np.array_equal(np.asarray(im),np.repeat(np.repeat(np.asarray(base),factor,0),factor,1))
 png_checks.append({'path':x['path'],'matches_manifest':sha(p)==x['sha256'],'palette_ok':not(colours-set(MASTER)),'nearest_pair_ok':pair_ok})
sprite_checks=[]
for folder in ['characters','props','titles']:
 for p in (R/'assets'/folder).glob('*.png'):
  im=Image.open(p);rgba=im.convert('RGBA');data=np.asarray(rgba);opaque=data[:,:,3]>0;colours={tuple(x) for x in data[:,:,:3][opaque]};sprite_checks.append({'path':p.relative_to(R).as_posix(),'indexed':im.mode=='P','binary_alpha':set(np.unique(data[:,:,3]))<={0,255},'palette_ok':not(colours-set(MASTER))})
required_fields=['id','start','end','scene_id','story_time','characters','action','audience_reading','emotion','composition','shot_size','camera','environment','light','transition_in','transition_out','subtitle_style','lyric_lines','music','technical','assets','risk','continuity','node_ids']
wordless=[(s['start'],s['end']) for s in d['music_sections'] if not s['lyric_lines']]
no_words=all(not s['lyric_lines'] for s in shots if any(s['start']>=a-1e-5 and s['end']<=b+1e-5 for a,b in wordless))
sizes=[s['shot_size'] for s in shots];run=1;maxrun=1
for a,b in zip(sizes,sizes[1:]):run=run+1 if a==b else 1;maxrun=max(maxrun,run)

checks={
 'gate_L_explicitly_approved_and_current_P3':approval['approved'] and state['gates']['GATE-L']['approved'] and state['current_stage']=='P3',
 'all25_lines239_chars_retained':len(lyrics)==25 and sum(map(len,lyrics.values()))==239 and proposed==lyrics,
 'approved_TXT_SRT_bytes_unchanged':sha(A/'lyrics.txt')==approval['lyrics_sha256'] and sha(A/'lyrics.srt')==approval['srt_sha256'],
 'approved_timing_values_unchanged':time_hash==approval['timing_values_sha256'],
 'all239_events_approved_by_user_reference':len(timing['events'])==239 and all(e['approved'] for e in timing['events']) and all(s['approved'] for s in timing['lines']) and meta['gate_approved'],
 'four_directions_eight_reasoned_scores':len(d['directions'])==4 and all(len(x['scores'])==8 and all(y['reason'] for y in x['scores']) and x['total']==sum(y['score'] for y in x['scores']) for x in d['directions']),
 'new_direction_D_recommended_not_approved':d['selected_direction']=='D' and all(not x['approved'] for x in shots),
 'archive_has_other_three_directions':len(list((R/'story/archive').glob('direction-*.md')))==3,
 'twelve_concrete_causal_nodes':len(d['narrative_nodes'])==12 and all(x['cause'] and x['event'] and x['consequence'] and x['emotion_change'] for x in d['narrative_nodes']),
 'twentyeight_contiguous_shots_full_duration':len(shots)==28 and shots[0]['start']==0 and abs(shots[-1]['end']-205.662041)<1e-6 and all(abs(x['end']-y['start'])<1e-6 for x,y in zip(shots,shots[1:])),
 'every_shot_required_fields_and_reading':all(all(k in x for k in required_fields) and x['audience_reading'] and x['continuity']['entry'] and x['continuity']['exit'] for x in shots),
 'five_sizes_no_unexplained_run_over3':len(set(sizes))==5 and maxrun<=3,
 'eight_scenes_three_layers_motion_plans':len(d['scenes'])==8 and all(len(s['layers'])>=3 and len(s['environment_motion'])>=3 for s in d['scenes']),
 'all25_line_ids_covered_and_wordless_empty':set(lid for s in shots for lid in s['lyric_lines'])==set(lyrics) and no_words,
 'repeat_has_different_action_and_time_view':shots[5]['action']!=shots[15]['action'] and '女主' in next(s['narrative_function'] for s in d['music_sections'] if s['id']=='section2b'),
 '80_studies_all_manifest_and_palette_checks':len(png_checks)==80 and all(x['matches_manifest'] and x['palette_ok'] and x['nearest_pair_ok'] for x in png_checks),
 '26_indexed_original_assets_binary_transparency':len(sprite_checks)==26 and all(x['indexed'] and x['binary_alpha'] and x['palette_ok'] for x in sprite_checks),
 'two_characters_three_views_eight_poses':all((R/f'assets/characters/{who}-{view}.png').exists() for who in ['m','f'] for view in ['front','side','back']) and all(len(list((R/'assets/characters').glob(f'{who}-pose-*.png')))==8 for who in ['m','f']),
 'title2x4_actual_native_files':all((ART/f'titles/{b}-{v}.png').is_file() for b in ['bright','dark','warm','cool'] for v in ['A','B']),
 'subtitles3x4_actual_native_files':all((ART/f'subtitles/{b}-{v}.png').is_file() for b in ['bright','dark','warm','cool'] for v in ['verse','chorus','memory']),
 'independent_photo_and_three_narrative_states_exist':all((ART/p).is_file() for p in ['props/watermarked-photo-closeup.png','keyframes/first-bridge.png','keyframes/climax-bridge.png','keyframes/ending-roof.png']),
 'ten_section_colour_script_covers_song':len(read(ART/'colour-script.json'))==10 and abs(read(ART/'colour-script.json')[-1]['end']-205.662041)<1e-6,
 '96_master_colours_no_duplicates':len(MASTER)==len(set(MASTER))==96,
 'browser19_checks_pass_no_user_writes':qa['all_pass'] and len(qa['checks'])==19 and qa['no_user_review_writes'],
 'font_original_sha_and_licenses_present':sha(R/'assets/fonts/Cubic_11.ttf')=='0193f5f033612496df6b45ee92ac3b335bc6a5a24ff95da55ca87b33e57dcf62' and all((R/'assets/fonts'/f).is_file() for f in ['Cubic-11-OFL.txt','Ark-Pixel-OFL.txt','Fusion-Pixel-OFL.txt']),
 'font_expanded_report_present':bool(font) and (R/'docs/p3-font-license-audit.md').exists(),
 'old883_files_unchanged':len(old_after)==883 and old_before==old_after,
 'three_protected_inputs_unchanged':len(source)==3 and all(x['matches_P0'] for x in source),
 'all6_root_docs_and_P2_history_preserved':all((R/x).exists() and (R/'docs/history/p2-q03-r2'/x).exists() for x in ['PROJECT_STATUS.md','HANDOFF.md','ART_DIRECTION.md','QUALITY_REPORT.md','README.md','CHANGELOG.md']),
 'no_P4_video_or_final_film':not list((R/'render').rglob('*.mp4')) and not list((R/'final').rglob('*.mp4')) and not list(ART.rglob('*.mp4')),
 'gate1_submitted_unapproved_gate2_gate3_unapproved':state['gates']['GATE-1']['status']=='submitted_waiting_user' and all(not state['gates'][k]['approved'] for k in ['GATE-1','GATE-2','GATE-3']),
 'gate1_no_implicit_grid_or_story_lock':not state['production_defaults']['grid_locked'] and not state['production_defaults']['story_locked'],
 'current_server_story_matches_disk':json.load(urllib.request.urlopen('http://127.0.0.1:8776/data'))==d,
 'approved_lyric_history_page_frozen':json.load(urllib.request.urlopen('http://127.0.0.1:8775/data'))['approved'],
 'final_visual_review_records_scope':(O/'final-visual-review.md').exists() and '主流程' in (O/'final-visual-review.md').read_text('utf-8'),
}

leaks=[]
scan=[R/x for x in ['PROJECT_STATUS.md','HANDOFF.md','ART_DIRECTION.md','QUALITY_REPORT.md','README.md','CHANGELOG.md']]
for folder in [R/'story',ART,R/'assets',O]:scan.extend(p for p in folder.rglob('*') if p.is_file() and p.suffix in {'.md','.json','.html','.py','.mjs'})
scan.extend(p for p in (R/'scripts').glob('p3*') if p.suffix in {'.py','.mjs'})
for p in scan:
 content=p.read_text('utf-8')
 for lid,text in lyrics.items():
  if text in content:leaks.append({'path':p.relative_to(R).as_posix(),'line_id':lid})
checks['no_full_lyric_lines_in_P3_documents_metadata_code']=not leaks
files=[R/x for x in ['PROJECT_STATUS.md','HANDOFF.md','ART_DIRECTION.md','QUALITY_REPORT.md','README.md','CHANGELOG.md','docs/stage-state.json','docs/p3-gate1-submission.json','story/story-data.json','story/story.md','story/causal-chain.md','story/continuity.md','story/storyboard.md','story/shot-list.md','story/transition-plan.md','assets/LICENSES.md','assets/p3-source-manifest.json','scripts/p3_art.py','scripts/serve_gate1.py','art/p3-r1/review/index.html','art/p3-r1/review/browser-qa.json','art/p3-r1/manifest.json','analysis/p3-gate-audit/final-visual-review.md']]
receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'client_date':'2026-11-04','scope':'P3 creative/static submission checks, user GATE-L preservation, browser and original-source protection. No artistic or animation approval.', 'all_pass':all(checks.values()),'checks':checks,'lyric_storage_leaks':leaks,'protected_inputs':source,'old_files':len(old_after),'png_checks':png_checks,'indexed_asset_checks':sprite_checks,'artifacts':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in files],'gate1_approved':False,'review_url':'http://127.0.0.1:8776/','remaining_P4_requirements':['Formal full-story keyframes/contact sheet','Character action strips and 30fps tests','15-30s representative animation and independent opening preview','Human silent-view reading and real motion/prop continuity verification']}
fresh(O/'final-validation.json',receipt)
print(json.dumps({'all_pass':receipt['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'old_files':len(old_after),'static_pngs':len(png_checks),'lyric_leaks':leaks},ensure_ascii=False));assert receipt['all_pass']
