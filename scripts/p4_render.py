"""Render P4 keyframes and two bounded previews; never render the full film."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib,subprocess,time,shutil
from PIL import Image,ImageDraw
import p4_engine as E
from p3_art import text,C,MASTER
R=Path(__file__).resolve().parents[1];OUT=R/'render/p4-r1';ART=R/'art/p4-r1';AN=R/'analysis/p4-render'
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe');PROBE=FF.with_name('ffprobe.exe')
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def fingerprints():
 paths=[R/'scripts'/p for p in ['p3_art.py','p4_engine.py','p4_character.py','p4_render.py']]+[R/p for p in ['story/p4-r1/shots.json','analysis/lyrics.txt','analysis/lyrics.srt','analysis/word-timing.json','assets/fonts/Cubic_11.ttf']]+[R.parent/'song.mp3']
 return [{'path':str(p),'sha256':sha(p)} for p in paths]
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf-8',errors='replace')
 if p.returncode:raise RuntimeError(p.stderr[-6000:])
 return p.stdout,p.stderr
def probe(p):return json.loads(run([PROBE,'-v','error','-show_streams','-show_format','-of','json',p])[0])
def decode_ok(p):
 r=subprocess.run([str(FF),'-v','error','-i',str(p),'-f','null','-'],capture_output=True)
 return r.returncode==0 and not r.stderr.strip()
def keyframes():
 root=ART/'storyboard';root.mkdir(parents=True,exist_ok=True);records=[]
 fp=hashlib.sha256(json.dumps(fingerprints(),sort_keys=True).encode()).hexdigest();meta_path=root/'manifest.json'
 if meta_path.exists():
  prev=read(meta_path)
  if prev['fingerprint']==fp and all((R/x['file']).exists() and sha(R/x['file'])==x['sha256'] for x in prev['records']):print('Keyframes verified cache hit');return prev
  root=ART/'storyboard-revisions'/fp[:12];root.mkdir(parents=True,exist_ok=True);meta_path=root/'manifest.json'
 board=Image.new('RGB',(1536,1764),C[4])
 for i,s in enumerate(E.SHOTS):
  im,meta=E.static_keyframe(s);path=root/f"{s['id']}.png";im.save(path);large=root/f"{s['id']}-1080.png";im.resize((1920,1080),Image.Resampling.NEAREST).save(large)
  save(root/f"{s['id']}-metadata.json",meta)
  x=i%4*384;y=i//4*252;board.paste(im,(x,y));text(board,(x+6,y+220),f"{s['id']} {s['start']:.2f}–{s['end']:.2f}s  "+s['shot_size'],C[0],12,outline=None,shadow=False)
  record={'shot_id':s['id'],'time':s['keyframe']['time'],'file':path.relative_to(R).as_posix(),'large':large.relative_to(R).as_posix(),'mode':s['keyframe']['render_mode'],'sha256':sha(path),'metadata':(root/f"{s['id']}-metadata.json").relative_to(R).as_posix()};records.append(record)
 board.save(root/'contact-sheet.png');result={'fingerprint':fp,'records':records,'contact_sheet':(root/'contact-sheet.png').relative_to(R).as_posix(),'count':len(records),'native':[384,216],'output':[1920,1080],'approved':False};save(meta_path,result);save(ART/'storyboard-current.json',result);print(json.dumps({'keyframes':len(records),'contact_sheet':result['contact_sheet']}),flush=True);return result

def mux_original(video,dest,start,duration):
 run([FF,'-v','error','-y','-i',video,'-i',R.parent/'song.mp3','-filter_complex',f'[1:a]atrim=start={start:.8f}:duration={duration:.8f},asetpts=PTS-STARTPTS[a]','-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-ar','44100','-t',f'{duration:.8f}','-movflags','+faststart',dest])

def render_clip(kind):
 assert kind in ['sample','opening'];start=E.PREVIEW_START if kind=='sample' else 0;count=709 if kind=='sample' else 268;duration=count/30
 fpdata={'inputs':fingerprints(),'kind':kind,'start':start,'frames':count,'fps':30,'gain_db':19};fingerprint=hashlib.sha256(json.dumps(fpdata,sort_keys=True).encode()).hexdigest();root=OUT/'cache'/fingerprint[:16]/kind;root.mkdir(parents=True,exist_ok=True);video=root/f'{kind}-gain19.mp4';original=root/f'{kind}-original-level.mp4';receipt=root/'receipt.json'
 if receipt.exists() and video.exists() and original.exists():
  old=read(receipt)
  if old['fingerprint']==fingerprint and sha(video)==old['video_sha256'] and sha(original)==old['original_sha256'] and decode_ok(video) and decode_ok(original):
   save(OUT/f'{kind}-current.json',old);print(f'{kind}: verified content/file/decode cache hit',flush=True);return old
 # A metadata-only directory is not a cache hit. Retain interrupted evidence.
 attempt=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f');partial=root/f'{kind}-{attempt}.partial.mp4';metadata=[];samples=[];native=root/'native';native.mkdir(exist_ok=True)
 cmd=[str(FF),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','384x216','-r','30','-i','-','-i',str(R.parent/'song.mp3'),'-filter_complex',f'[0:v]scale=1920:1080:flags=neighbor[v];[1:a]atrim=start={start:.8f}:duration={duration:.8f},asetpts=PTS-STARTPTS,volume=19dB[a]','-map','[v]','-map','[a]','-frames:v',str(count),'-t',f'{duration:.8f}','-c:v','libx264','-profile:v','high','-preset','fast','-crf','17','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','256k','-ar','44100','-movflags','+faststart',str(partial)]
 process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE);t0=time.monotonic();renderer=E.sample_frame if kind=='sample' else E.opening_frame;palette=set(MASTER);bad=[]
 try:
  for i in range(count):
   im,meta=renderer(i);assert im.size==(384,216) and im.mode=='RGB';cols={v for _,v in im.getcolors(100000)}
   if cols-palette:bad.append(i)
   meta['native_sha256']=hashlib.sha256(im.tobytes()).hexdigest();metadata.append(meta);im.save(native/f'{i:04}.png');process.stdin.write(im.tobytes())
   if i%15==0 or i in [count-1,217,218,219,435,436,437]:samples.append((i,im.copy()))
   if i%150==0:print(json.dumps({'kind':kind,'frame':i,'total':count}),flush=True)
  process.stdin.close();error=process.stderr.read().decode('utf-8','replace');rc=process.wait()
  if rc:raise RuntimeError(error)
 except BaseException:
  if process.poll() is None:process.terminate()
  raise
 if bad:raise RuntimeError(f'Palette violations in frames {bad[:10]}')
 if not decode_ok(partial):raise RuntimeError('Encoded preview failed full decode')
 if video.exists():video.rename(root/f'{kind}-previous-{attempt}.mp4')
 partial.rename(video);mux_original(video,original,start,duration)
 p=probe(video);v=next(x for x in p['streams'] if x['codec_type']=='video');a=next(x for x in p['streams'] if x['codec_type']=='audio');assert v['width']==1920 and v['height']==1080 and v['r_frame_rate']=='30/1' and int(v['nb_frames'])==count and a['sample_rate']=='44100'
 assert abs(float(v['duration'])-float(a['duration']))<=1/30 and decode_ok(original)
 sheet=Image.new('RGB',(4*384,mathceil(len(samples)/4)*240),C[4])
 for j,(i,im) in enumerate(samples):
  x=j%4*384;y=j//4*240;sheet.paste(im,(x,y));text(sheet,(x+6,y+219),f'{i:04} / {start+i/30:.3f}s',C[0],12,outline=None,shadow=False)
 sheet.save(root/'contact-sheet.png');save(root/'frame-metadata.json',metadata)
 out={'kind':kind,'fingerprint':fingerprint,'inputs':fpdata['inputs'],'start':start,'requested_end':E.PREVIEW_END if kind=='sample' else 8.9364,'duration':duration,'frame_count':count,'fps':30,'file':video.relative_to(R).as_posix(),'original_file':original.relative_to(R).as_posix(),'metadata':(root/'frame-metadata.json').relative_to(R).as_posix(),'contact_sheet':(root/'contact-sheet.png').relative_to(R).as_posix(),'native_dir':native.relative_to(R).as_posix(),'video_sha256':sha(video),'original_sha256':sha(original),'probe':p,'full_decode_gain_and_original':True,'native_palette_violations':bad,'render_seconds':round(time.monotonic()-t0,3),'ffmpeg_gain_command':cmd,'audio_rule':'Original source slice, exact start, pure linear +19dB; separate original-level mux shares encoded video stream. No speed/pitch/compression/limiter/EQ.','approved_by_user':False}
 save(receipt,out);save(OUT/f'{kind}-current.json',out);print(json.dumps({'kind':kind,'frames':count,'duration':duration,'file':out['file'],'seconds':out['render_seconds']},ensure_ascii=False),flush=True);return out

def mathceil(x):return -int(-x//1)
if __name__=='__main__':
 state=read(R/'docs/stage-state.json')
 if not state['gates']['GATE-1']['approved'] or state['production_defaults'].get('grid')!=[384,216,5]:raise RuntimeError('GATE-1 and locked 384 grid are required for P4 rendering')
 p=argparse.ArgumentParser();p.add_argument('--keyframes',action='store_true');p.add_argument('--sample',action='store_true');p.add_argument('--opening',action='store_true');args=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);AN.mkdir(parents=True,exist_ok=True)
 if args.keyframes:keyframes()
 if args.opening:render_clip('opening')
 if args.sample:render_clip('sample')
