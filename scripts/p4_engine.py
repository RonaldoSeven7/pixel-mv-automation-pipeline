"""Deterministic native-grid P4 frames, with articulated actors and real props."""
from pathlib import Path
from functools import lru_cache
import json,math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import p3_art as art
from p3_art import PX,C,F,MASTER
from p4_character import draw_actor,walk_root,blink_at
R=Path(__file__).resolve().parents[1]
SHOTS=json.loads((R/'story/p4-r1/shots.json').read_text('utf-8'))['shots']
TIMING=json.loads((R/'analysis/word-timing.json').read_text('utf-8'))
_raw=(R/'analysis/lyrics.txt').read_text('utf-8').split('[LINES]')[1].split('[SCORE_EVENTS]')[0]
LYRICS={r.split('\t')[0]:r.split('\t')[1] for r in _raw.splitlines() if r.startswith('L')}
PREVIEW_START=134.3922;PREVIEW_END=158.0288;FPS=30

@lru_cache(maxsize=4)
def font_at(size):return ImageFont.truetype(str(art.FONT),size)

@lru_cache(maxsize=512)
def text_mask(phrase,size):
 f=font_at(size);box=f.getbbox(phrase);width=round(f.getlength(phrase));mask=Image.new('L',(width+6,size+7));ImageDraw.Draw(mask).text((3-box[0],3-box[1]),phrase,font=f,fill=255)
 return width,mask,mask.filter(ImageFilter.MaxFilter(3))

def text(im,xy,phrase,fill=C[5],size=12,outline=C[0],shadow=True,center=False):
 # Same binary glyph/edge rules as approved P3, cached without image changes.
 width,mask,edge=text_mask(phrase,size);x,y=xy;x=round(x-width/2-3) if center else round(x-3);y=round(y-3)
 if shadow:im.paste(art.rgb(C[0]),(x+1,y+1),edge)
 if outline:im.paste(art.rgb(outline),(x,y),edge)
 im.paste(art.rgb(fill),(x,y),mask)
 return x,y,x+mask.width,y+mask.height

def clamp(v,a=0,b=1):return max(a,min(b,v))
def ease(v):v=clamp(v);return v*v*(3-2*v)
def lerp(a,b,u):return round(a+(b-a)*clamp(u))
def point(a,b,u):return [lerp(a[0],b[0],u),lerp(a[1],b[1],u)]
def actor(q,x,foot,who,view='front',action='idle',frame=0,progress=None,targets=None):
 return draw_actor(q,x,foot,who,view,action,frame=frame,progress=progress,hand_targets=targets)

def folded(q,a,b=None):
 if b is None:b=[a[0]+2,a[1]+23];a=[a[0]-1,a[1]-6]
 q.line([a,b],C[0],4);q.line([(a[0]+2,a[1]),(b[0]+2,b[1])],C[2],2)
 for k in [.18,.72]:
  p=point(a,b,k);q.rect((p[0]-2,p[1]-1,p[0]+3,p[1]+1),C[12])
 return {'id':'tripod','endpoints':[list(a),list(b)]}

def neck_camera(q,m):
 x,y=m['root'];hy=m['hip'][1]-7
 if m.get('asset_type')=='independently_authored_medium':
  hy=y-36;q.line([(x-6,y-49),(x-8,hy+5),(x+10,hy+5),(x+6,y-49)],C[6]);q.rect((x-10,hy,x+10,hy+11),C[0]);q.rect((x-9,hy,x+9,hy+3),C[12]);q.ellipse((x-3,hy+2,x+6,hy+10),C[4]);q.ellipse((x-1,hy+4,x+4,hy+8),C[0]);return {'id':'camera','owner':m['who'],'position':[x-10,hy]}
 q.line([(x-3,y-30),(x-4,hy+3),(x+5,hy+3),(x+3,y-30)],C[6]);art.camera(q,x-5,hy)
 return {'id':'camera','owner':m['who'],'position':[x-5,hy]}

def old_frame(q,x,y,w=27,h=20):
 q.rect((x-2,y-2,x+w+2,y+h+2),C[6]);picture(q,x,y,w,h,'old') if w>=45 else art.print_photo(q,x,y,w,h,True);q.line([(x-1,y-1),(x+6,y-1)],C[12])

