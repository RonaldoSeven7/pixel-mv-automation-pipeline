"""Build review figures from the actual current animation; no new creative art."""
from pathlib import Path
import json,math,hashlib
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import p5_engine as P
R=P.R;O=R/'analysis/p5-review';O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def board(items,p,cols=4):
 font=ImageFont.truetype(str(R/'assets/fonts/Cubic_11.ttf'),24);im=Image.new('RGB',(384*cols,244*math.ceil(len(items)/cols)),P.C[4]);d=ImageDraw.Draw(im)
 for j,(label,src) in enumerate(items):
  x=j%cols*384;y=j//cols*244;im.paste(Image.open(src).convert('RGB'),(x,y));d.text((x+5,y+218),label,font=font,fill=P.C[0])
 im.save(p)
current=read(R/'render/p5-r1/current.json');meta=read(R/current['frame_metadata']);native={f['index']:R/f['file'] for f in read(R/current['native_frames_index'])['frames']};base={f['index']:R/f['file'] for f in read(R/current['base_frames_index'])['frames']};story=read(R/'story/story-data.json');shots=[];items=[]
for s in P.SHOTS:
 a,b=P.bounds(s);n=max(a,min(b-1,round(s['keyframe']['time']*30)));record={'id':s['id'],'title':s['title'],'time':n/30,'index':n,'file':native[n].relative_to(R).as_posix(),'reading':s['audience_reading']};shots.append(record);items.append((f'{s["id"]} {n/30:.2f}s',native[n]))
board(items,O/'actual-storyboard.png')
nodes=[];nodeitems=[]
for node in story['narrative_nodes']:
 first=next(s for s in P.SHOTS if s['id']==node['shots'][0]);last=next(s for s in P.SHOTS if s['id']==node['shots'][-1]);indices=[round((first['start']+(first['end']-first['start'])*.25)*30),round((last['start']+(last['end']-last['start'])*.8)*30)]
 nodes.append({**node,'actual_frame_indices':indices,'no_external_blind_test':True});nodeitems.extend((node['id']+f' {n/30:.2f}s',base[n]) for n in indices)
board(nodeitems,O/'silent-story.png',2)
for i in range(3):board(nodeitems[i*8:i*8+8],O/f'silent-story-{i+1}.png',2)
save(O/'narrative-nodes-actual.json',{'nodes':nodes,'scope':'Actual no-caption frames for director review; written reading not proof of human comprehension'})
# Curves: fixed interval colours and actual RGB difference on the same samples.
col=read(O/'color-series.json')['frames'];differences=[];previous=None
for row in col:
 n=row.get('frame',row.get('index'));a=np.asarray(Image.open(native[n]).convert('RGB')).astype(float)
 differences.append(0 if previous is None else float(np.mean(np.abs(a-previous))/255));previous=a
font=ImageFont.truetype(str(R/'assets/fonts/Cubic_11.ttf'),24);small=ImageFont.truetype(str(R/'assets/fonts/Cubic_11.ttf'),12);plot=Image.new('RGB',(1536,1120),P.C[4]);d=ImageDraw.Draw(plot);left,right=100,1480
series=[('HSV value V',[(r['mean_v'] for r in col)],['#81533d']),('Saturation S',[(r['mean_s'] for r in col)],['#3d645b']),('Warm / cool saturation weight',[(r['warm_weight_share'] for r in col),(r['cool_weight_share'] for r in col)],['#bd8661','#526c79']),('Actual half-second RGB difference',[(v for v in differences)],['#55605a'])]
for j,(label,curves,colors) in enumerate(series):
 top=52+j*254;bottom=top+180;d.text((left,top-32),label,font=font,fill=P.C[0]);maximum=1 if j<3 else max(.05,max(differences));d.line((left,top,left,bottom,right,bottom),fill=P.C[1],width=2)
 for v in [0,.25,.5,.75,1]:
  yy=round(bottom-v*(bottom-top));d.line((left,yy,right,yy),fill=P.C[3]);d.text((22,yy-10),f'{v*maximum:.2f}',font=small,fill=P.C[0])
 for curve,color in zip(curves,colors):
  values=list(curve);points=[(round(left+r['time_s']/P.DURATION*(right-left)),round(bottom-v/maximum*(bottom-top))) for r,v in zip(col,values)];d.line(points,fill=color,width=3)
 for s in P.SHOTS:
  x=round(left+s['start']/P.DURATION*(right-left));d.line((x,bottom,x,bottom+6),fill=P.C[0])
 for t in [0,40,80,120,160,200]:d.text((round(left+t/P.DURATION*(right-left)),bottom+8),str(t)+'s',font=small,fill=P.C[0])
plot.save(O/'metrics-plot.png');save(O/'frame-difference-series.json',{'sample_stride_frames':15,'time_s':[r['time_s'] for r in col],'normalized_RGB_mean_absolute_difference':differences,'scope':'Whole-picture measurement; small but meaningful character movements require ROI/actual-frame review, not automatic artistic rejection'})
lines=['# P5实际连续性记录','', '由当前逐帧元数据整理；以实际P5画面/JSON为准。P4早期Markdown中景坐标不再用于摆位。坐标均为384×216逻辑像素；独立手部插镜的袖口为屏幕锚点，不伪装为可测角色世界根。','']
for s in P.SHOTS:
 rows=[m for m in meta if m['shot_id']==s['id']]
 def brief(m):
  actors=[{'who':a.get('who'),'root':a.get('root'),'orientation':a.get('orientation',a.get('view')),'action':a.get('action'),'space':a.get('position_space','scene')} for a in m['actors']]
  props=[{k:p[k] for k in ['id','kind','owner','watermark','mounted'] if k in p} if isinstance(p,dict) else p for p in m['props']]
  return json.dumps({'actors':actors,'props':props},ensure_ascii=False)
 lines.extend([f'## {s["id"]} · {s["title"]}',f'时间：{rows[0]["global_time"]:.5f}–{rows[-1]["global_time"]:.5f}秒；{s["story_time"]}。',f'入场：{brief(rows[0])}',f'出场：{brief(rows[-1])}',f'观众读取目标：{s["audience_reading"]}',''])
(R/'story/p5-r1/continuity-actual.md').write_text('\n\n'.join(lines),'utf-8')
manifest={'shots':shots,'silent_story':(O/'silent-story.png').relative_to(R).as_posix(),'metrics_plot':(O/'metrics-plot.png').relative_to(R).as_posix(),'actual_storyboard':(O/'actual-storyboard.png').relative_to(R).as_posix(),'notes':'Actual current native animation frames; encoded contacts available separately; artistic GATE-3 remains unapproved'};save(O/'review-manifest.json',manifest)
print(json.dumps({'actual_shots':len(shots),'causal_nodes':len(nodes),'sampled_differences':len(differences),'review_manifest':str(O/'review-manifest.json')},ensure_ascii=False))
