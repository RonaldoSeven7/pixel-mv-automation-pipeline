"""P1 reference-only measurements. Source and old project stay read-only."""
from pathlib import Path
from datetime import datetime, timezone
import json,subprocess,sys,os,re,hashlib,time
from PIL import Image,ImageDraw,ImageFont
import numpy as np

R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p1-reference';SRC=R.parent/'cankao.mp4'
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['TEMP']=os.environ['TMP']=r'D:\codex\cache\music-mv\temp'
CROP='2312:1294:86:0'
def save(p,d):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def command(name,args,binary=False):
 cmd=[str(x) for x in args];t=time.monotonic();v=subprocess.run(cmd,cwd=O,capture_output=True)
 save(O/'logs'/(name+'.json'),{'command':cmd,'cwd':str(O),'seconds':round(time.monotonic()-t,3),'returncode':v.returncode,'stdout':({'bytes':len(v.stdout),'sha256':hashlib.sha256(v.stdout).hexdigest()} if binary else v.stdout.decode('utf-8','replace')),'stderr':v.stderr.decode('utf-8','replace')})
 v.check_returncode();return v.stdout
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def sheet(paths,dest,width,cols,labels,title):
 h=round(width*1294/2312);labelh=26;top=44
 im=Image.new('RGB',(cols*width,top+((len(paths)+cols-1)//cols)*(h+labelh)),(23,29,35));d=ImageDraw.Draw(im);d.text((12,8),title,font=font(22),fill='#e3e7dd')
 for i,p in enumerate(paths):
  x=i%cols*width;y=top+i//cols*(h+labelh)
  with Image.open(p) as z:im.paste(z.convert('RGB').resize((width,h),Image.Resampling.LANCZOS),(x,y))
  d.text((x+7,y+h+2),labels[i],font=font(16),fill='#e4c98c')
 im.save(dest)

def prep():
 for d in ['logs','samples','full-frames','sheets','details','plots']:(O/d).mkdir(parents=True,exist_ok=True)
 approval={'recorded_local_date':'2026-11-02','exact_user_reply':'采用清单，进入 P1（推荐）','scope':'P0 nine-module reuse/refactor/replace list accepted; proceed P1; no creative gates approved.'}
 save(R/'docs/p0-reuse-approval.json',approval)
 state=json.loads((R/'docs/stage-state.json').read_text('utf-8'));state.update(current_stage='P1',p0_reuse_decisions='approved_by_user',p1_status='in_progress',next_stage='P1 reference analysis; P2 afterwards, GATE-L before story finalization')
 (R/'docs/stage-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n','utf-8')
 info=json.loads(command('probe',[FF/'ffprobe.exe','-v','error','-show_streams','-show_format','-of','json',SRC]));save(O/'probe.json',info)
 # Check full audio/video decode, not merely metadata.
 command('full-decode',[FF/'ffmpeg.exe','-v','error','-xerror','-i',SRC,'-map','0:v:0','-map','0:a:0','-f','null','-'])
 # Sample unscaled frames to establish active border geometry and pixel clusters.
 ns=[0,300,750,1800,3000,4500,6000,7500,8095]
 ex='+'.join(f'eq(n\\,{n})' for n in ns)
 command('uncropped-inspection',[FF/'ffmpeg.exe','-v','error','-n','-i',SRC,'-vf',f'select={ex}','-fps_mode','passthrough',O/'full-frames/uncropped-%02d.png'])
 evidence=[]
 for p,n in zip(sorted((O/'full-frames').glob('uncropped-*.png')),ns):
  with Image.open(p) as im:
   ar=np.array(im.convert('RGB'));v=ar.max(axis=2);cols=(v>20).mean(axis=0);rows=(v>20).mean(axis=1)
   xx=np.flatnonzero(cols>.05);yy=np.flatnonzero(rows>.05)
   evidence.append({'frame':n,'time_s':n/30,'nonblack_5percent_bounds':[int(xx[0]),int(yy[0]),int(xx[-1])+1,int(yy[-1])+1] if len(xx) and len(yy) else None,'left86_mean':float(ar[:,:86].mean()),'right72_mean':float(ar[:,2398:].mean()),'bottom4_mean':float(ar[1294:].mean())})
   im.crop((86,0,2398,1294)).save(O/'full-frames'/f'crop-f{n:04d}.png')
 save(O/'crop-check.json',{'crop':CROP,'bounds':[86,0,2398,1294],'method':'Nine original-size frames, brightness>20 in >5% of each row/column. Dark content and final fade can shrink detected bounds; user crop retained after visual inspection.','frames':evidence})
 command('halfsecond-samples',[FF/'ffmpeg.exe','-v','error','-n','-i',SRC,'-vf',f'crop={CROP},select=not(mod(n\\,15)),scale=578:324:flags=neighbor','-fps_mode','passthrough',O/'samples/ref-%04d.png'])
 # Scene score on full cropped picture; this threshold matches v3 stated method.
 command('scene-score-025',[FF/'ffmpeg.exe','-v','info','-i',SRC,'-vf',f"crop={CROP},select=gt(scene\\,0.25),metadata=print:file=scene-score-025.txt",'-an','-fps_mode','passthrough','-f','null','-'])
 # Independently measure per-frame luma movement at a small, declared resolution.
 raw=command('motion-gray',[FF/'ffmpeg.exe','-v','error','-i',SRC,'-vf',f'crop={CROP},scale=240:134:flags=area,format=gray','-an','-f','rawvideo','-'],binary=True)
 arr=np.frombuffer(raw,np.uint8).reshape(-1,134,240).astype(np.int16);diff=np.abs(np.diff(arr,axis=0)).mean(axis=(1,2));lum=arr.mean(axis=(1,2));np.savez_compressed(O/'motion-series.npz',diff=diff,luma=lum)
 save(O/'decode-and-sampling.json',{'video_frames_decoded':len(arr),'sample_stride_frames':15,'sample_fps':2,'source_fps':30,'expected_samples':540,'actual_samples':len(list((O/'samples').glob('*.png'))),'crop_before_scale':CROP,'sample_resolution':[578,324]})
 print('P1 extraction done',flush=True)

def analyze():
 paths=sorted((O/'samples').glob('ref-*.png'));assert len(paths)==540
 rows=[]
 for i,p in enumerate(paths):
  with Image.open(p) as im:
   hsv=np.array(im.convert('HSV')).astype(float)/255;rgb=np.array(im.convert('RGB')).astype(float)/255
  h=hsv[:,:,0]*360;s=hsv[:,:,1];v=hsv[:,:,2];weight=s*(v>.08);den=weight.sum()
  warm=((h<=70)|(h>=330));cool=(h>=150)&(h<=300)
  w=float((weight*warm).sum()/den) if den else 0;c=float((weight*cool).sum()/den) if den else 0
  category='warm' if w>=.5 and w-c>=.1 else 'cool' if c>=.5 and c-w>=.1 else 'mixed'
  rb=float((rgb[:,:,0]-rgb[:,:,2]).mean())
  rows.append({'frame':i*15,'time_s':i*.5,'mean_v':float(v.mean()),'mean_s':float(s.mean()),'warm_weight_share':w,'cool_weight_share':c,'category':category,'mean_r_minus_b':rb})
 save(O/'color-series.json',{'method':'Sample frame n=15*k, crop first, nearest 578x324; PIL HSV 8-bit. Warm hue [0,70] or [330,360), cool [150,300], weighted by saturation for V>0.08; dominant iff >=50% weighted share and 10 percentage-point lead. Mixed includes neutral. Mean V is HSV value, not perceptual luminance.','frames':rows})
 text=(O/'scene-score-025.txt').read_text('utf-8');times=[]
 for m in re.finditer(r'pts_time:([\d.]+)\s+lavfi.scene_score=([\d.]+)',text):times.append({'time_s':float(m[1]),'score':float(m[2]),'frame':round(float(m[1])*30)})
 duration=8096/30
 groups=[]
 for e in times:
  if groups and e['time_s']-groups[-1][-1]['time_s']<=.5:groups[-1].append(e)
  else:groups.append([e])
 events=[max(g,key=lambda e:e['score']) for g in groups]
 lengths=np.diff([0]+[x['time_s'] for x in events]+[duration])
 summary={'sample_count':540,'duration_s':duration,'mean_v':float(np.mean([x['mean_v'] for x in rows])),'mean_s':float(np.mean([x['mean_s'] for x in rows])),'v_below_030_pct':100*sum(x['mean_v']<.3 for x in rows)/540,'v_030_to_045_pct':100*sum(.3<=x['mean_v']<=.45 for x in rows)/540,'v_above_045_pct':100*sum(x['mean_v']>.45 for x in rows)/540,'color_category_pct':{a:100*sum(x['category']==a for x in rows)/540 for a in ['warm','cool','mixed']},'sensitivity_rgb_delta002_pct':{'warm':100*sum(x['mean_r_minus_b']>.02 for x in rows)/540,'cool':100*sum(x['mean_r_minus_b']<-.02 for x in rows)/540},'scene_detection':{'threshold':.25,'raw_events':times,'cluster_window_s':.5,'clustered_events':events,'intervals_s':lengths.tolist(),'interval_mean':float(lengths.mean()),'interval_median':float(np.median(lengths)),'interval_min':float(lengths.min()),'interval_max':float(lengths.max()),'limits':'Threshold crossings, not a complete shot list. Iris/wipes may split or be missed; human annotations are authoritative for narrative changes.'}}
 save(O/'metrics.json',summary)
 labels=[f'{i*.5:06.1f}s / f{i*15:04d}' for i in range(540)]
 sheet(paths,A/'reference-contact-sheet.png',240,8,labels,'参考全片 · 裁切后每0.5秒 · 540帧（放大查看）')
 for start in range(0,540,48):
  sheet(paths[start:start+48],O/'sheets'/f'contact-{start//48+1:02d}.jpg',384,6,labels[start:start+48],f'参考视频 · {start*.5:.1f}–{min(539,start+47)*.5:.1f}s · 每0.5秒')
 print(json.dumps({k:v for k,v in summary.items() if k!='scene_detection'},ensure_ascii=False));print('scene events',len(times),'clustered',len(events));print([x['time_s'] for x in events])

if __name__=='__main__':{'extract':prep,'analyze':analyze}[sys.argv[1]]()
