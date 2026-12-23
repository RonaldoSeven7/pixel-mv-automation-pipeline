"""Extract real encoded frames and quantify limited old-renderer properties."""
from pathlib import Path
import subprocess, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NEW=Path(__file__).resolve().parents[1];OLD=NEW.with_name('泪桥_像素MV');OUT=NEW/'analysis/p0-old-audit';F=OUT/'frames';F.mkdir(exist_ok=True)
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
logs=[]
def run(cmd):
    p=subprocess.run([str(x) for x in cmd],capture_output=True)
    logs.append({'command':[str(x) for x in cmd],'exit_code':p.returncode,'stderr':p.stderr.decode('utf-8','replace')})
    p.check_returncode();return p.stdout
def write(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
def frame(t):
    n=round(t*24);p=F/f'frame-{n:04d}.png'
    if not p.exists():run([FF/'ffmpeg.exe','-v','error','-n','-i',OLD/'mv-r2.mp4','-vf',f'select=eq(n\\,{n})','-frames:v','1',p])
    return p,n/24,n
def sheet(name,times,cols=3,width=480):
    h=round(width*9/16);rows=math.ceil(len(times)/cols);im=Image.new('RGB',(cols*width,rows*(h+34)),(25,30,36));d=ImageDraw.Draw(im);entries=[]
    for i,t in enumerate(times):
        p,actual,n=frame(t);x=(i%cols)*width;y=(i//cols)*(h+34)
        im.paste(Image.open(p).convert('RGB').resize((width,h),Image.Resampling.LANCZOS),(x,y))
        d.text((x+8,y+h+5),f'旧 r2   {actual:07.3f}s   frame {n}',font=font,fill='#e9cf88');entries.append({'requested_s':t,'time_s':actual,'frame_zero_based':n,'path':str(p.relative_to(NEW))})
    im.save(OUT/name);return entries
overview=sheet('audit-overview.jpg',[0,5,14,30.5,34.5,42.5,54,68,78,93.5,109,114.25,121,136,147,166,174,180,192,200,205.5])
transitions=sheet('continuity-detail.jpg',[30.625,30.875,31.125,36.167,36.417,36.667,112,112.125,112.333,114.125,114.20833,114.333,176.9583,177.125,177.333,195.1667,195.2917,195.4167])
opening=sheet('opening-ending.jpg',[0,1.5,4,8.875,187.125,192,195.333,200,205.625])
# Actual encoded one-frame stepping around a head turn and memory boundary.
head=sheet('head-turn-frames.jpg',[33.9583+i/24 for i in range(12)],cols=4,width=384)
# Compare raw Canvas pixels, avoiding H.264 artifacts in grid measurements.
raw=Image.open(OUT/'rerender/smoke-r901/S09-0.png').convert('RGB');a=np.array(raw)
def grid_stats(y0,y1):
    crop=a[y0:y1];cells=crop.reshape((y1-y0)//5,5,384,5,3).transpose(0,2,1,3,4)
    varied=np.any(cells!=cells[:,:,0:1,0:1,:],axis=(2,3,4))
    return {'region':[0,y0,1920,y1],'blocks':int(varied.size),'nonuniform_blocks':int(varied.sum()),'nonuniform_percent':round(100*float(varied.mean()),3)}
grid={'raw_frame':'rerender/smoke-r901/S09-0.png','time_s':40.58,'background_5x5':grid_stats(0,900),'subtitle_band_5x5':grid_stats(935,1040),'interpretation':'5x5 output blocks are constant in background, but not in text. Does not prove base-art pixel cells retain constant width under internal fractional zoom.'}
raw.crop((450,930,1470,1045)).resize((1530,173),Image.Resampling.NEAREST).save(OUT/'subtitle-grid-detail.png')
# Existing per-frame records corroborate visible motion, not a substitute for video.
assembly=json.loads((OLD/'mv-r2.mp4.json').read_text('utf-8'))
summary=[]
for c in assembly['chunks']:
    m=json.loads(Path(c['path']+'.json').read_text('utf-8'));frames=m['frameAudit'];worlds=[f.get('worlds',[]) for f in frames];z=[w.get('zoom') for ws in worlds for w in ws if w.get('zoom') is not None]
    id=m['shotId'];same_count=0;pairs=0;zoom_only=0
    def actor_pose(f):return [{k:a.get(k) for k in ['id','x','y','pose','hands']} for a in f.get('actors',[])]
    for l,r in zip(frames,frames[1:]):
        if not l.get('actors') or not r.get('actors'):continue
        pairs+=1
        if actor_pose(l)==actor_pose(r):
            same_count+=1
            if l.get('worlds')!=r.get('worlds'):zoom_only+=1
    summary.append({'shot':id,'frames':m['frames'],'start_s':frames[0]['time'],'end_s':frames[-1]['time'],'worlds':sorted(set(w.get('kind','?') for ws in worlds for w in ws)),'zoom_min':min(z) if z else None,'zoom_max':max(z) if z else None,'adjacent_actor_pairs':pairs,'identical_actor_pose_pairs':same_count,'same_pose_but_changed_world_camera_pairs':zoom_only})
inputs={}
for name in ['song.mp3','cankao.mp4']:
    inputs[name]=json.loads(run([FF/'ffprobe.exe','-v','error','-show_format','-show_streams','-of','json',NEW.parent/name]))
with Image.open(NEW.parent/'lyrics_sheet.png') as im:im.load();inputs['lyrics_sheet.png']={'width':im.width,'height':im.height,'mode':im.mode,'loaded':True}
write(OUT/'input-readability.json',inputs)
write(OUT/'visual-evidence.json',{'overview':overview,'transitions':transitions,'opening_ending':opening,'head_turn':head,'grid':grid,'motion_summary':summary,'limits':['Static contact sheets are not real-time playback.','Actor equality compares recorded pose geometry only, not entire rendered pixel content.','Old motion threshold cannot separate camera/environment motion from actor motion.']})
write(OUT/'frame-extraction-commands.json',logs)
print(json.dumps({'images':len(list(F.glob('*.png'))),'grid':grid,'motion_shots':len(summary),'varying_zoom_shots':sum(s['zoom_min']!=s['zoom_max'] for s in summary)},ensure_ascii=False))
