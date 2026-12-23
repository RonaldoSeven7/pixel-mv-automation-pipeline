"""P1 continuous frames, transition contacts and standalone descriptive plots."""
from pathlib import Path
import json,subprocess,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from p1_reference_prepare import sheet
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p1-reference';FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
m=read(O/'metrics.json');color=read(O/'color-series.json')['frames'];ev=m['scene_detection']['clustered_events'];target=O/'details/frames';target.mkdir(exist_ok=True)
groups={
 'opening':list(range(0,31,3)),
 'iris':list(range(480,511,3)),
 'walk':list(range(4050,4074)),
 'gesture':list(range(4770,4801,3)),
 'ending':list(range(7914,7969,6))+[8076,8090,8095],
 'transitions':[n for x in ev for n in [max(0,x['frame']-5),x['frame'],min(8095,x['frame']+5)]]}
frames=sorted({n for ns in groups.values() for n in ns});logs=[]
# Bound the select-expression depth; a single long sum exceeds FFmpeg's parser limit.
for offset in range(0,len(frames),60):
 expr='+'.join(f'eq(n\\,{n})' for n in frames[offset:offset+60])
 cmd=[str(FF/'ffmpeg.exe'),'-v','error','-n','-i',str(R.parent/'cankao.mp4'),'-vf',f'crop=2312:1294:86:0,select={expr},scale=1156:648:flags=neighbor','-fps_mode','passthrough',str(target/f'b{offset:04d}-%04d.png')]
 p=subprocess.run(cmd,capture_output=True);logs.append({'command':cmd,'exit_code':p.returncode,'stderr':p.stderr.decode('utf-8','replace')});p.check_returncode()
save(O/'logs/details-extraction-batched.json',logs)
paths=sorted(target.glob('b*.png'));assert len(paths)==len(frames);mp=dict(zip(frames,paths))
save(O/'details/frame-index.json',{'sampling':'Exact source frame numbers at 30fps, cropped before nearest resize to 1156x648; no interpolation in time.','frames':[{'frame':n,'time_s':n/30,'file':str(mp[n].relative_to(R))} for n in frames],'groups':groups})
names={'opening':'开头连续帧：短标题与聊天界面进入','iris':'虹膜转场连续帧：裁切后、每0.1秒','walk':'街道行走：连续24个源帧（30fps）','gesture':'双人站立与持物：每0.1秒（表演密度核对）','ending':'结尾收束与最后编码帧'}
for key in names:
 ns=groups[key];sheet([mp[n] for n in ns],O/'details'/(key+'.jpg'),384,4,[f'{n/30:07.3f}s / f{n}' for n in ns],names[key])
for k in range(0,len(ev),12):
 ns=groups['transitions'][k*3:(k+12)*3];sheet([mp[n] for n in ns],O/'details'/f'transitions-{k//12+1:02d}.jpg',384,6,[f'{n/30:07.3f}s / f{n}' for n in ns],f'变化事件前/中/后 · {k+1}–{min(k+12,len(ev))} · 阈值0.25')
