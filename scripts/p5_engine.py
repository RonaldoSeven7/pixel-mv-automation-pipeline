"""P5 deterministic, native-grid full-film composition extending approved P4."""
from pathlib import Path
from functools import lru_cache
import importlib,json,math,hashlib
from PIL import Image,ImageDraw
import numpy as np
import p4_engine as E
from p3_art import PX,C,F,MASTER,indexed_asset

R=Path(__file__).resolve().parents[1];FPS=30;DURATION=205.66204081632654;COUNT=math.ceil(DURATION*FPS)
PLAN=json.loads((R/'story/p5-r1/shots.json').read_text('utf-8'));SHOTS=PLAN['shots']
BASE_BACKGROUND=E.background
ENV={
 'front':['awning edge wind','puddle ripples','plant sway'],
 'studio':['curtain folds','plant sway','window highlight steps'],
 'darkroom':['tray ripples','vent blades','drying-paper clip glint'],
 'shelter':['outer rain','puddle rings','far traffic'],
 'stairwell':['window leaf shadow','lower plant sway','hanging strap'],
 'riverside':['river currents','grass sway','bank foliage'],
 'bridge':['river reflections','far-bank traffic','wind foliage'],
 'roof':['plant sway','drying line wind','tank/sky light glint']}

def background(scene,frame=0,camera=0):
 """Draw meaningful environment changes before the actors, on the same grid."""
 frame=int(frame);q=BASE_BACKGROUND(scene,frame,camera);p=F[scene]
 if scene=='shelter':
  for j in range(7):
   x=9+j*6;y=60+(j*17+frame*2)%98;q.line([(x,y),(x-2,y+5)],p[4])
  for j,(x,y) in enumerate([(19,182),(141,191),(282,185)]):
   w=2+(frame//4+j*2)%7;q.line([(x-w,y),(x+w,y-1)],p[4])
  x=-15+(frame//3)%370;q.rect((x,105,x+13,109),p[0]);q.rect((x+2,103,x+10,105),p[3]);q.rect((x+2,110,x+4,111),p[0]);q.rect((x+10,110,x+12,111),p[0])
 elif scene=='stairwell':
  k=[0,0,1,1,0,0,-1,-1][(frame//9)%8]
  for x,y in [(19,61),(57,73),(25,112),(63,124)]:q.line([(x+k,y),(x+9+k,y+3)],p[7],2)
  q.line([(115,97),(118+k,108),(116+k,120)],C[6],2)
 elif scene=='bridge':
  for j in range(8):
   x=68+(j*39+frame//3)%220;y=112+j%3*4;q.line([(x,y),(x+6,y)],p[3 if j%2 else 5])
  x=123+(frame//4)%100;q.rect((x,78,x+7,81),p[0]);q.rect((x+1,76,x+5,78),p[3])
 elif scene=='darkroom':
  x=115+(frame//12)%3;q.line([(x,48),(x+5,48)],p[5])
 elif scene=='roof':
  q.line([(294,66),(294,66+2+(frame//18)%3)],p[5]);q.line([(21+(frame//24)%2,53),(30+(frame//24)%2,53)],p[4])
 return q

# Existing P4 functions resolve their shared background at call time. The
# original function and all approved files remain intact; processes are isolated.
E.background=background

def bounds(s):return math.ceil(s['start']*FPS-1e-8), min(COUNT,math.ceil(s['end']*FPS-1e-8))
def shot_at(t):return next(s for s in SHOTS if s['start']<=t<s['end'])
def phase(local,duration):
 u=local/max(duration,.001)
 return 'anticipation' if u<.17 else 'action' if u<.52 else 'contact' if u<.7 else 'consequence' if u<.88 else 'settle'

def boxes_from_actors(meta):
 faces=list(meta.get('face_boxes',[]));critical=list(meta.get('critical_boxes',[]))
 if not faces:
  for a in meta.get('actors',[]):
   if 'insert' in a.get('asset_type',''):continue
   if 'root' not in a:continue
   x,y=a['root'];medium=a.get('asset_type')=='independently_authored_medium'
   faces.append([x-19,y-94,x+19,y-46] if medium else [x-10,y-51,x+11,y-29])
 if not critical:
  for a in meta.get('actors',[]):
   if a.get('action') in ['walk','idle','look_down','look_up','look_back','stop']:continue
   for hand in a.get('hands',{}).values():critical.append([hand[0]-5,hand[1]-5,hand[0]+6,hand[1]+6])
 return faces,critical

def raw_frame(index):
 t=index/FPS;s=shot_at(min(t,DURATION-1e-8));begin,end=bounds(s);f=index-begin;local=t-s['start']
 if s['id']=='S01':im,meta=E.opening_frame(index)
 elif s['id'] in ['S19','S20','S21']:
  original=E.subtitle;E.subtitle=lambda *a,**kw:{'visible':False}
  try:im,meta=E.sample_frame((t-E.PREVIEW_START)*FPS)
  finally:E.subtitle=original
 else:
  part=importlib.import_module('p5_part_a' if int(s['id'][1:])<=13 else 'p5_part_b')
  im,meta=part.render(s,f,t)
 im=im.convert('RGB');assert im.size==(384,216)
 if s['keyframe'].get('past_memory_border'):E.memory(im)
 meta.update({'index':index,'global_time':round(t,8),'shot_id':s['id'],'local_frame':f,'story_time':s['story_time'],'scene_id':s['scene_id'],'approved_plan':'story/p5-r1/shots.json','environment_processes':ENV[s['scene_id']],'all_elements_same_native_canvas':True})
 meta.setdefault('action_phase',phase(local,s['end']-s['start']));meta.setdefault('actors',[]);meta.setdefault('props',[]);meta.setdefault('camera',{'x':0,'y':0,'zoom':1})
 camera=meta['camera'];cx=camera.get('x',0);cy=camera.get('y',0)
 for a in meta['actors']:
  if 'insert' in a.get('asset_type',''):
   # An insert sleeve anchor is a screen drawing coordinate, not a body root
   # in scene-world space. Do not compare it to the later full-body framing.
   a['position_space']='insert_screen';a.pop('world_root',None)
  elif 'root' in a:a.setdefault('world_root',[a['root'][0]+cx,a['root'][1]+cy])
  for v in a.get('feet',{}).values():v.setdefault('world_point',[v['point'][0]+cx,v['point'][1]+cy])
 faces,critical=boxes_from_actors(meta);meta['face_boxes']=faces;meta['critical_boxes']=critical
 meta['past_memory_border']=bool(s['keyframe'].get('past_memory_border'));meta['no_caption_base']=True
 return im,meta

def line_at(t):
 # Silence the approved wordless sections, allowing only already approved
 # display lead-in at a vocal boundary; no invented text or altered time.
 return next((x for x in E.TIMING['lines'] if x['display_start']<=t<x['display_end']),None)

@lru_cache(maxsize=256)
def caption_layer(lid,style,placement,active=-1,y_offset=0):
 size=24 if style=='chorus' else 12;phrase=E.LYRICS[lid];f=E.font_at(size)
 chunks=[phrase[i:i+7] for i in range(0,len(phrase),7)] if style=='chorus' else [phrase]
 y={'upper':18,'lower':178 if len(chunks)>1 else 189,'side':88}[placement]+y_offset
 layer=Image.new('RGBA',(384,216),(0,0,0,0));lineboxes=[];idx=0
 for chunk in chunks:
  width=round(f.getlength(chunk));x=18 if placement=='side' else 28 if style=='memory' and placement=='lower' else (384-width)//2
  start=x
  for char in chunk:
   colour=C[13] if idx<=active else C[4] if style=='memory' else C[5]
   E.text(layer,(x,y),char,colour,size);x+=round(f.getlength(char));idx+=1
  # Actual glyph masks including outline/shadow are used in collision tests.
  lineboxes.append([start-2,y-2,x+3,y+size+4]);y+=26 if size==24 else 14
 d=ImageDraw.Draw(layer)
 if style=='chorus':
  yy=min(213,y+2);d.line((147,yy,237,yy),fill=C[12],width=1)
 elif style=='memory':
  x=lineboxes[0][0]-4;yy=lineboxes[0][1];d.line((x,yy,x,yy+14,x+8,yy+14),fill=C[12],width=1)
 else:
  x,y0,_,_=lineboxes[0];d.rectangle((x-6,y0+7,x-5,y0+8),fill=C[12])
 return layer,lineboxes

def caption_style(s):
 sections=s.get('music',{}).get('sections',[])
 return 'chorus' if any('chorus' in v for v in sections) else 'memory' if s['keyframe'].get('past_memory_border') else 'verse'

def collision(mask,boxes):
 n=0
 for b in boxes:
  if isinstance(b,dict):b=b.get('box',b.get('bbox',[]))
  if len(b)!=4:continue
  x1,y1,x2,y2=[round(v) for v in b];x1=max(0,x1);x2=min(384,x2);y1=max(0,y1);y2=min(216,y2)
  if x2>x1 and y2>y1:n+=int(mask[y1:y2,x1:x2].sum())
 return n

def subtitle_plan(allmeta):
 groups={}
 for m in allmeta:
  line=line_at(m['global_time'])
  if line is None or m['shot_id']=='S01':continue
  groups.setdefault((m['shot_id'],line['line_id']),[]).append(m)
 plan={}
 for (sid,lid),frames in groups.items():
  s=next(x for x in SHOTS if x['id']==sid);style=caption_style(s);prefer='upper' if style=='chorus' or 'insert' in s['keyframe']['render_mode'] or sid=='S19' else 'lower';scores={}
  for pos,offset in [('lower',0),('upper',0),('side',0),('upper',-10)]:
   layer,_=caption_layer(lid,style,pos,y_offset=offset);mask=np.asarray(layer)[:,:,3]>0;face=0;hand=0;maximum=0
   for m in frames:
    f=collision(mask,m['face_boxes']);h=collision(mask,m['critical_boxes']);face+=f;hand+=h;maximum=max(maximum,20*f+5*h)
   scores[pos+('@-10' if offset else '')]={'placement':pos,'y_offset':offset,'face_pixels':face,'critical_pixels':hand,'max_weighted_overlap':maximum,'score':face*20+hand*5+(0 if pos==prefer else 1)+(2 if offset else 0)}
  selected=min(scores,key=lambda p:(scores[p]['score'],scores[p]['max_weighted_overlap']));chosen=scores[selected]
  plan[sid+':'+lid]={'style':style,'placement':chosen['placement'],'y_offset':chosen['y_offset'],'candidate_scores':scores,'fixed_for_whole_shot_line':True}
 return plan

def add_caption(im,meta,plan):
 line=line_at(meta['global_time'])
 if line is None or meta['shot_id']=='S01':meta['subtitle']={'visible':False};return im,meta
 lid=line['line_id'];p=plan[meta['shot_id']+':'+lid];words=[x for x in E.TIMING['events'] if x['line_id']==lid];active=max([x['char_index'] for x in words if x['start']<=meta['global_time']],default=-1)
 layer,boxes=caption_layer(lid,p['style'],p['placement'],active,p.get('y_offset',0));layer=layer.copy();alpha=np.asarray(layer)[:,:,3].copy()
 # Four output frames of exact binary ordered entry/exit, no palette mixing.
 t=meta['global_time'];duration=min((t-line['display_start'])*FPS,(line['display_end']-t)*FPS);rank=max(0,min(16,math.ceil(duration*4)))
 ranks=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],dtype=np.uint8);pattern=np.tile(ranks,(54,96));alpha[pattern>=rank]=0;layer.putalpha(Image.fromarray(alpha))
 mask=alpha>0;face=collision(mask,meta['face_boxes']);critical=collision(mask,meta['critical_boxes']);im=im.copy();im.paste(layer,(0,0),layer)
 meta['subtitle']={'visible':bool(mask.any()),'line_id':lid,'style':p['style'],'placement':p['placement'],'y_offset':p.get('y_offset',0),'active_indices':[x['char_index'] for x in words if x['start']<=t<x['end']],'boxes':boxes,'binary_reveal_rank':rank,'face_overlap_pixels':face,'critical_overlap_pixels':critical,'screen_space_fixed':True}
 return im,meta

def make_scene_assets():
 out=R/'assets/scenes/p5-r1';out.mkdir(parents=True,exist_ok=True);records=[]
 for scene in ENV:
  base=background(scene,0).im.convert('RGBA');ranges=[(0,97),(97,171),(171,216)]
  for name,(a,b) in zip(['far','interaction','foreground'],ranges):
   layer=Image.new('RGBA',(384,216),(0,0,0,0));layer.paste(base.crop((0,a,384,b)),(0,a));p=out/scene/(name+'.png');p.parent.mkdir(exist_ok=True);indexed_asset(layer).save(p,transparency=255);records.append({'scene':scene,'layer':name,'file':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'binary_alpha':True,'source':'P3/P4 original native artwork separated into native depth bands; runtime repaints same geometry with local motions'})
 return {'records':records,'environment_processes':ENV,'grid':[384,216],'source':'Original production assets; no external images','runtime':'Same native canvas for environment, characters, props, captions'}