def passer(q,x,foot,cap=False,gesture=False):
 """Distinct low-contrast secondary residents, never clones of the leads."""
 y=foot-34;p=q.p;coat=p[1] if cap else p[3]
 q.rect((x-4,y+24,x-1,foot-1),p[0]);q.rect((x+2,y+24,x+5,foot-1),p[0]);q.rect((x-5,foot-1,x,foot),C[0]);q.rect((x+1,foot-1,x+6,foot),C[0]);q.poly([(x-5,y+13),(x+4,y+13),(x+7,y+19),(x+5,y+26),(x-5,y+26),(x-7,y+19)],p[0]);q.rect((x-4,y+15,x+4,y+25),coat);q.rect((x-2,y+1,x+4,y+10),C[8]);q.poly([(x-4,y+2),(x,y),(x+5,y+2),(x+5,y+5),(x+1,y+3),(x-3,y+6)],C[6]);q.rect((x+3,y+6,x+3,y+6),C[0]);q.rect((x-4,y+7,x-3,y+12),C[6])
 if cap:q.rect((x-5,y,x+5,y+2),C[14]);q.rect((x+3,y+2,x+8,y+3),C[14])
 endpoint=[x+13,y+19] if gesture else [x+7,y+27];q.line([(x+5,y+16),endpoint],p[0],3);q.line([(x+5,y+16),endpoint],coat,2);q.rect((endpoint[0],endpoint[1],endpoint[0]+1,endpoint[1]+1),C[8]);return {'id':'resident_cap' if cap else 'resident_bob','position':[x,foot],'gesture':'make_dry_space' if gesture else 'accept_space'}