overview_ns=[0,16.5,22,25,29,40,44,49,60,70,77,90,99,104,107,110,116,120,125,128,136,141,143,151,157.5,160,168,179,184,190,200,207,216,224,229,239,241,246,253,259,266,269.5]
sheet([O/'samples'/f'ref-{round(t*2)+1:04d}.png' for t in overview_ns],A/'reference-overview.jpg',384,6,[f'{t:06.1f}s' for t in overview_ns],'参考结构与色彩概览 · 仅分析，不作新片设计')
# Synchrony is a descriptive comparison against unverified beat candidates.
audio=read(O/'audio/reference-audio-rhythm.json');beats=np.array(audio['beat_track']['beats_s']);dist=[float(np.min(abs(beats-x['time_s']))) for x in ev]
sync={'tempo_candidate_bpm':audio['beat_track']['tempo_bpm'],'events':[{**x,'nearest_beat_distance_s':d} for x,d in zip(ev,dist)],'within_008_count':sum(d<=.08 for d in dist),'within_015_count':sum(d<=.15 for d in dist),'count':len(ev),'median_distance_s':float(np.median(dist)),'warning':'Events are threshold frames inside transitions; beats are automatic and may represent double-time pulse. These counts are not listener-confirmed sync rates or a remake beat map.'};save(O/'beat-event-comparison.json',sync)
# Readable standalone charts with explicit axes; no plotting dependency installed.
W=1600;bg='#f7f5ef';ink='#26333c';grid='#d5d8d6';im=Image.new('RGB',(W,1200),bg);d=ImageDraw.Draw(im)
d.text((70,28),'参考片色彩与剪辑变化 · 裁切后每 0.5 秒采样',font=font(30),fill=ink)
d.text((70,72),'V 为 HSV 明度；S 为饱和度。冷暖为明确口径的算法分类，非感知色温测量。',font=font(20),fill=ink)
left,right=110,1530;duration=269.866667
def panel(y,title,series,threshold=None):
 top=y+42;bottom=y+225;d.text((70,y),title,font=font(23),fill=ink)
 for value in [0,.25,.5,.75,1]:
  yy=bottom-value*(bottom-top);d.line((left,yy,right,yy),fill=grid,width=1);d.text((50,yy-11),f'{value:.2f}',font=font(16),fill=ink)
 for values,col in series:
  pts=[(left+i*.5/duration*(right-left),bottom-v*(bottom-top)) for i,v in enumerate(values)];d.line(pts,fill=col,width=3)
 if threshold is not None:
  yy=bottom-threshold*(bottom-top)
  for x in range(left,right,16):d.line((x,yy,x+7,yy),fill='#9c6746',width=2)
 for t in range(0,271,30):
  x=left+t/duration*(right-left);d.text((x-20,bottom+7),f'{t//60}:{t%60:02}',font=font(16),fill=ink)
 return bottom
panel(115,'明度 V（蓝线）· 虚线为偏亮门槛 0.45',[([r['mean_v'] for r in color],'#456f93')],.45)
panel(405,'饱和度 S（绿线）',[([r['mean_s'] for r in color],'#448372')])
panel(695,'色相权重：暖色（赭）与冷色（蓝）',[([r['warm_weight_share'] for r in color],'#b67540'),([r['cool_weight_share'] for r in color],'#456f93')])
d.text((70,990),'帧分类时间带：暖 / 冷 / 混合；细竖线是35个聚合变化事件',font=font(23),fill=ink)
for r in color:
 x=left+r['time_s']/duration*(right-left);d.rectangle((x,1035,x+(right-left)/540+1,1080),fill={'warm':'#b67540','cool':'#456f93','mixed':'#b4b2a5'}[r['category']])
for e in ev:
 x=left+e['time_s']/duration*(right-left);d.line((x,1020,x,1090),fill=ink,width=1)
d.text((70,1120),'540 帧；取源帧 n=15k；先裁切 2312×1294，再最近邻采样 578×324。',font=font(20),fill=ink)
im.save(O/'plots/color-timeline.png')
im=Image.new('RGB',(1600,850),bg);d=ImageDraw.Draw(im);d.text((70,30),'检测变化事件间隔分布 · 不等同于正式分镜时长',font=font(30),fill=ink)
intervals=m['scene_detection']['intervals_s'];bins=[0,2,4,8,12,20,float('inf')];counts=[sum(a<=x<b for x in intervals) for a,b in zip(bins,bins[1:])];labels=['<2秒','2–4秒','4–8秒','8–12秒','12–20秒','≥20秒'];ma=max(counts)
for j in range(0,ma+1,2):
 y=640-j/ma*460;d.line((110,y,1510,y),fill=grid);d.text((65,y-12),str(j),font=font(18),fill=ink)
for i,(n,lab) in enumerate(zip(counts,labels)):
 x=160+i*220;y=640-n/ma*460;d.rectangle((x,y,x+130,640),fill='#456f93');d.text((x+55,y-36),str(n),font=font(24),fill=ink);d.text((x+10,665),lab,font=font(21),fill=ink)
d.text((70,737),f'35个聚合变化事件 / 36段；平均 {np.mean(intervals):.2f}s，中位 {np.median(intervals):.2f}s。',font=font(23),fill=ink)
d.text((70,780),'FFmpeg scene>0.25，共77个阈值帧；相邻≤0.5秒聚合。缓慢溶解/虹膜可漏检。',font=font(20),fill=ink);im.save(O/'plots/event-intervals.png')
print(json.dumps({'detail_frames':len(frames),'sync':{k:v for k,v in sync.items() if k!='events'},'distribution_counts':counts},ensure_ascii=False))
