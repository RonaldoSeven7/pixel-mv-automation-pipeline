"""Shot-content caches, native base pass, caption pass and one full-song mux."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,hashlib,inspect,json,math,subprocess,os,time,ast
from PIL import Image
import p5_engine as P
from p4_render import FF,PROBE,sha,decode_ok,probe,run
R=P.R;OUT=R/'render/p5-r1';OUT.mkdir(parents=True,exist_ok=True)
PY=Path(r'D:\codex\runtimes\python-envs\music-mv\Scripts\python.exe')
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def digest(d):return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def guard():
 state=read(R/'docs/stage-state.json')
 assert state['gates']['GATE-2']['approved'] and state['production_defaults']['grid']==[384,216,5], 'P5 requires explicit GATE-2 and locked grid'
def part_dependencies(path,sid):
 text=path.read_text('utf-8');tree=ast.parse(text);functions={n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
 handler=('_S' if path.name=='p5_part_a.py' else '_s')+sid[1:];pending=['render',handler];found={}
 while pending:
  name=pending.pop()
  if name in found:continue
  node=functions[name];found[name]=ast.get_source_segment(text,node)
  pending.extend(c.func.id for c in ast.walk(node) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id in functions and c.func.id not in found)
 constants=[]
 for node in tree.body:
  if isinstance(node,ast.Assign) and not any(isinstance(t,ast.Name) and t.id in ['FUNCTIONS','_FUN'] for t in node.targets):constants.append(ast.get_source_segment(text,node))
 return {'functions':found,'module_constants':constants,'handler':handler}
def source_id(s):
 module='p5_part_a.py' if 2<=int(s['id'][1:])<=13 else 'p5_part_b.py' if s['id'] not in ['S01','S19','S20','S21'] else None
 paths=[R/'scripts'/f for f in ['p3_art.py','p4_character.py','p4_engine.py']]+[R/'assets/fonts/Cubic_11.ttf']
 # Caption-only changes do not invalidate the expensive native action pass.
 raw_functions=['background','bounds','shot_at','phase','boxes_from_actors','raw_frame']
 payload={'shot':s,'frames':list(P.bounds(s)),'shared_sources':{p.name:sha(p) for p in paths},'raw_functions':{n:inspect.getsource(getattr(P,n)) for n in raw_functions},'environment':P.ENV[s['scene_id']],'fps':30,'part_dependencies':part_dependencies(R/'scripts'/module,s['id']) if module else None}
 return digest(payload),payload
def verify_base(receipt):
 try:
  rows=read(R/receipt['metadata'])
  return len(rows)==receipt['frame_count'] and sha(R/receipt['metadata'])==receipt['metadata_sha256'] and all((R/m['base_file']).is_file() and sha(R/m['base_file'])==m['base_file_sha256'] for m in rows)
 except (OSError,KeyError,ValueError):return False
def base_shot(s):
 guard();fp,inputs=source_id(s);folder=OUT/'base-cache'/s['id']/fp[:16];receipt_path=folder/'receipt.json';folder.mkdir(parents=True,exist_ok=True)
 if receipt_path.exists():
  old=read(receipt_path)
  if old['fingerprint']==fp and verify_base(old):print(s['id']+': native cache verified',flush=True);return old
 # Migrate the first pass only when the saved original module proves that the
 # selected handler and its complete local call graph have not changed.
 for prior in (OUT/'base-cache'/s['id']).glob('*/receipt.json'):
  old=read(prior);oldinputs=old.get('inputs',{});oldshared=dict(oldinputs.get('shared_sources',{}));module=next((n for n in oldshared if n.startswith('p5_part_')),None);module_sha=oldshared.pop(module,None)
  if 'part_dependencies' in oldinputs:continue
  unchanged=all(oldinputs.get(k)==inputs.get(k) for k in ['shot','frames','raw_functions','environment','fps']) and oldshared==inputs['shared_sources']
  if module:
   original=R/'scripts/history/p5-first-base'/module
   unchanged=unchanged and original.is_file() and sha(original)==module_sha and part_dependencies(original,s['id'])==inputs['part_dependencies']
  if unchanged and verify_base(old):
   result={**old,'fingerprint':fp,'inputs':inputs,'migrated_from':prior.relative_to(R).as_posix(),'migration_proof':'Common inputs and selected function dependency graph identical to saved frozen module'};save(receipt_path,result);print(s['id']+': unchanged action graph, saved raster cache reused',flush=True);return result
 start,end=P.bounds(s);rows=[];t0=time.monotonic();native=folder/'native';native.mkdir(exist_ok=True);palette=set(P.MASTER)
 for n in range(start,end):
  im,m=P.raw_frame(n);colours={c for _,c in im.getcolors(100000)}
  if colours-palette:raise RuntimeError(f'{s["id"]}/{n}: non-master pixels {colours-palette}')
  p=native/f'{n:06d}.png';im.save(p);m['base_native_sha256']=hashlib.sha256(im.tobytes()).hexdigest();m['base_file']=p.relative_to(R).as_posix();m['base_file_sha256']=sha(p);rows.append(m)
 assert source_id(s)[0]==fp, 'Source changed during render; preserve incomplete cache, rerun after source stabilizes'
 meta=folder/'frame-metadata.json';save(meta,rows);receipt={'shot_id':s['id'],'fingerprint':fp,'inputs':inputs,'start_frame':start,'end_frame_exclusive':end,'frame_count':end-start,'native_dir':native.relative_to(R).as_posix(),'metadata':meta.relative_to(R).as_posix(),'metadata_sha256':sha(meta),'seconds':round(time.monotonic()-t0,3)};save(receipt_path,receipt)
 print(json.dumps({'base_done':s['id'],'frames':len(rows),'seconds':receipt['seconds']},ensure_ascii=False),flush=True);return receipt
def base(selected,workers):
 if workers==1:records=[base_shot(s) for s in selected]
 else:
  def job(s):
   cmd=[str(PY),'-B','-X','utf8',str(Path(__file__).resolve()),'--base','--shots',s['id'],'--workers','1'];p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace')
   print(p.stdout,flush=True)
   if p.returncode:raise RuntimeError(p.stderr[-6000:])
  with ThreadPoolExecutor(max_workers=workers) as ex:
   futures=[ex.submit(job,s) for s in selected]
   for f in as_completed(futures):f.result()
  records=[read(OUT/'base-cache'/s['id']/source_id(s)[0][:16]/'receipt.json') for s in selected]
 if len(selected)==28:
  records.sort(key=lambda r:r['start_frame']);save(OUT/'base-current.json',{'records':records,'total_frames':sum(r['frame_count'] for r in records),'fps':30,'scope':'native action pass, no captions'})
 return records
def compose():
 guard();index=read(OUT/'base-current.json');allrows=[m for r in index['records'] for m in read(R/r['metadata'])];assert [m['index'] for m in allrows]==list(range(P.COUNT))
 plan=P.subtitle_plan(allrows);save(OUT/'subtitle-plan.json',plan)
 capsource={n:inspect.getsource(getattr(P,n)) for n in ['line_at','caption_layer','caption_style','collision','subtitle_plan','add_caption']};units=[];full=[];frames=[];baseframes=[]
 for base_rec in index['records']:
  sid=base_rec['shot_id'];lineplan={k:v for k,v in plan.items() if k.startswith(sid+':')};fp=digest({'base':base_rec['fingerprint'],'plan':lineplan,'caption_sources':capsource,'lyrics':sha(R/'analysis/lyrics.txt'),'timing':sha(R/'analysis/word-timing.json'),'codec':'H264 High CRF17 yuv420p nearest5 fps30'});folder=OUT/'shot-cache'/sid/fp[:16];folder.mkdir(parents=True,exist_ok=True);receipt_path=folder/'receipt.json'
  cached=False
  if receipt_path.exists():
   old=read(receipt_path)
   if old['fingerprint']==fp and (R/old['video']).exists() and sha(R/old['video'])==old['video_sha256'] and decode_ok(R/old['video']):
    rows=read(R/old['metadata']);cached=all((R/m['native_file']).exists() and sha(R/m['native_file'])==m['native_file_sha256'] for m in rows)
  if cached:receipt=old;print(sid+': encoded cache verified',flush=True)
  else:
   native=folder/'native';native.mkdir(exist_ok=True);video=folder/'video.mp4';partial=folder/'video.partial.mp4';rows=[]
   cmd=[str(FF),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','384x216','-r','30','-i','-','-an','-vf','scale=1920:1080:flags=neighbor','-c:v','libx264','-profile:v','high','-preset','fast','-crf','17','-pix_fmt','yuv420p','-threads','2','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(partial)]
   p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
   try:
    for m in read(R/base_rec['metadata']):
     im=Image.open(R/m['base_file']).convert('RGB');im,m=P.add_caption(im,m,plan);n=m['index'];dest=native/f'{n:06d}.png';im.save(dest);m['native_file']=dest.relative_to(R).as_posix();m['native_file_sha256']=sha(dest);m['native_sha256']=hashlib.sha256(im.tobytes()).hexdigest();rows.append(m);p.stdin.write(im.tobytes())
    p.stdin.close();err=p.stderr.read().decode('utf-8','replace');rc=p.wait()
    if rc:raise RuntimeError(err)
   except BaseException:
    if p.poll() is None:p.terminate()
    raise
   assert decode_ok(partial);partial.replace(video);meta=folder/'frame-metadata.json';save(meta,rows);receipt={'shot_id':sid,'fingerprint':fp,'frame_count':len(rows),'video':video.relative_to(R).as_posix(),'video_sha256':sha(video),'metadata':meta.relative_to(R).as_posix(),'base_fingerprint':base_rec['fingerprint']};save(receipt_path,receipt);print(json.dumps({'encoded_done':sid,'frames':len(rows)}),flush=True)
  units.append(receipt);full.extend(rows);frames.extend({'index':m['index'],'file':m['native_file']} for m in rows);baseframes.extend({'index':m['index'],'file':m['base_file']} for m in rows)
 save(OUT/'shot-current.json',{'records':units,'total_frames':len(full),'fps':30});save(OUT/'frame-metadata.json',full);save(OUT/'native-frames-index.json',{'frames':frames});save(OUT/'base-frames-index.json',{'frames':baseframes});return units
def finalize():
 guard();shots=read(OUT/'shot-current.json');assert shots['total_frames']==P.COUNT
 key=digest({'shots':[(r['shot_id'],r['video_sha256']) for r in shots['records']],'audio_source':sha(R.parent/'song.mp3'),'gain':19,'frames':P.COUNT,'fps':30});folder=OUT/'versions'/key[:16];folder.mkdir(parents=True,exist_ok=True);video=folder/'picture.mp4';listing=folder/'shots.txt'
 listing.write_text(''.join("file '"+str((R/r['video']).resolve()).replace('\\','/').replace("'","'\\''")+"'\n" for r in shots['records']),'utf-8')
 run([FF,'-v','error','-y','-f','concat','-safe','0','-i',listing,'-c:v','copy','-an','-movflags','+faststart',video]);assert decode_ok(video)
 info=probe(video);assert int(info['streams'][0]['nb_frames'])==P.COUNT
 variants={}
 for level,gain in [('gain19',19),('original-level',0)]:
  dest=folder/f'mv-r1-{level}.mp4';cmd=[FF,'-v','error','-y','-i',video,'-i',R.parent/'song.mp3','-map','0:v:0','-map','1:a:0','-c:v','copy','-af',f'volume={gain}dB','-c:a','aac','-b:a','256k','-ar','44100','-t',f'{P.COUNT/30:.9f}','-movflags','+faststart',dest];run(cmd);assert decode_ok(dest);variants[level]={'file':dest.relative_to(R).as_posix(),'sha256':sha(dest),'gain_db':gain,'probe':probe(dest),'ffmpeg_command':list(map(str,cmd))}
 srt=folder/'lyrics.srt'
 with srt.open('wb') as f:f.write((R/'analysis/lyrics.srt').read_bytes())
 result={'stage':'P5','gate':'GATE-3','approved':False,'duration':P.COUNT/FPS if (FPS:=30) else None,'audio_source_duration':P.DURATION,'frames':P.COUNT,'fps':30,'grid':[384,216,5],'variants':variants,'file':variants['gain19']['file'],'original_file':variants['original-level']['file'],'picture':video.relative_to(R).as_posix(),'srt':srt.relative_to(R).as_posix(),'frame_metadata':'render/p5-r1/frame-metadata.json','native_frames_index':'render/p5-r1/native-frames-index.json','base_frames_index':'render/p5-r1/base-frames-index.json','shots':'render/p5-r1/shot-current.json','subtitle_plan':'render/p5-r1/subtitle-plan.json','audio_rule':'One continuous source song mux. Pure linear gain only; no compression/limiting/EQ/tempo/pitch changes. Original-level version shares exact encoded video stream.'};save(folder/'receipt.json',result);save(OUT/'current.json',result);print(json.dumps({'full_first_cut':result['file'],'frames':P.COUNT,'duration':result['duration'],'gate3_approved':False}),flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',action='store_true');ap.add_argument('--compose',action='store_true');ap.add_argument('--finalize',action='store_true');ap.add_argument('--assets',action='store_true');ap.add_argument('--all',action='store_true');ap.add_argument('--shots',default='');ap.add_argument('--workers',type=int,default=1);a=ap.parse_args();guard()
 if a.assets:save(R/'assets/scenes/p5-r1/manifest.json',P.make_scene_assets())
 if a.base or a.all:base([s for s in P.SHOTS if not a.shots or s['id'] in a.shots.split(',')],a.workers)
 if a.compose or a.all:compose()
 if a.finalize or a.all:finalize()