def background(scene,frame=0,camera=0):
 """Repaint native layers; wind/water use regular integer frame schedules."""
 q=PX(key=scene);wind=[0,0,1,1,0,0,-1,-1][(frame//9)%8]
 original=art.bush
 def moving_bush(canvas,x,y,w=50,h=30,seed=1):
  original(canvas,x+wind,y,w,h,seed)
 art.bush=moving_bush
 try:art.SCENES[scene](q,False)
 finally:art.bush=original
 if scene=='studio':
  # Remove the generic study print so the unique old framed photo is not cloned.
  q.rect((193,108,229,125),F[scene][2]);q.line([(199,111),(198,92)],C[0],2);q.rect((193,126,229,131),C[7])
  # Three local environment processes: plant clusters, curtain folds, light.
  for x in range(277,353,13):q.line([(x,34),(x-2,119)],F[scene][7]);q.line([(x+wind,34),(x-2+wind,119)],F[scene][6])
  offset=(frame//12)%5
  q.line([(26+offset,46),(28+offset,46)],F[scene][5]);q.line([(35+offset,80),(37+offset,80)],F[scene][5])
 if scene=='front':
  # Awning edge and puddle highlights move without changing palette.
  for x in range(43,318,18):q.line([(x,64),(x+5,64+wind)],C[12])
  for j,(x,y) in enumerate([(58,177),(196,191),(300,179)]):
   off=(frame//6+j*3)%9;q.line([(x+off,y),(x+10+off,y)],F[scene][5])
 if scene=='riverside':
  # Local current strips stay within the open river, behind the stone steps.
  for j in range(12):
   x=78+(j*37+(frame//3))%205;y=88+(j*11)%37
   q.line([(x,y),(x+4+(j%3),y)],F[scene][3 if j%2 else 4])
  for j in range(4):
   xx=292+j*16;q.line([(xx,117),(xx+2,116+(frame//10+j)%2)],F[scene][8])
 if scene=='darkroom':
  for j in range(4):
   x=190+j*14+(frame//6)%7;q.line([(x,117+j%3),(x+6,117+j%3)],F[scene][4])
  q.line([(49,39),(49+(frame//3)%3-1,45)],F[scene][3],2)
 if scene=='roof':
  q.line([(104,112),(283,118+wind)],C[0]);q.rect((15,44+wind,27,47+wind),F[scene][4])
 # Camera pan is a whole-pixel viewport; pad with native continuation.
 if camera:
  ext=Image.new('RGB',(416,216),F[scene][2]);ext.paste(q.im,(0,0));d=ImageDraw.Draw(ext)
  if scene=='riverside':
   d.rectangle((384,0,415,81),fill=F[scene][4]);d.rectangle((384,0,415,28),fill=F[scene][5]);d.rectangle((384,46,393,88),fill=F[scene][3]);d.rectangle((384,82,415,140),fill=F[scene][2]);d.rectangle((384,141,415,215),fill=F[scene][1])
   for y in range(149,216,12):d.line((384,y,415,y+5),fill=F[scene][3],width=2)
   extension=PX(key=scene);extension.im=ext;extension.d=d
   art.tree(extension,359,47,91,17);original(extension,327+wind,160,76,50,99)
  q.im=ext.crop((camera,0,camera+384,216));q.d=ImageDraw.Draw(q.im)
 return q

def picture(q,x,y,w=110,h=75,kind='old'):
 """Independently authored paper-image designs, not one image plus a scratch."""
 q.rect((x,y,x+w,y+h),C[5]);q.rect((x+4,y+4,x+w-4,y+h-10),F['bridge'][4])
 q.line([(x+4,y+h//2),(x+w-4,y+h//2-2)],C[14],2)
 if kind=='mirror':
  q.rect((x+7,y+7,x+w-7,y+h-14),F['studio'][3]);q.line([(x+w//2,y+7),(x+w//2,y+h-14)],C[6],2)
  q.rect((x+8,y+h-28,x+43,y+h-23),C[7]);q.rect((x+10,y+h-23,x+14,y+h-12),C[6])
 u=min(1.6,max(.8,h/82));cy0=y+round(h*.27)
 positions=[(x+w//3,cy0,'m'),(x+w*2//3,cy0-1,'f')]
 if kind=='mirror':positions=[(x+round(w*.25),cy0+3,'m'),(x+round(w*.76),cy0-3,'f')]
 if kind=='portrait':positions=[(x+w//2,cy0-1,'f')]
 def path_at(cx,cy,points):return [(round(cx+a*u),round(cy+b*u)) for a,b in points]
 def box_at(cx,cy,box):return tuple(round(v) for v in [cx+box[0]*u,cy+box[1]*u,cx+box[2]*u,cy+box[3]*u])
 for cx,cy,who in positions:
  female=who=='f';coat=C[12] if female else C[10]
  if kind=='new':cy+=-2 if female else 3;cx+=-5 if female else 5
  bottom=y+h-12;q.poly([(round(cx-13*u),bottom)]+path_at(cx,cy,[(-10,21),(-6,18),(7,18),(11,22)])+[(round(cx+13*u),bottom)],C[0]);q.poly([(round(cx-11*u),bottom)]+path_at(cx,cy,[(-8,22),(-5,20),(5,20),(9,22)])+[(round(cx+11*u),bottom)],coat)
  q.rect(box_at(cx,cy,(-3,15,3,22)),C[8]);q.poly(path_at(cx,cy,[(-7,0),(5,0),(9,5),(7,16),(1,20),(-6,16),(-9,7)]),C[6]);q.poly(path_at(cx,cy,[(-6,5),(5,4),(6,13),(1,19),(-5,15)]),C[9]);q.poly(path_at(cx,cy,[(-7,3),(-1,0),(6,2),(6,6),(1,4),(-3,7),(-7,6)]),C[7]);q.rect(box_at(cx,cy,(-4,10,-3,10)),C[0]);q.rect(box_at(cx,cy,(3,10,4,10)),C[0]);q.line(path_at(cx,cy,[(-2,14),(0,15),(3,14)]),C[6]);q.rect(box_at(cx,cy,(-7,23,-5,37)),C[13] if female else C[11]);q.rect(box_at(cx,cy,(5,30,9,32)),C[13] if female else C[11])
  if female:q.line(path_at(cx,cy,[(-7,2),(1,1)]),C[11]);q.rect(box_at(cx,cy,(-8,7,-6,17)),C[6])
  if kind=='mirror' and female:
   a=path_at(cx,cy,[(-5,24)])[0];art.camera(q,*a);q.line(path_at(cx,cy,[(-9,29),(-3,29),(0,27)]),C[9],2);q.line(path_at(cx,cy,[(9,29),(7,28)]),C[9],2)
  if kind=='new' and female:q.line(path_at(cx,cy,[(-8,26),(-24,19)]),C[9],3)
 if kind=='old':
  q.line([(x+round(w*.42),y+round(h*.72)),(x+w//2,y+round(h*.78)),(x+round(w*.58),y+round(h*.71))],C[9],max(2,round(3*u)))
 if kind=='old':
  for dx in [0,2]:q.line([(x+10+dx,y+1),(x+15+dx,y+17),(x+11+dx,y+30),(x+17+dx,y+43),(x+14+dx,y+h-2)],C[15])
  q.rect((x+3,y+h-8,x+17,y+h-4),C[13])

def medium(q,x,foot,who='m',view='front',pose='calm',frame=0,targets=None):
 """Dedicated 93px native medium asset with new eyes/hands/material details."""
 y=foot-94+[0,0,-1,-1,0,0][(frame//14)%6];female=who=='f';coat=C[12] if female else C[10];hi=C[13] if female else C[11];left=view=='left'
 q.poly([(x-19,y+46),(x+17,y+46),(x+26,y+61),(x+23,foot),(x-23,foot),(x-26,y+61)],C[0]);q.poly([(x-16,y+48),(x+14,y+48),(x+22,y+62),(x+19,foot-1),(x-19,foot-1),(x-21,y+62)],coat);q.rect((x-13,y+51,x-7,foot-8),hi);q.rect((x-4,y+47,x+3,y+69),C[4]);q.line([(x+4,y+69),(x+4,foot-2)],C[0]);q.rect((x+8,y+73,x+16,y+76),hi)
 q.rect((x-5,y+34,x+6,y+48),C[8]);q.poly([(x-14,y+1),(x+10,y),(x+18,y+8),(x+18,y+28),(x+10,y+41),(x-8,y+41),(x-18,y+30),(x-20,y+11)],C[0]);q.poly([(x-14,y+7),(x+12,y+6),(x+15,y+26),(x+7,y+39),(x-7,y+39),(x-15,y+28)],C[9]);q.poly([(x-16,y+6),(x-5,y+1),(x+10,y+4),(x+16,y+11),(x+10,y+15),(x+1,y+8),(x-5,y+16),(x-13,y+12),(x-16,y+24)],C[6]);q.line([(x-13,y+7),(x-4,y+4),(x+7,y+7)],C[7],2)
 q.rect((x-9,y+21,x-5,y+22),C[0]);q.rect((x+5,y+21,x+9,y+22),C[0]);q.rect((x-7,y+22,x-6,y+24),C[0]);q.rect((x+6,y+22,x+7,y+24),C[0]);q.line([(x-4,y+31),(x+1,y+32),(x+6,y+30)],C[6]);q.rect((x-11,y+27,x-7,y+28),C[8]);q.rect((x+7,y+27,x+11,y+28),C[8])
 if female:q.line([(x-14,y+6),(x+3,y+3)],C[11],2);q.rect((x-18,y+16,x-14,y+38),C[6]);q.rect((x+15,y+16,x+17,y+36),C[6])
 if pose=='sad':q.line([(x-9,y+23),(x-5,y+25)],C[6]);q.line([(x+5,y+25),(x+9,y+23)],C[6]);q.line([(x-2,y+33),(x+3,y+32)],C[6])
 if blink_at(frame):
  for a in [-9,5]:q.rect((x+a,y+21,x+a+4,y+25),C[9]);q.line([(x+a,y+23),(x+a+4,y+23)],C[6])
 a=[x+(22 if left else -22),y+75];b=[x+(-22 if left else 22),y+75]
 if pose in ['reach','hold']:b=[x+(-44 if left else 44),y+66]
 targets=targets or {};a=list(targets.get('left',a));b=list(targets.get('right',b));starts=[[x+(19 if left else -19),y+54],[x+(-19 if left else 19),y+54]]
 for start,end in zip(starts,[a,b]):
  elbow=[round((start[0]+end[0])/2),max(start[1]+10,round((start[1]+end[1])/2))]
  q.line([start,elbow,end],C[0],8);q.line([start,elbow,end],coat,6);q.rect((end[0]-3,end[1]-2,end[0]+3,end[1]+2),C[9])
 return {'who':who,'action':'medium_reach','left':a,'right':b,'hands':{'left':a,'right':b},'root':[x,foot],'hip':[x,foot-18],'feet':{},'frame':frame,'pose_id':frame//2,'head_offset':[0,y-(foot-94)],'blink':blink_at(frame),'asset_type':'independently_authored_medium','hand_target_errors':{'left':0,'right':0}}

def insert_frame(mode,t=0):
 q=PX(key='studio');p=q.p;q.rect((0,0,383,215),p[2])
 for y in range(8,216,15):q.line([(0,y),(383,y-4)],p[1])
 if mode in ['wet_print_hands_insert','last_roll_mirror_print_insert']:
  q=background('darkroom',round(t*30));p=q.p
  q.rect((164,73,377,205),C[0]);q.rect((169,78,371,199),p[3]);q.rect((174,84,366,192),p[2]);q.line([(171,80),(367,80)],p[5],2)
  lift=min(20,max(0,round((t-1.4)*10))) if t<9 else 15
  py=104-lift;picture(q,197,py,141,91,'mirror')
  q.line([(327,py+3),(346,py-18),(357,py-16)],C[4],3);q.line([(329,py+5),(348,py-15),(358,py-16)],C[0])
  q.poly([(383,py-28),(368,py-31),(352,py-22),(347,py-15),(352,py-10),(369,py-18),(383,py-13)],C[9]);q.line([(354,py-20),(365,py-24)],C[8],2)
  for j in range(5):
   xx=184+j*34+int(t*10)%11;q.line([(xx,187+j%3),(xx+13,187+j%3)],p[4])
  if t<4.2:
   for j in range(3):q.line([(202,py+18+j*14),(331-j*8,py+18+j*14)],C[4],2)
 elif mode=='old_photo_hands_insert':return art.photo_closeup()
 elif mode=='protect_camera_hands_insert':
  q.poly([(0,74),(83,78),(141,123),(123,154),(47,125),(0,124)],C[10]);q.poly([(383,149),(290,146),(251,130),(233,156),(299,192),(383,196)],C[12]);picture(q,217,98,117,84,'old')
  q.rect((69,82,139,121),C[0]);q.rect((72,84,136,93),C[12]);q.ellipse((91,87,124,118),C[4]);q.ellipse((97,93,118,113),C[0]);q.ellipse((102,98,113,109),C[14]);q.rect((123,77,135,83),C[2]);q.poly([(80,104),(70,105),(66,113),(83,128),(104,129),(108,120),(95,112)],C[9]);q.poly([(288,137),(270,127),(253,129),(245,138),(253,146),(272,148)],C[9]);q.poly([(153,54),(179,61),(174,88),(149,82)],C[4]);q.line([(151,57),(176,63)],C[0],2);q.line([(157,88),(195,106),(226,107),(226,137)],C[15],3)
 elif mode=='empty_chair_crop_insert':
  q.rect((59,39,310,185),C[5]);q.rect((65,45,304,174),p[1]);q.rect((86,86,137,140),C[6]);q.rect((92,93,132,132),p[3]);q.line([(91,141),(91,164)],C[6],3);q.line([(134,141),(134,164)],C[6],3);medium(q,258,174,'f',pose='sad');q.rect((144,39,222,181),C[4]);q.rect((145,40,154,179),C[5]);q.poly([(383,134),(240,126),(218,135),(226,151),(260,153),(383,165)],C[9]);q.line([(240,135),(226,138)],C[8],2)
 elif mode=='tear_face_photo_insert':
  face=art.face_asset('m');arr=np.asarray(face);mask=np.zeros(arr.shape[:2],dtype=np.uint8)
  for c in C:mask[np.all(arr==art.rgb(c),axis=2)]=255
  q.im.paste(face,(70,68),Image.fromarray(mask));q.d=ImageDraw.Draw(q.im);q.rect((277,154,278,175),C[15]);q.poly([(316,216),(317,190),(295,170),(282,156),(273,157),(274,169),(293,190),(294,216)],C[9]);q.line([(279,165),(297,187)],C[8],2);picture(q,16,123,122,85,'old')
 elif mode=='tripod_feet_shelter_insert':
  q=background('shelter',0);q.line([(176,50),(112,188)],C[0],5);q.line([(176,50),(250,188)],C[0],5);q.line([(176,50),(185,190)],C[2],4);q.rect((169,42,183,55),C[12]);q.poly([(341,216),(313,147),(296,135),(288,141),(297,162),(315,216)],C[12]);q.poly([(296,141),(284,135),(279,142),(288,153),(302,160)],C[9]);q.line([(255,188),(314,188)],C[4],3)
 elif mode=='tripod_bag_hands_insert':
  q.rect((83,84,224,190),C[6]);q.rect((91,93,217,183),C[7]);q.line([(104,91),(111,58),(191,58),(202,91)],C[0],4);q.rect((213,93,229,184),C[0]);folded(q,[233,69],[248,190]);q.rect((217,108,239,119),C[12]);q.poly([(383,66),(293,68),(242,108),(234,123),(246,132),(283,102),(383,103)],C[12]);q.poly([(246,111),(231,112),(227,121),(235,132),(247,128),(254,119)],C[9]);q.poly([(19,215),(93,172),(110,159),(124,164),(120,178),(88,199),(64,215)],C[9]);q.speckle((97,106,210,176),C[12],30,44)
 elif mode=='mirror_two_people_insert':
  q.rect((26,14,357,202),C[6]);q.rect((33,20,350,196),C[4]);q.rect((39,26,344,190),F['studio'][3]);q.rect((49,37,145,124),C[6]);q.rect((54,42,140,119),F['studio'][5]);q.line([(94,42),(94,119)],C[6],2);q.line([(54,78),(140,78)],C[6],2);q.rect((226,39,263,75),C[6]);art.print_photo(q,229,42,31,30,False);q.rect((283,49,326,89),C[6]);art.print_photo(q,286,52,37,34,False);medium(q,123,194,'m',pose='sad');medium(q,251,194,'f',pose='hold',targets={'left':[266,161],'right':[240,161]});q.rect((240,146,267,162),C[0]);q.rect((242,147,265,151),C[12]);q.ellipse((248,149,261,161),C[4]);q.ellipse((252,152,258,158),C[0]);q.line([(52,29),(90,29),(42,111)],C[5],2)
 elif mode=='ribbon_faces_hands_insert':
  q=background('bridge',0);medium(q,124,209,'m',pose='reach');medium(q,258,209,'f',pose='reach');q.line([(159,151),(188,132),(225,132)],C[9],5);q.line([(234,152),(220,135),(207,132)],C[9],5);q.line([(201,128),(211,132),(202,137),(201,128)],C[11],3);q.line([(211,132),(221,124)],C[15],2);art.tripod(q,55,143)
 elif mode=='old_new_photo_hands_insert':
  q.rect((11,27,181,174),C[6]);picture(q,17,33,158,134,'old');picture(q,204,47,165,131,'new');q.poly([(0,216),(10,170),(28,154),(39,159),(35,171),(26,184),(24,216)],C[9]);q.poly([(383,216),(370,176),(352,166),(344,170),(351,185),(359,216)],C[9])
 else:raise ValueError(mode)
 return q.im

def subtitle(im,t,style='verse',placement=None):
 line=next((x for x in TIMING['lines'] if x['display_start']<=t<x['display_end']),None)
 if not line:return {'visible':False}
 lid=line['line_id'];words=[x for x in TIMING['events'] if x['line_id']==lid];phrase=LYRICS[lid];size=24 if style=='chorus' else 12;f=font_at(size)
 chunks=[phrase[i:i+7] for i in range(0,len(phrase),7)] if style=='chorus' else [phrase]
 y=18 if style=='chorus' else 20 if placement=='upper' else 185 if style=='memory' else 189;idx=0;boxes=[]
 for chunk in chunks:
  width=round(f.getlength(chunk));x=28 if style=='memory' else (384-width)//2
  for char in chunk:
   word=words[idx];colour=C[13] if word['start']<=t else C[5] if style!='memory' else C[4]
   text(im,(x,y),char,colour,size);x+=round(f.getlength(char));idx+=1
  boxes.append([28 if style=='memory' else (384-width)//2,y,x,y+size]);y+=26 if size==24 else 14
 # Discrete ordered entry/exit is deliberately brief and never blurs edges.
 return {'visible':True,'line_id':lid,'active_indices':[w['char_index'] for w in words if w['start']<=t<w['end']],'style':style,'placement':placement or ('upper' if style=='chorus' else 'lower_left' if style=='memory' else 'lower'),'boxes':boxes,'source':'approved word-timing; no copied text in metadata'}

def memory(im):return art.memory_border(im)

def static_keyframe(s):
 k=s['keyframe'];mode=k['render_mode'];t=k['time'];meta={'shot_id':s['id'],'time':t,'mode':mode,'actors':[],'props':s['prop_state'],'camera':s['camera_start']}
 if 'insert' in mode:
  im=opening_frame(round(t*30))[0] if s['id']=='S01' else insert_frame(mode,t)
 elif mode in ['shelter_medium_independent','studio_medium_independent','bridge_medium_independent']:
  q=background(s['scene_id'],int(t*30));casts=k['actors']
  if s['id']=='S03':meta['actors'].append(medium(q,253,195,'f','left','sad'));q.rect((57,153,170,159),C[7]);q.rect((102,128,145,152),C[6])
  elif s['id']=='S06':meta['actors'].append(medium(q,105,204,'m','side','sad'));picture(q,194,102,76,66,'portrait');q.rect((284,150,325,156),C[6]);q.rect((286,154,290,195),C[6]);q.rect((321,154,325,195),C[6])
  elif s['id']=='S15':meta['actors'].append(medium(q,164,204,'m','side','hold'));old_frame(q,211,132,69,52);q.rect((337,0,359,215),C[6]);meta['actors'].append(medium(q,369,203,'f','left','calm'))
  elif s['id']=='S19':
   m=medium(q,124,210,'m','side','reach');f=medium(q,265,210,'f','left','reach');meta['actors']=[m,f];folded(q,m['hands']['right'],f['hands']['right']);old_frame(q,209,110,27,18)
  else:meta['actors']=[medium(q,157,209,'m','side','reach'),medium(q,269,209,'f','left','reach')];art.tripod(q,53,145)
  im=q.im;meta['independently_drawn_medium']=True
 else:
  q=background(s['scene_id'],int(t*30))
  for c in k['actors']:
   c=dict(c)
   if s['id']=='S02' and c['who']=='f':c['x']=215
   if s['id']=='S26' and c['who']=='m':
    q.rect((180,159,202,162),C[7]);q.rect((182,163,185,175),C[6]);q.rect((198,163,201,175),C[6]);c['foot']=160
   pose=c['pose'];action={'calm':'idle','smile':'idle','sad':'look_down','step':'walk','camera':'grip','newprint':'grip','clip':'reach','listen':'look_up'}.get(pose,pose)
   if action not in ['idle','walk','reach','grip','look_up','look_down','tear','turn']:action='idle'
   targets=None
   if s['id']=='S12':targets={'right':[c['x'],142],'left':[c['x']-6,153]}
   if s['id']=='S22':
    if c['who']=='f':c['x']=214;action='reach';targets={'right':[196,139]}
    else:targets={'right':[189,154]}
   if s['id']=='S26' and c['who']=='m':targets={'right':[203,118]}
   m=actor(q,c['x'],c['foot'],c['who'],c['view'],action,frame=8,progress=.8 if action=='reach' else None,targets=targets);meta['actors'].append(m)
   prop=c.get('prop') or ''
   if 'camera_hand' in prop:art.camera(q,m['hands']['right'][0]-5,m['hands']['right'][1]-3)
   elif 'camera' in prop and s['id']!='S22':neck_camera(q,m)
   if 'old_photo' in prop:art.print_photo(q,c['x']-7,c['foot']-24,12,9,True)
   if 'new_photo' in prop:art.print_photo(q,c['x']-7,c['foot']-24,12,9,False)
   if 'tripod' in prop and s['id'] not in ['S22','S25']:folded(q,m['hands']['left'])
  if s['id']=='S02':
   for m in meta['actors']:q.line([(174 if m['who']=='m' else 237,62),m['hands']['left']],C[6],2)
   q.rect((195,142,199,146),C[12])
  if s['id']=='S05':art.camera(q,119,126);art.print_photo(q,131,125,18,12,True);q.line([(115,139),(150,139)],C[5],3);q.rect((151,135,155,138),C[13])
  if s['id']=='S08':meta['extras']=[passer(q,133,158,True,True),passer(q,170,158,False,False)]
  if s['id']=='S16':art.tripod(q,177,118)
  if s['id'] in ['S22','S23']:art.tripod(q,192 if s['id']=='S22' else 66,145)
  if s['id']=='S25':folded(q,meta['actors'][0]['hands']['right'],meta['actors'][1]['hands']['right'])
  if s['id']=='S26':old_frame(q,113,125,26,14)
  if s['id']=='S28':q.poly([(0,0),(37,0),(28,181),(0,216)],F['roof'][1])
  im=q.im
 if k.get('past_memory_border'):memory(im)
 style='chorus' if 'chorus' in s['music']['sections'][0] else 'memory' if k.get('past_memory_border') else 'verse'
 subtitle(im,t,style,'upper' if 'insert' in mode or s['id']=='S19' else None)
 return im,meta

def sample_frame(index):
 t=PREVIEW_START+index/30;s=next(s for s in SHOTS if s['start']<=t<s['end']);local=t-s['start'];f=round(local*30);sid=s['id'];q=background(s['scene_id'],f);people=[];props=[];camera=0
 if sid=='S19':
  # The initial old frame stays on the rear counter throughout the invitation.
  old_frame(q,204+round(5*ease(local/1.4)),110,27,18)
  u=ease((local-1.3)/1.2);Mtarget=point([146,191],[168,182],u);Ftarget=point([243,191],[221,182],u)
  Mleft=[102,191]
  if local>=5.6:
   z=ease((local-5.6)/.55);Mtarget=point([168,182],[135,182],z);Mleft=point([102,191],[133,182],z)
  if local>=6.2:
   z=ease((local-6.2)/.65);Mtarget=point([135,182],[146,191],z);Mleft=point([133,182],[105,191],z)
  m=medium(q,124,210,'m','side','reach',f,targets={'right':Mtarget,'left':Mleft})
  Fleft=point([287,191],[308,169],ease((local-5.2)/.7))
  fm=medium(q,265,210,'f','left','reach',f,targets={'right':Ftarget,'left':Fleft})
  a=fm['hands']['right'];b=m['hands']['right']
  if local<1.3:props.append(folded(q,a))
  elif local<4.7:props.append(folded(q,a,b))
  else:props.append(folded(q,m['hands']['left'] if local>=6.18 else b))
  people=[m,fm];props.append({'id':'old_photo_frame','owner':'rear_counter','position':[209,110],'leaves_store':False});props.append({'id':'tripod_ownership','owner':'F' if local<2.2 else 'both' if local<4.7 else 'M'})
  if local>5.2:props.append(neck_camera(q,fm))
 elif sid=='S20':
  # Real hand-to-lock and key contact, followed by a bounded turn and walk.
  if local<3.3:
   u=ease(local/.8);target=point([236,154],[238,126],u)
   if local>=1.4:target=point([238,126],[234,151],ease((local-1.4)/.9))
   m=actor(q,229,168,'m','side','reach',f,progress=u,targets={'right':target,'left':[219,151]})
   h=m['hands']['right']
   if local<2.3:
    turn=1 if .95<local<1.4 else 0;q.line([h,(h[0]+(0 if turn else 3),h[1]+(3 if turn else 0))],C[13]);q.rect((h[0]+1,h[1]-1,h[0]+2,h[1]+1),C[12])
   props.append(folded(q,m['hands']['left']));props.append({'id':'key','owner':'M_right_hand' if local<2.3 else 'M_pocket','position':h if local<2.3 else [234,151],'door_locked':local>=1.3})
   fm=actor(q,275,169,'f','side','grip',f)
  elif local<4.2:
   glance=ease((local-3.3)/.45) if local<3.75 else 1-ease((local-3.75)/.45)
   m=actor(q,229,168,'m','side','look_back',round((local-3.3)*30),progress=glance,targets={'left':[219,151]});props.append(folded(q,m['hands']['left']));fm=actor(q,275,169,'f','side','look_back',f,progress=.15)
  else:
   wf=max(0,round((local-4.2)*30));mx=231+walk_root(wf);fx=277+walk_root(wf)
   m=actor(q,mx,168,'m','side','walk',wf,targets={'left':[mx-10,151]});fm=actor(q,fx,169,'f','side','walk',wf);props.append(folded(q,m['hands']['left']))
  props.append(neck_camera(q,fm));people=[m,fm];props.append({'id':'old_photo_frame','owner':'inside_store_not_visible','leaves_store':False})
 elif sid=='S21':
  camera=min(16,f//9);q=background('riverside',f,camera)
  if local<3.7:
   wf=f;mx=112+walk_root(wf)-camera;fx=155+walk_root(wf)-camera
   m=actor(q,mx,177,'m','side','walk',wf,targets={'left':[mx-7,159]});fm=actor(q,fx,167,'f','side','walk',wf)
  elif local<4.5:
   mx=167-camera;fx=210-camera;m=actor(q,mx,177,'m','side','stop',round((local-3.7)*30),progress=ease((local-3.7)/.8),targets={'left':[mx-7,159]})
   if local<4.1:fm=actor(q,fx,167,'f','side','stop',round((local-3.7)*30),progress=ease((local-3.7)/.4))
   else:fm=actor(q,fx,167,'f','side','turn',round((local-4.1)*30),progress=ease((local-4.1)/.4))
  else:
   # Two reachable hand targets converge. A stable planted upper foot helps.
   mx=167-camera;fx=210-camera;u=ease((local-4.5)/1.0);meet=[189-camera,146]
   mt=point([mx+7,163],meet,u);ft=point([fx-7,153],meet,u)
   action='step_up' if local>=6.6 else 'reach';af=round((local-6.6)*30) if action=='step_up' else f
   m=actor(q,mx,177,'m','side',action,af,progress=None if action=='step_up' else u,targets={'right':mt,'left':[mx-8,159]})
   # She looks back over her shoulder while her planted feet still face up
   # the path. Keep anatomical foot identities stable through the head turn.
   fm=actor(q,fx,167,'f','side','look_back',f,progress=1,targets={'left':ft})
  props.append(folded(q,m['hands']['left']));props.append(neck_camera(q,fm));people=[m,fm]
 # Foreground frames bridge the edits; no alpha or full-frame black flash.
 transition=None
 for boundary,name in [(141.665,'door_jamb_match_cut'),(148.9378,'foliage_direction_match_cut')]:
  df=round((t-boundary)*30)
  if -5<=df<=5:
   x=192-df*34
   if name.startswith('door'):q.rect((x,0,x+47,215),C[6]);q.rect((x+3,0,x+7,215),C[12])
   else:art.bush(q,x,116,71,100,17)
   transition={'kind':name,'relative_frame':df,'x':x,'width':48 if name.startswith('door') else 71}
 cap=subtitle(q.im,t,'verse','upper' if sid=='S19' else None)
 for m in people:
  m['world_root']=[m['root'][0]+camera,m['root'][1]]
  for v in m['feet'].values():v['world_point']=[v['point'][0]+camera,v['point'][1]]
 return q.im,{'index':index,'global_time':round(t,8),'shot_id':sid,'local_frame':f,'camera':{'x':camera,'y':0,'zoom':1},'actors':people,'props':props,'subtitle':cap,'transition':transition,'all_elements_same_native_canvas':True}

def title_overlay(q,t):
 # Exact approved hand-drawn title mask, revealed as palette-safe pixel ranks.
 title=Image.open(R/'assets/titles/title-A.png').convert('RGBA');alpha=np.asarray(title)[:,:,3].copy();h,w=alpha.shape
 ranks=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])
 threshold=round(16*clamp((t-2.4)/(5.3-2.4)))
 if t>8:threshold=round(16*clamp((8.9-t)/.9))
 grid=np.tile(ranks,(math.ceil(h/4),math.ceil(w/4)))[:h,:w];alpha[grid>=threshold]=0;title.putalpha(Image.fromarray(alpha));q.im.paste(title,(38,75),title)
 credit_visible=False;credit_ranks={}
 for label,yy,on,off,colour in [('深情版',141,5.3,8.55,C[4]),('演唱 杜宣达',157,5.8,8.75,C[5])]:
  rank=round(16*min(clamp((t-on)/.35),clamp((off-t)/.35)));credit_ranks['version' if yy==141 else 'performer']=rank
  if rank:
   layer=Image.new('RGBA',(384,216),(0,0,0,0));text(layer,(99,yy),label,colour,12,center=True);a=np.asarray(layer)[:,:,3].copy();pattern=np.tile(ranks,(54,96));a[pattern>=rank]=0;layer.putalpha(Image.fromarray(a));q.im.paste(layer,(0,0),layer);credit_visible=True
 return {'title_visible':bool(np.any(alpha)),'title_complete':threshold==16,'credits_visible':credit_visible,'credit_ranks':credit_ranks,'reveal_threshold':threshold}

def opening_frame(index):
 t=index/30;im=insert_frame('wet_print_hands_insert',t);q=PX(key='darkroom');q.im=im;q.d=ImageDraw.Draw(im);q.rect((34,76,165,176),F['darkroom'][0]);meta=title_overlay(q,t)
 transition=None
 if t>=8.6:
  # The wet-paper edge becomes the awning edge before the first vocal; this
  # bounded opening preview actually shows entry into the first story scene.
  target=background('front',index);m=actor(target,177,167,'m','side','reach',max(0,index-258),progress=.4);f=actor(target,215,168,'f','left','reach',max(0,index-258),progress=.4)
  for a in [m,f]:target.line([(174 if a['who']=='m' else 237,62),a['hands']['left']],C[6],2)
  memory(target.im)
  width=round(384*clamp((t-8.6)/.3));q.im.paste(target.im.crop((0,0,width,216)),(0,0));q.d=ImageDraw.Draw(q.im)
  if width<384:q.rect((width,0,min(383,width+2),215),C[5])
  transition={'kind':'paper_edge_to_awning_pixel_wipe','target_shot':'S02','revealed_width':width,'lyrics_suppressed_until_approved_8_9364':True}
 return q.im,{'index':index,'global_time':t,'shot_id':'S01','camera':{'x':0,'y':0,'zoom':1},'title':meta,'props':[{'id':'last_roll_mirror_print','kind':'processed_wet_print','watermark':False}],'transition':transition,'no_lyrics':True,'music_source_start':0}
