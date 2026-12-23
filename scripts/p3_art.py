"""Original pixel production-design studies. Native rasters; no video render."""
from pathlib import Path
import math, random, json, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R=Path(__file__).resolve().parents[1];OUT=R/'art/p3-r1';AS=R/'assets';OUT.mkdir(parents=True,exist_ok=True)
FONT=AS/'fonts/Cubic_11.ttf'
# 16 shared inks/materials + 8 ten-colour lighting families = 96-colour master.
C=['#202c30','#334342','#55605a','#8b8e76','#d3c9a8','#f4e4be',
   '#523c35','#81533d','#bd8661','#edb88a','#3d645b','#63917a',
   '#b88648','#e2b967','#526c79','#a6b7ac']
F={
 'front':['#354349','#52636a','#798982','#a5b1a0','#ced0b5','#f0dfba','#6b6954','#9b8864','#bcaa7b','#dee1c5'],
 'studio':['#383b36','#565444','#7c7359','#a79a73','#d0bb88','#f1dba6','#5a7263','#829777','#b3b390','#e4c478'],
 'darkroom':['#272e33','#3e3d40','#595051','#7b6460','#a98b74','#d2b191','#5d4a48','#875b4c','#ae714e','#cc975b'],
 'shelter':['#34434e','#4a6270','#65828b','#8ca2a4','#b8c0b2','#ddd1b1','#4b655b','#7b8f77','#a8a67d','#d8b77d'],
 'stairwell':['#3b454b','#5b686c','#81918d','#b0bbae','#d9d7bc','#f1e5be','#6c786c','#9eaa87','#c4bd8f','#e6c783'],
 'riverside':['#3c5355','#587474','#779b96','#a5b8a5','#d2d4b4','#f4dfb0','#636f47','#9b9d5d','#c4b66b','#e6cf8c'],
 'bridge':['#3d595c','#5d7e7c','#87aaa0','#b9c9ad','#e2dfb8','#faedc8','#677855','#9eaa70','#cbbc75','#ecd398'],
 'roof':['#4f4c49','#756957','#a78b65','#cbae7e','#e6ca98','#f7dfac','#596e5b','#829775','#b2b586','#d3c28d']
}
def rgb(h):return tuple(bytes.fromhex(h.lstrip('#')))
MASTER=[rgb(c) for c in C]+[rgb(c) for arr in F.values() for c in arr]
assert len(MASTER)==96 and len(set(MASTER))==96

class PX:
 def __init__(self,w=384,h=216,key='front',alpha=False):
  self.w=w;self.h=h;self.s=w/384;self.p=F[key];self.rng=random.Random(117)
  self.im=Image.new('RGBA' if alpha else 'RGB',(w,h),(0,0,0,0) if alpha else self.p[4]);self.d=ImageDraw.Draw(self.im)
 def pt(self,p):return tuple(round(a*self.s) for a in p)
 def rect(self,box,c):self.d.rectangle(self.pt(box),fill=c)
 def poly(self,pts,c):self.d.polygon([self.pt(p) for p in pts],fill=c)
 def line(self,pts,c,width=1):self.d.line([self.pt(p) for p in pts],fill=c,width=max(1,round(width*self.s)))
 def ellipse(self,box,c):self.d.ellipse(self.pt(box),fill=c)
 def speckle(self,box,c,n=60,seed=2,size=1):
  rng=random.Random(seed)
  for _ in range(n):
   x=rng.randint(box[0],box[2]);y=rng.randint(box[1],box[3]);self.rect((x,y,x+size-1,y),c)

def text(im,xy,txt,fill=C[5],size=12,outline=C[0],shadow=True,center=False):
 # Cubic11 is naturally binary only at its 12px design size and multiples.
 assert size in (12,24,36)
 font=ImageFont.truetype(str(FONT),size);box=font.getbbox(txt);width=round(font.getlength(txt))
 mask=Image.new('L',(width+6,size+7));ImageDraw.Draw(mask).text((3-box[0],3-box[1]),txt,font=font,fill=255)
 assert set(mask.get_flattened_data()) <= {0,255}
 x,y=xy;x=round(x-width/2-3) if center else round(x-3);y=round(y-3)
 if shadow:im.paste(rgb(C[0]),(x+1,y+1),mask.filter(ImageFilter.MaxFilter(3)))
 if outline:im.paste(rgb(outline),(x,y),mask.filter(ImageFilter.MaxFilter(3)))
 im.paste(rgb(fill),(x,y),mask)
 return (x,y,x+mask.width,y+mask.height)

def bush(q,x,y,w=50,h=30,seed=1):
 p=q.p;rng=random.Random(seed)
 q.poly([(x,y+h),(x+2,y+11),(x+w//4,y+4),(x+w//2,y),(x+w-3,y+10),(x+w,y+h)],p[0])
 for _ in range(w*h//28):
  xx=rng.randrange(x,x+w);yy=rng.randrange(y+4,y+h)
  col=p[6] if yy>y+h*.65 else p[7] if yy>y+h*.35 else p[8]
  q.rect((xx,yy,xx+rng.randint(1,4),yy+1),col)
 for _ in range(w//6):
  xx=rng.randrange(x+2,x+w-2);yy=rng.randrange(y+3,y+h//2+3);q.rect((xx,yy,xx+2,yy),p[9])

def tree(q,x,y,spread=60,seed=3):
 q.poly([(x-4,y+80),(x-2,y+29),(x-11,y+17),(x-10,y+11),(x+2,y+27),(x+11,y+9),(x+14,y+9),(x+3,y+37),(x+5,y+80)],q.p[0])
 q.line([(x,y+75),(x,y+29),(x+9,y+14)],q.p[2],2)
 bush(q,x-spread//2,y,spread,35,seed)

def skyline(q,y):
 p=q.p
 q.rect((0,0,384,y+20),p[4]);q.rect((0,0,384,28),p[5])
 for x0,hh,ww in [(0,22,35),(28,33,44),(70,18,31),(101,27,53),(155,40,25),(181,25,60),(247,31,40),(282,20,47),(325,36,41),(363,22,30)]:
  q.rect((x0,y-hh,x0+ww,y+20),p[3]);q.line([(x0,y-hh),(x0+ww,y-hh)],p[2])
  for wx in range(x0+4,x0+ww-3,7):
   for wy in range(y-hh+6,y,9):q.rect((wx,wy,wx+2,wy+3),p[2])
 q.line([(0,y+9),(384,y+9)],p[2])

def ground(q,y=157):
 p=q.p;q.rect((0,y,384,216),p[2]);q.rect((0,y,384,y+5),p[1]);q.line([(0,y+7),(384,y+7)],p[4])
 for yy in range(y+16,216,14):
  q.line([(0,yy),(384,yy)],p[1])
  step=45+((yy-y)//3)
  for xx in range(-step,400,step):q.line([(xx+(yy%3)*8,yy),(xx+(yy%3)*8-10,yy+14)],p[1])
 q.speckle((1,y+8,382,214),p[3],180,33)

def bicycle(q,x,y):
 for cx in [x,x+28]:
  q.ellipse((cx-10,y-10,cx+10,y+10),C[0]);q.ellipse((cx-8,y-8,cx+8,y+8),q.p[2]);q.line([(cx-8,y),(cx+8,y)],q.p[4])
 q.line([(x,y),(x+11,y-17),(x+28,y),(x+6,y),(x+17,y-14)],C[12],2)
 q.line([(x+28,y),(x+22,y-22),(x+28,y-24)],C[0],2);q.line([(x+8,y-19),(x+16,y-19)],C[0],2)

def print_photo(q,x,y,w=20,h=17,water=True):
 q.rect((x,y,x+w,y+h),C[5]);q.rect((x+2,y+2,x+w-2,y+h-4),C[14]);q.poly([(x+2,y+h-4),(x+7,y+5),(x+12,y+9),(x+w-2,y+5),(x+w-2,y+h-4)],C[11])
 q.rect((x+7,y+6,x+8,y+10),C[7]);q.rect((x+12,y+6,x+13,y+10),C[12])
 if water:q.line([(x+2,y+3),(x+5,y+6),(x+3,y+10),(x+6,y+h-2)],C[15])

def camera(q,x,y):
 q.rect((x,y,x+10,y+6),C[0]);q.rect((x+1,y,x+9,y+1),C[12]);q.rect((x+1,y+2,x+2,y+5),C[2]);q.ellipse((x+4,y+1,x+8,y+5),C[4]);q.rect((x+5,y+2,x+7,y+4),C[0]);q.rect((x+7,y-1,x+9,y),C[2])

def tripod(q,x,y):
 q.line([(x,y),(x-12,y+30)],C[0],2);q.line([(x,y),(x+14,y+30)],C[0],2);q.line([(x,y),(x+2,y+30)],C[2]);q.rect((x-2,y-3,x+2,y),C[12]);camera(q,x-5,y-9)

def person(q,x,foot,who='m',view='front',pose='calm'):
 if view=='left':
  layer=PX(q.w,q.h,alpha=True);layer.p=q.p
  _person(layer,x,foot,who,'side',pose)
  box=layer.im.getbbox()
  if box:
   crop=layer.im.crop(box).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
   q.im.paste(crop,(2*round(x*q.s)-(box[2]-1),box[1]),crop)
  return
 _person(q,x,foot,who,view,pose)

def _person(q,x,foot,who='m',view='front',pose='calm'):
 # Original 49px actors; all coordinates rerasterized for the chosen grid.
 x=round(x);y=round(foot-49);female=who=='f';coat=C[12] if female else C[10];light=C[13] if female else C[11]
 tilt=1 if pose in ['sad','lookdown'] else -1 if pose=='listen' else 0
 side=view in ['side','left'];back=view=='back';direction=-1 if view=='left' else 1
 q.ellipse((x-9,foot-1,x+10,foot+1),q.p[1])
 # Clothing, skirt/trousers, and grounded shoes.
 if female:
  q.poly([(x-6,y+31),(x+6,y+31),(x+9,y+43),(x-8,y+43)],C[14]);q.line([(x-3,y+35),(x-4,y+41)],C[15]);q.line([(x+3,y+35),(x+5,y+41)],C[2])
  q.rect((x-5,y+44,x-3,y+47),C[9]);q.rect((x+4,y+44,x+6,y+47),C[9])
 else:
  q.poly([(x-6,y+31),(x+6,y+31),(x+6,y+46),(x+1,y+46),(x,y+35),(x-1,y+46),(x-6,y+46)],C[1]);q.line([(x-4,y+33),(x-4,y+44)],C[2]);q.line([(x+3,y+34),(x+3,y+44)],C[2])
 if pose=='step':
  q.rect((x-8,y+45,x-2,y+47),C[0]);q.rect((x+5,y+46,x+11,y+48),C[0])
 else:
  q.rect((x-7,y+47,x-2,y+48),C[0]);q.rect((x+2,y+47,x+8,y+48),C[0]);q.rect((x-6,y+47,x-4,y+47),C[3])
 q.poly([(x-6,y+19),(x+5,y+19),(x+8,y+23),(x+7,y+34),(x-7,y+34),(x-8,y+23)],C[0]);q.poly([(x-5,y+20),(x+4,y+20),(x+6,y+23),(x+5,y+33),(x-6,y+33),(x-6,y+24)],coat)
 q.rect((x-4,y+21,x-2,y+32),light);q.rect((x-1,y+20,x+1,y+27),C[4]);q.line([(x+1,y+27),(x+1,y+33)],C[0]);q.rect((x+2,y+28,x+4,y+29),light)
 if back:
  q.rect((x-4,y+21,x+3,y+30),coat);q.line([(x-5,y+23),(x+5,y+30)],C[6]);q.rect((x-4,y+31,x+4,y+31),light)
 # Arms encode distinct hand/shoulder silhouettes.
 left=[(x-7,y+23),(x-10,y+32),(x-8,y+35)];right=[(x+6,y+23),(x+9,y+31),(x+7,y+35)]
 if pose in ['reach','give']:right=[(x+6,y+23),(x+10,y+27),(x+18,y+27)]
 if pose in ['hold','newprint','camera','worry']:right=[(x+6,y+23),(x+9,y+28),(x+2,y+29)];left=[(x-7,y+23),(x-8,y+28),(x-2,y+30)]
 if pose=='tear':right=[(x+6,y+23),(x+10,y+21),(x+4,y+15)]
 if pose=='wave':right=[(x+6,y+23),(x+11,y+18),(x+12,y+10)]
 if pose=='clip':right=[(x+6,y+23),(x+10,y+10),(x+12,y-5)]
 for arm in [left,right]:
  q.line(arm,C[0],4);q.line(arm,coat,2);hx,hy=arm[-1];q.rect((hx-1,hy-1,hx+1,hy+1),C[9])
 if pose=='hold':print_photo(q,x-4,y+27,9,7)
 if pose=='newprint':print_photo(q,x-4,y+27,9,7,False)
 if pose=='camera':camera(q,x-4,y+26)
 if pose=='give':camera(q,x+15,y+24)
 # Neck and dark hair mass have stepped, noncircular outlines.
 q.rect((x-2,y+16,x+2,y+20),C[8]);hy=y+tilt
 q.poly([(x-5,hy+1),(x+4,hy),(x+7,hy+3),(x+7,hy+12),(x+5,hy+17),(x-5,hy+17),(x-7,hy+12),(x-7,hy+5)],C[0])
 if back:
  q.poly([(x-5,hy+2),(x+4,hy+1),(x+6,hy+4),(x+5,hy+15),(x-5,hy+16),(x-6,hy+7)],C[6]);q.rect((x-4,hy+3,x+1,hy+4),C[7]);q.rect((x+3,hy+5,x+4,hy+13),C[7])
 elif side:
  q.poly([(x-3,hy+5),(x+4,hy+5),(x+5,hy+9),(x+7,hy+10),(x+5,hy+11),(x+4,hy+15),(x-2,hy+16),(x-4,hy+12)],C[9]);q.rect((x+1,hy+11,x+4,hy+14),C[8]);q.rect((x+4,hy+9,x+4,hy+9),C[0]);q.rect((x+4,hy+13,x+5,hy+13),C[6])
  q.poly([(x-5,hy+3),(x+2,hy+1),(x+5,hy+4),(x+4,hy+6),(x-1,hy+6),(x-2,hy+12),(x-5,hy+13)],C[6]);q.rect((x-4,hy+4,x,hy+4),C[7])
 else:
  q.poly([(x-4,hy+5),(x+4,hy+5),(x+5,hy+9),(x+4,hy+14),(x+1,hy+16),(x-3,hy+15),(x-5,hy+11)],C[9]);q.rect((x-4,hy+12,x+3,hy+14),C[8]);q.rect((x-3,hy+8,x-2,hy+8),C[0]);q.rect((x+2,hy+8,x+3,hy+8),C[0]);q.rect((x-1,hy+12,x+1,hy+12),C[6]);q.rect((x-3,hy+10,x-2,hy+10),C[8]);q.rect((x+3,hy+10,x+4,hy+10),C[8])
  q.poly([(x-5,hy+3),(x-2,hy+1),(x+4,hy+2),(x+6,hy+5),(x+4,hy+7),(x+1,hy+4),(x-1,hy+7),(x-4,hy+6),(x-5,hy+10)],C[6]);q.rect((x-3,hy+3,x+1,hy+3),C[7])
  if pose=='smile':q.rect((x-1,hy+12,x+1,hy+12),C[9]);q.line([(x-1,hy+11),(x,hy+12),(x+2,hy+11)],C[6])
  if pose in ['sad','lookdown','tear']:q.rect((x-3,hy+8,x-2,hy+8),C[9]);q.rect((x+2,hy+8,x+3,hy+8),C[9]);q.line([(x-3,hy+9),(x-2,hy+10)],C[0]);q.line([(x+2,hy+10),(x+3,hy+9)],C[0])
  if pose=='surprise':q.rect((x,hy+12,x+1,hy+13),C[0])
 if female:
  q.rect((x-7,hy+8,x-5,hy+17),C[6]);q.rect((x+5,hy+8,x+6,hy+16),C[6]);q.line([(x-5,hy+3),(x+2,hy+2)],C[11]);q.rect((x-7,hy+4,x-6,hy+6),C[15])
 if pose=='tear' and not back:q.rect((x+3,hy+11,x+3,hy+14),C[15])
 if q.w>=480:q.rect((x-3,y+31,x-3,y+31),C[4]);q.rect((x+4,hy+5,x+4,hy+5),C[7])

def front(q,actors=True):
 p=q.p;ground(q,157)
 q.rect((0,0,384,155),p[3]);q.rect((0,8,384,13),p[2]);q.rect((0,17,384,18),p[4]);q.rect((0,100,384,156),p[2])
 # A lived-in facade: chipped plaster, cables, shutters, recessed doorway.
 q.speckle((1,22,383,98),p[2],170,41);q.speckle((2,23,383,98),p[4],80,91)
 for x in [8,367]:
  q.rect((x,6,x+4,151),p[1]);q.line([(x+4,6),(x+4,150)],p[4])
 q.line([(0,28),(70,33),(185,30),(284,34),(384,29)],C[0]);q.rect((294,27,297,31),C[0])
 q.rect((40,46,320,57),C[0]);q.rect((44,47,316,53),C[7]);q.rect((40,56,320,61),C[6])
 for x in range(42,319,9):q.poly([(x,57),(x+5,57),(x+3,65),(x-2,65)],C[12])
 q.rect((53,67,180,139),p[0]);q.rect((58,71,175,134),p[5]);q.rect((62,75,170,129),p[1]);q.rect((65,78,167,118),p[2])
 q.poly([(65,78),(97,78),(72,118),(65,118)],p[4]);q.poly([(117,78),(130,78),(102,118),(90,118)],p[3]);q.rect((111,72,114,135),p[0]);q.rect((59,119,173,123),p[0])
 for x,y,w in [(72,91,21),(122,85,27),(143,103,17)]:print_photo(q,x,y,w,18,False)
 q.rect((192,63,256,153),p[0]);q.rect((198,67,251,149),p[5]);q.rect((203,73,246,143),p[2]);q.rect((206,77,244,115),p[1]);q.poly([(206,77),(231,77),(211,115),(206,115)],p[4]);q.rect((204,117,246,120),p[0]);q.rect((238,124,241,127),C[13]);q.rect((192,149,259,156),p[1])
 q.rect((268,66,340,139),p[1]);q.rect((273,71,335,134),p[3]);
 for y in range(74,132,5):q.line([(274,y),(334,y)],p[2]);q.line([(274,y+1),(334,y+1)],p[4])
 q.rect((281,24,319,43),p[0]);q.rect((284,27,316,39),p[4]);camera(q,294,30)
 # Gutters, meters, potted herbs, small street furniture.
 q.rect((348,43,351,155),p[0]);q.rect((352,48,359,59),p[1]);q.rect((353,49,357,52),p[4])
 q.rect((21,126,37,154),C[7]);q.rect((19,124,38,129),C[12]);bush(q,17,104,24,23,3)
 q.rect((263,139,279,157),p[6]);bush(q,256,118,31,24,12)
 bicycle(q,309,155)
 for x,y,w in [(38,176,68),(177,190,49),(287,178,69)]:
  q.poly([(x,y),(x+w,y-2),(x+w-8,y+3),(x+8,y+5)],p[3]);q.line([(x+10,y+1),(x+w-13,y)],p[5]);q.line([(x+17,y+4),(x+w-26,y+3)],p[4])
 bush(q,-17,187,69,32,50);q.rect((361,120,364,214),p[0]);q.line([(356,130),(373,130)],p[1],2)
 if actors:person(q,185,167,'m','side','give');person(q,226,170,'f','front','hold')
 if FONT.exists():text(q.im,q.pt((117,28)),'留光照相',C[5],12,center=True)

def studio(q,actors=True):
 p=q.p;q.rect((0,0,384,216),p[2]);q.rect((0,0,384,16),p[0]);q.rect((0,17,384,20),p[4]);q.rect((0,150,384,216),p[1])
 for y in range(155,216,12):q.line([(0,y),(384,y)],p[0])
 for x in range(-60,420,45):q.line([(x,150),(x-35,216)],p[0])
 q.rect((13,30,128,129),p[0]);q.rect((17,34,124,125),p[5]);q.rect((23,40,119,117),p[3]);q.rect((69,35,73,122),p[0]);q.rect((17,78,124,82),p[0])
 q.poly([(23,41),(55,41),(25,118),(23,118)],p[5]);q.poly([(17,128),(125,128),(243,211),(122,215)],p[3]);q.speckle((31,48,115,116),p[4],45,1)
 # Exhibition wall, deep shelves, darkened photo backdrop.
 for x,y in [(150,35),(194,35),(151,80),(197,80)]:
  q.rect((x-2,y-2,x+31,y+29),p[0]);print_photo(q,x,y,27,25,False)
 q.rect((261,24,365,130),p[0]);q.rect((268,29,357,125),p[6]);q.rect((273,33,352,121),p[7])
 for x in range(277,353,13):q.line([(x,34),(x-2,119)],p[6])
 q.rect((254,125,368,133),p[0]);q.rect((256,129,366,133),p[3])
 for x in [32,48,91]:q.rect((x,126,x+3,157),C[6]);q.line([(x,133),(x+10,132)],C[7],2)
 q.rect((17,112,108,118),C[7]);q.rect((20,119,105,129),C[6]);camera(q,49,105);q.rect((77,106,95,111),C[5])
 q.rect((153,126,258,131),C[7]);q.rect((156,132,159,174),C[6]);q.rect((250,132,254,174),C[6]);q.rect((170,132,241,144),p[2]);q.rect((186,137,223,138),p[4]);print_photo(q,196,110,27,18)
 q.line([(199,111),(198,92),(205,75)],C[0],2);q.poly([(195,75),(208,72),(215,83),(190,83)],p[5]);q.line([(200,83),(200,87)],C[13])
 q.rect((300,143,325,147),p[0]);q.rect((301,147,304,170),p[0]);q.rect((321,147,324,170),p[0]);q.rect((302,120,322,142),p[1]);q.rect((304,122,320,137),p[3])
 tripod(q,327,115)
 bush(q,356,142,33,43,10);q.rect((366,178,383,206),C[7]);q.rect((361,173,383,181),C[12])
 q.poly([(0,180),(55,170),(81,188),(81,215),(0,215)],p[0]);q.rect((4,181,57,189),p[2]);q.rect((5,190,74,210),p[1]);q.rect((13,189,39,191),C[12])
 if actors:person(q,178,162,'m','side','hold');person(q,269,155,'f','left','calm')

def darkroom(q,actors=True):
 p=q.p;q.rect((0,0,384,216),p[0]);q.rect((0,10,384,147),p[1])
 for y in range(25,150,18):q.line([(0,y),(384,y)],p[0])
 for x in range(0,385,29):q.line([(x,11),(x,146)],p[0])
 q.rect((14,17,67,78),p[0]);q.rect((17,20,64,74),p[2]);q.rect((24,29,56,62),p[1]);q.ellipse((31,31,49,51),p[3])
 q.line([(75,26),(353,34)],C[0],2)
 for x,yy in [(96,28),(140,29),(188,31),(240,32),(292,34)]:
  print_photo(q,x,yy+2,25,26,x==188);q.rect((x+10,yy-1,x+13,yy+3),C[12])
 # Safelight is copper/amber, not whole-screen red wash.
 q.line([(310,0),(310,62)],C[0],2);q.poly([(298,62),(322,62),(327,76),(293,76)],p[0]);q.rect((299,66,321,74),p[9]);q.poly([(300,77),(320,77),(359,139),(262,139)],p[2]);q.poly([(305,78),(316,78),(331,132),(293,132)],p[3])
 q.rect((20,126,362,143),p[0]);q.rect((24,124,358,128),p[4]);q.rect((24,144,30,205),p[0]);q.rect((350,144,356,205),p[0]);q.rect((31,146,349,183),p[1])
 for x in [49,75,103,329]:
  q.rect((x,100,x+9,122),p[0]);q.rect((x+2,102,x+7,118),p[3]);q.rect((x+2,97,x+7,101),C[0])
 # Enlarger, tray, forceps, reels.
 q.rect((140,79,146,122),p[0]);q.rect((125,66,164,86),p[0]);q.rect((129,69,160,81),p[3]);q.rect((137,87,153,94),C[0]);q.rect((125,120,165,124),p[2]);q.rect((135,112,159,119),p[5])
 for x in [185,243]:
  q.rect((x,111,x+45,124),p[0]);q.rect((x+2,113,x+43,121),p[3]);q.line([(x+3,114),(x+40,114)],p[5]);print_photo(q,x+9,115,25,7)
 q.line([(284,119),(303,108),(307,110)],C[4],2)
 q.rect((0,188,384,216),p[0]);q.line([(0,190),(384,190)],p[2]);q.rect((51,157,97,185),p[2]);q.rect((55,160,92,180),p[0]);q.ellipse((64,160,83,179),p[3])
 q.poly([(357,0),(383,0),(383,216),(366,216),(361,173),(363,114),(357,59)],p[0])
 if actors:person(q,199,171,'m','side','newprint');person(q,333,163,'f','left','listen')

def shelter(q,actors=True):
 p=q.p;skyline(q,78);q.rect((0,90,384,216),p[2]);q.rect((0,110,384,154),p[1]);q.line([(0,133),(384,133)],p[4],2)
 for x in range(-15,385,37):q.rect((x,148,x+18,150),p[4])
 q.poly([(62,41),(310,41),(335,53),(44,53)],p[0]);q.line([(62,43),(309,43)],p[4]);q.rect((58,53,63,170),p[0]);q.rect((312,53,317,170),p[0]);q.rect((68,59,305,144),p[3]);q.rect((143,60,147,143),p[1]);q.rect((230,59,233,142),p[1]);q.line([(70,63),(301,63)],p[4]);q.poly([(72,65),(96,65),(74,140),(72,140)],p[4]);q.poly([(159,64),(177,64),(153,142),(150,142)],p[4])
 # Blank civic poster / route marks without UI or counting-map motif.
 q.rect((247,74,290,118),p[1]);q.rect((250,77,287,115),p[5]);q.rect((255,84,280,87),p[8]);q.line([(255,97),(281,97)],p[2]);q.line([(255,104),(273,104)],p[2])
 q.rect((91,139,218,145),p[0]);q.rect((93,139,217,141),p[8]);q.rect((100,146,104,169),p[0]);q.rect((206,146,210,169),p[0])
 tree(q,18,52,69,7);tree(q,363,39,82,9);q.rect((331,151,350,179),p[0]);q.rect((333,154,348,158),p[3])
 for x,y,w in [(4,180,71),(130,188,48),(261,183,70)]:q.line([(x,y),(x+w,y-1)],p[4],2);q.line([(x+8,y+5),(x+w-4,y+4)],p[3])
 q.poly([(0,207),(88,199),(113,216),(0,216)],p[0]);q.line([(0,207),(87,200)],p[6],2)
 if actors:person(q,174,170,'f','side','camera');person(q,238,171,'m','left','lookdown')

def stairwell(q,actors=True):
 p=q.p;q.rect((0,0,384,216),p[3]);q.rect((0,0,384,22),p[1]);q.rect((0,139,384,216),p[2]);q.rect((0,38,91,159),p[0]);q.rect((7,43,84,155),p[4]);q.rect((13,48,79,140),p[5]);q.rect((43,45,47,152),p[1]);q.rect((8,96,85,100),p[1])
 q.poly([(90,104),(221,159),(177,196),(26,153)],p[4])
 for i in range(8):
  y=105+i*12;x=157-i*13
  q.rect((x,y,384,y+11),p[1]);q.rect((x,y,384,y+3),p[4]);q.line([(x,y+8),(384,y+8)],p[2])
 q.line([(164,48),(321,154),(321,206)],p[0],3)
 for i in range(6):x=173+i*25;y=54+i*17;q.line([(x,y),(x,y+45)],p[0],2)
 q.rect((118,25,153,45),p[1]);q.rect((122,29,149,41),p[4]);q.rect((126,34,144,35),p[2]);q.rect((110,93,116,124),p[0]);q.line([(111,94),(115,94)],p[5])
 q.speckle((92,25,382,88),p[2],70,63);bush(q,-17,159,66,48,10);q.rect((7,200,46,215),p[6]);q.line([(0,212),(105,212)],p[0],3)
 if actors:person(q,148,163,'f','side','hold');person(q,243,143,'m','left','step')

def riverside(q,actors=True):
 p=q.p;skyline(q,68);q.rect((0,82,384,141),p[2]);q.line([(0,85),(384,85)],p[3])
 rng=random.Random(13)
 for _ in range(180):
  x=rng.randrange(384);y=rng.randrange(86,141);q.line([(x,y),(x+rng.randint(2,13),y)],p[rng.choice([1,3,4])])
 q.poly([(0,133),(241,124),(384,147),(384,216),(0,216)],p[1]);q.poly([(0,138),(243,130),(384,152),(384,157),(0,147)],p[4])
 for i in range(6):q.line([(0,148+i*12),(236,140+i*12),(384,165+i*12)],p[3],2)
 q.line([(17,119),(248,112),(379,139)],p[0],2)
 for x in [20,70,120,171,222]:q.line([(x,118-round(x/35)),(x,147-round(x/40))],p[0],2)
 tree(q,359,47,91,17);bush(q,-24,111,96,44,42);bush(q,327,160,76,50,99)
 for x,y in [(74,167),(88,188),(114,190)]:q.poly([(x,y),(x+4,y-2),(x+6,y),(x+3,y+2)],p[8])
 if actors:person(q,183,174,'f','side','camera');person(q,226,174,'m','left','sad')

def bridge(q,actors=True):
 p=q.p;skyline(q,83);q.rect((0,89,384,139),p[2]);q.rect((0,90,384,92),p[4]);q.speckle((0,94,383,138),p[3],200,9,3)
 # The far bank, road deck and truss recede, with stepped cast shadows.
 q.poly([(0,92),(123,81),(272,85),(384,100),(384,110),(0,104)],p[1])
 for x in range(0,385,14):q.line([(x,94),(x,104)],p[0])
 q.poly([(0,135),(384,119),(384,216),(0,216)],p[4]);q.poly([(0,166),(384,144),(384,160),(0,186)],p[3])
 for x in range(-30,430,49):q.poly([(x,137),(x+4,137),(x+66,216),(x+58,216)],p[2])
 q.line([(0,138),(384,122)],p[0],3);q.line([(0,142),(384,126)],p[5],2);q.line([(0,159),(384,143)],p[0],2)
 for x in range(5,385,25):q.line([(x,139-round(x/24)),(x,176-round(x/24))],p[1],3);q.line([(x+2,140-round(x/24)),(x+2,175-round(x/24))],p[5])
 q.line([(0,178),(384,162)],p[1],2)
 q.poly([(0,0),(25,0),(28,216),(0,216)],p[1]);q.rect((3,0,9,215),p[4]);q.line([(25,0),(29,215)],p[0],2)
 q.poly([(305,0),(323,0),(384,97),(384,119)],p[1]);q.line([(306,0),(384,116)],p[5],2)
 q.rect((43,12,47,139),p[1]);q.line([(45,14),(158,135)],p[1],2);q.line([(45,14),(290,128)],p[2],2)
 # Tiny bank activity is bounded to the far plane, not decoration around heads.
 bush(q,302,69,84,25,3);q.line([(92,35),(116,35)],p[5],2);q.line([(254,48),(280,48)],p[5],2)
 if actors:person(q,201,179,'m','side','calm');person(q,241,177,'f','left','reach');tripod(q,168,148)
 q.speckle((36,181,380,215),p[3],55,121)

def roof(q,actors=True):
 p=q.p;skyline(q,99);q.rect((0,120,384,216),p[1]);q.poly([(0,120),(384,106),(384,118),(0,135)],p[4]);q.rect((0,115,384,122),p[2]);q.line([(0,122),(384,109)],p[5],2)
 for y in range(139,216,14):q.line([(0,y),(384,y-15)],p[0])
 for x in range(-90,440,49):q.line([(x,130),(x+64,216)],p[0])
 # Rooftop darkroom hatch / water tank and paper-drying line.
 q.rect((12,48,90,134),p[0]);q.rect((16,51,85,130),p[2]);q.poly([(8,47),(59,31),(96,43),(89,51),(13,52)],p[3]);q.rect((29,71,66,132),p[0]);q.rect((34,75,63,130),p[1]);q.rect((55,101,58,103),C[13]);q.rect((80,52,84,128),p[4])
 q.rect((290,62,351,114),p[1]);q.ellipse((290,56,351,68),p[3]);q.rect((293,65,296,108),p[4]);q.rect((299,112,303,135),p[0]);q.rect((339,112,343,135),p[0]);q.line([(349,68),(362,68),(362,131)],p[0],3)
 q.line([(105,112),(283,118)],C[0]);q.line([(106,112),(106,168)],C[0],2);q.line([(282,118),(282,168)],C[0],2)
 for x,y in [(125,113),(161,114),(197,115),(236,117)]:print_photo(q,x,y+3,26,22,False);q.rect((x+11,y,x+13,y+5),C[12])
 q.rect((109,141,274,149),p[0]);q.rect((113,142,269,145),p[4]);q.rect((119,149,123,177),p[0]);q.rect((259,148,263,177),p[0]);camera(q,142,136)
 q.rect((111,122,143,141),C[6]);print_photo(q,114,125,26,14,True);q.line([(112,123),(121,123)],C[13])
 for x in [16,48,331,359]:
  q.rect((x,166,x+19,195),C[7]);q.rect((x-2,163,x+21,169),C[12]);bush(q,x-4,140,28,25,x)
 if actors:person(q,191,173,'m','side','clip');person(q,232,173,'f','left','newprint')
 bush(q,-12,199,84,23,1);q.line([(110,193),(287,185)],p[3],2)

SCENES={'front':front,'studio':studio,'darkroom':darkroom,'shelter':shelter,'stairwell':stairwell,'riverside':riverside,'bridge':bridge,'roof':roof}
def scene(key='front',w=384,actors=True):
 q=PX(w,round(w*9/16),key);SCENES[key](q,actors);return q.im

def title(q,x,y,variant='A',fill=C[5]):
 # Hand-drawn Chinese skeleton, not a font; lattice bridges / photo corners.
 def stroke(points,col=fill,w=3):q.line([(x+a,y+b) for a,b in points],col,w)
 # Offset shadow, then block strokes of 泪 and 桥.
 for ox,oy,col in [(1,2,C[0]),(0,0,fill)]:
  def st(points,w=3):q.line([(x+a+ox,y+b+oy) for a,b in points],col,w)
  st([(1,4),(5,7)]);st([(0,15),(4,18)]);st([(6,25),(2,34)])
  st([(14,3),(34,3),(34,35),(14,35),(14,3)],4);st([(14,14),(34,14)],3);st([(14,24),(34,24)],3)
  st([(48,14),(67,14)],3);st([(57,2),(57,36)],3);st([(56,16),(48,28)],3);st([(59,18),(66,25)],3)
  st([(73,7),(93,2)],3);st([(71,13),(96,13)],3);st([(81,10),(76,21),(69,27)],3);st([(84,13),(90,21),(98,25)],3);st([(77,25),(77,32),(72,37)],3);st([(90,25),(90,38)],3)
 if variant=='A':
  q.line([(x+13,y+42),(x+96,y+42)],C[12],2);q.line([(x+14,y+44),(x+95,y+44)],C[0]);q.line([(x+37,y+41),(x+43,y+35),(x+48,y+40)],C[13]);q.rect((x+5,y+31,x+6,y+35),C[15])
 else:
  for xx,yy,dx,dy in [(x-7,y-6,1,1),(x+104,y-6,-1,1),(x-7,y+43,1,-1),(x+104,y+43,-1,-1)]:q.line([(xx+dx*8,yy),(xx,yy),(xx,yy+dy*7)],C[13],2)
  q.line([(x+37,y+6),(x+39,y+14),(x+37,y+22),(x+41,y+31)],C[15])

def caption(im,txt,variant='verse',bg='front',active=4):
 w,h=im.size;s=w/384;p=F[bg];font=24 if variant=='chorus' else 12
 if variant=='chorus':
  # At most 7 characters/line for the large refrain variant.
  lines=[txt[i:i+7] for i in range(0,len(txt),7)][:2];y=18
  for line in lines:
   text(im,(w//2,y),line,C[5],24,center=True);y+=26
  d=ImageDraw.Draw(im);d.rectangle((round(w*.34),y+3,round(w*.66),y+4),fill=C[12])
 elif variant=='memory':
  x=round(w*.08);y=h-round(34*s);text(im,(x,y),txt,C[4],12,outline=C[6]);d=ImageDraw.Draw(im);d.line((x-6,y-2,x-6,y+12),fill=C[12],width=1);d.line((x-6,y+12,x+3,y+12),fill=C[12],width=1)
 else:
  y=h-round(27*s);text(im,(w//2,y),txt,C[5],12,center=True);f=ImageFont.truetype(str(FONT),12);left=round((w-f.getlength(txt))/2)
  # A finite prefix demonstrates per-character highlighting, no alpha.
  prefix=txt[:active];text(im,(left,y),prefix,C[13],12,outline=C[0]);d=ImageDraw.Draw(im);d.rectangle((left-8,y+5,left-7,y+6),fill=C[12])
 return im

def save_native(im,path,scale=5):
 path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
 if scale>1:im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST).save(path.with_name(path.stem+'-1080.png'))

def indexed_asset(im):
 # Exact master indices, with index255 reserved for fully transparent pixels.
 rgba=im.convert('RGBA');lookup={c:i for i,c in enumerate(MASTER)};out=Image.new('P',im.size)
 palette=[v for c in MASTER for v in c]+[0]*(768-len(MASTER)*3);out.putpalette(palette)
 out.putdata([255 if p[3]==0 else lookup[p[:3]] for p in rgba.get_flattened_data()]);out.info['transparency']=255
 return out

def labels_board():
 q=PX(384,432,'studio');q.rect((0,0,383,431),C[4]);text(q.im,(17,12),'角色设定 / 原创像素',C[0],12,outline=None,shadow=False)
 poses=['calm','smile','listen','sad','surprise','reach','hold','tear']
 for row,who in enumerate(['m','f']):
  y=45+row*190;text(q.im,(17,y),'男主 · 苔绿工作夹克' if who=='m' else '女主 · 赭金外套',C[0],12,outline=None,shadow=False)
  for j,view in enumerate(['front','side','back']):
   x=46+j*72;person(q,x,y+74,who,view,'calm');text(q.im,(x,y+80),['正面','侧面','背面'][j],C[1],12,outline=None,shadow=False,center=True)
  for j,pose in enumerate(poses):person(q,25+j*47,y+154,who,'front',pose)
  text(q.im,(12,y+164),'平静 微笑 倾听 低落 惊讶 伸手 持物 拭泪',C[1],12,outline=None,shadow=False)
 text(q.im,(17,420),'P3 静态姿态 · 动作条与流畅度在 P4 验证',C[1],12,outline=None,shadow=False)
 return q.im

def face_asset(who):
 # A separately authored close-up, not a scaled full-body sprite.
 q=PX(384,216,'studio');p=q.p;q.rect((0,0,384,216),p[1]);q.rect((15,12,368,202),p[2]);q.poly([(47,215),(72,151),(124,127),(240,126),(300,154),(326,215)],C[10] if who=='m' else C[12]);q.poly([(138,120),(144,163),(186,191),(222,156),(228,120)],C[8]);q.poly([(131,16),(209,11),(244,31),(254,86),(239,126),(210,153),(164,152),(124,121),(112,73)],C[0]);q.poly([(134,23),(213,21),(240,43),(245,100),(219,134),(185,150),(152,137),(125,104),(121,61)],C[9]);q.poly([(234,87),(241,101),(218,131),(188,147),(179,145),(210,128),(225,111)],C[8]);q.poly([(124,27),(159,11),(208,15),(242,34),(240,61),(218,50),(198,33),(180,53),(157,39),(141,67),(130,83),(119,76)],C[6]);q.poly([(139,24),(159,16),(196,19),(177,26),(148,31)],C[7]);q.rect((145,75,161,78),C[0]);q.rect((201,75,218,78),C[0]);q.rect((150,78,156,83),C[0]);q.rect((206,78,212,83),C[0]);q.rect((151,78,153,79),C[5]);q.rect((207,78,209,79),C[5]);q.line([(182,82),(179,100),(184,101)],C[8],2);q.line([(173,117),(189,118),(199,115)],C[6],2);q.rect((144,96,160,99),C[8]);q.rect((206,96,219,99),C[8])
 if who=='f':q.poly([(116,65),(129,76),(135,123),(121,135),(113,114)],C[6]);q.poly([(237,62),(249,64),(253,115),(241,134),(236,116)],C[6]);q.line([(133,28),(174,22),(204,27)],C[11],3);q.rect((124,34,130,45),C[15])
 q.poly([(133,152),(162,174),(180,215),(136,215)],C[11] if who=='m' else C[13]);q.poly([(222,151),(201,177),(188,215),(234,215)],C[2])
 return q.im

def read_lyrics():
 raw=(R/'analysis/lyrics.txt').read_text('utf-8').split('[LINES]')[1].split('[SCORE_EVENTS]')[0]
 return {s.split('\t')[0]:s.split('\t')[1] for s in raw.splitlines() if s.startswith('L')}

def photo_closeup():
 # Authored specifically for the insert shot, with readable shared history.
 q=PX(384,216,'studio');p=q.p
 q.rect((0,0,383,215),p[2])
 for y in range(9,216,13):q.line([(0,y),(384,y-3)],p[1])
 q.speckle((0,0,383,215),p[3],100,27)
 q.poly([(63,31),(317,24),(330,181),(74,190)],p[0])
 q.poly([(60,25),(314,19),(325,175),(71,184)],C[5]);q.poly([(74,36),(301,31),(309,151),(82,159)],C[14])
 # A bridge, two distinct actors and a deliberately imperfect paper surface.
 q.poly([(75,39),(301,34),(305,91),(79,99)],F['bridge'][4]);q.poly([(78,94),(305,88),(309,148),(83,155)],C[11])
 q.line([(78,104),(306,98)],C[0],2);q.line([(81,127),(308,121)],C[0],2)
 for x in range(91,308,22):q.line([(x,103),(x+1,127)],C[14],2)
 for x,female in [(155,False),(218,True)]:
  coat=C[12] if female else C[10]
  q.poly([(x-27,149),(x-21,115),(x-7,106),(x+11,106),(x+24,117),(x+29,148)],C[0]);q.poly([(x-23,147),(x-18,118),(x-5,110),(x+9,110),(x+21,120),(x+24,147)],coat)
  q.rect((x-5,107,x+5,117),C[8]);q.poly([(x-13,67),(x+8,64),(x+17,73),(x+16,96),(x+7,109),(x-7,109),(x-17,99),(x-19,82)],C[0]);q.poly([(x-12,75),(x+10,73),(x+13,88),(x+9,101),(x+2,106),(x-9,101),(x-14,91)],C[9]);q.poly([(x-15,71),(x-3,66),(x+9,69),(x+15,76),(x+10,81),(x+3,75),(x-4,82),(x-11,79),(x-15,93)],C[6]);q.line([(x-12,73),(x-2,70),(x+7,73)],C[7],2)
  q.line([(x-9,88),(x-6,89)],C[0],2);q.line([(x+4,89),(x+7,88)],C[0],2);q.line([(x-4,98),(x,100),(x+5,97)],C[6]);q.rect((x-7,112,x-3,144),C[13] if female else C[11])
  if female:q.line([(x-14,71),(x+1,68)],C[11],2);q.rect((x-18,82,x-14,103),C[6])
 q.line([(176,126),(188,133),(200,126)],C[9],4)
 # Water tide mark stays visible on the image and margin; no fake restoration.
 for dx in [0,2]:q.line([(91+dx,28),(99+dx,45),(95+dx,61),(103+dx,78),(98+dx,98),(108+dx,115),(103+dx,134),(112+dx,154),(109+dx,178)],C[15])
 q.speckle((85,40,107,155),C[4],50,18);q.poly([(301,20),(314,19),(315,33),(307,28)],C[4]);q.rect((72,164,98,170),C[13]);q.rect((75,166,95,167),C[12])
 q.line([(115,170),(147,169)],C[3]);q.line([(153,169),(176,168)],C[3]);q.rect((277,159,302,164),C[4])
 # Fingers and paper are separately outlined; faces are never covered.
 q.poly([(36,215),(44,178),(55,164),(63,163),(72,176),(84,191),(82,215)],C[8]);q.poly([(42,215),(49,180),(56,171),(61,169),(67,179),(75,193),(74,215)],C[9]);q.line([(56,178),(65,190)],C[8]);q.poly([(285,216),(289,190),(307,174),(315,170),(323,177),(330,196),(339,215)],C[8]);q.poly([(294,215),(296,192),(309,182),(315,177),(319,181),(324,198),(332,215)],C[9])
 return q.im

def memory_border(im):
 d=ImageDraw.Draw(im);w,h=im.size
 d.rectangle((0,0,w-1,h-1),outline=C[5],width=4)
 d.line((5,h-5,w-6,h-5),fill=C[12],width=1)
 return im

def story_studies():
 # Three narrative states, rather than reusing the same pair for both choruses.
 q=PX(384,216,'bridge');bridge(q,False);person(q,202,179,'m','side','tear');print_photo(q,187,158,13,10);q.line([(201,148),(207,158)],C[6]);camera(q,201,157)
 save_native(memory_border(q.im),OUT/'keyframes/first-bridge.png')
 save_native(scene('bridge'),OUT/'keyframes/climax-bridge.png')
 save_native(scene('roof'),OUT/'keyframes/ending-roof.png')
 d=json.loads((R/'story/story-data.json').read_text('utf-8'))
 mapping={'intro':'darkroom','verse1':'studio','section2a':'shelter','chorus1':'bridge','interlude':'studio','section2b':'stairwell','chorus2':'bridge','nonlexical_la':'bridge','outro':'roof','decay':'roof'}
 labels={'intro':'显影引子 / 现在','verse1':'共同生活与缺席 / 过去','section2a':'他回访空位 / 过去','chorus1':'独自面对 / 过去','interlude':'保留水痕 / 现在','section2b':'她提出邀请 / 现在','chorus2':'共同入画 / 现在','nonlexical_la':'一起收架 / 现在','outro':'晾出新照 / 稍后','decay':'共同空间 / 余韵'}
 board=Image.new('RGB',(768,1250),rgb(C[4]));entries=[]
 for i,s in enumerate(d['music_sections']):
  key=mapping[s['id']];im=scene(key)
  if s['id']=='chorus1':im=Image.open(OUT/'keyframes/first-bridge.png').convert('RGB')
  elif s['id'] in ['verse1','section2a']:memory_border(im)
  x=(i%2)*384;y=(i//2)*250;board.paste(im,(x,y));text(board,(x+7,y+220),f"{s['start']:.2f}–{s['end']:.2f}s  "+labels[s['id']],C[0],12,outline=None,shadow=False)
  entries.append({'section':s['id'],'start':s['start'],'end':s['end'],'scene':key,'design':labels[s['id']],'measured_full_film_colour_share':False})
 board.save(OUT/'colour-script-timed.png');(OUT/'colour-script.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n','utf-8')

def main():
 if (R/'docs/p3-gate1-submission.json').exists():raise RuntimeError('P3-r1 already submitted. Preserve this review batch; prepare a new version before regenerating.')
 assert FONT.exists();manifest=[];lyrics=read_lyrics()
 for key in SCENES:
  im=scene(key);save_native(im,OUT/f'scenes/{key}.png');manifest.append({'id':key,'native':[384,216],'file':f'scenes/{key}-1080.png','colours':len(im.getcolors(100000))})
 save_native(photo_closeup(),OUT/'props/watermarked-photo-closeup.png')
 save_native(scene('front',480),OUT/'grid-B-480.png',4);save_native(scene('front'),OUT/'grid-A-384.png')
 for who in ['m','f']:
  save_native(face_asset(who),OUT/f'characters/{who}-closeup.png')
 save_native(labels_board(),OUT/'characters/character-sheet.png',5)
 # Production source sprites are transparent and retain exact shared inks.
 (AS/'characters').mkdir(exist_ok=True)
 for who in ['m','f']:
  for view in ['front','side','back']:
   q=PX(384,216,'studio',alpha=True);person(q,192,142,who,view);q.im.crop((176,91,212,145)).save(AS/f'characters/{who}-{view}.png')
  for pose in ['calm','smile','listen','sad','surprise','reach','hold','tear']:
   q=PX(384,216,'studio',alpha=True);person(q,192,142,who,'front',pose);q.im.crop((173,91,215,145)).save(AS/f'characters/{who}-pose-{pose}.png')
 (AS/'props').mkdir(exist_ok=True);photo_closeup().save(AS/'props/old-photo-closeup.png')
 q=PX(384,216,'studio',alpha=True);camera(q,185,100);q.im.crop((184,98,198,108)).save(AS/'props/camera.png')
 (AS/'titles').mkdir(exist_ok=True)
 for variant in ['A','B']:
  q=PX(384,216,'studio',alpha=True);title(q,10,8,variant);q.im.crop((0,0,120,60)).save(AS/f'titles/title-{variant}.png')
 for variant in ['A','B']:
  im=scene('darkroom' if variant=='A' else 'front',actors=False);q=PX();q.im=im;q.d=ImageDraw.Draw(im)
  if variant=='A':q.rect((36,77,157,158),F['darkroom'][0]);title(q,47,86,'A');text(im,(101,142),'深情版',C[4],12,center=True);text(im,(101,158),'演唱 杜宣达',C[5],12,center=True)
  else:title(q,142,75,'B');text(im,(191,129),'深情版',C[4],12,center=True);text(im,(191,146),'演唱 杜宣达',C[5],12,center=True)
  save_native(im,OUT/f'titles/title-{variant}.png')
 backgrounds={'bright':'bridge','dark':'darkroom','warm':'studio','cool':'shelter'}
 for label,key in backgrounds.items():
  for var in ['verse','chorus','memory']:
   im=scene(key);caption(im,lyrics['L06' if var!='chorus' else 'L24'],var,key);save_native(im,OUT/f'subtitles/{label}-{var}.png')
  for variant in ['A','B']:
   im=scene(key,actors=False);q=PX();q.im=im;q.d=ImageDraw.Draw(im);title(q,142,64,variant);text(im,(192,120),'深情版',C[4],12,center=True);text(im,(192,138),'演唱 杜宣达',C[5],12,center=True);save_native(im,OUT/f'titles/{label}-{variant}.png')
 # Colour-script montage is a design board, not a storyboard or timed render.
 board=Image.new('RGB',(768,288),rgb(C[4]));b=ImageDraw.Draw(board)
 for i,key in enumerate(SCENES):
  x=(i%4)*192;y=(i//4)*144;mini=scene(key).resize((192,108),Image.Resampling.NEAREST);board.paste(mini,(x,y));text(board,(x+5,y+115),f'{i+1:02} '+{'front':'雨后 / 归还','studio':'暖室 / 缺席','darkroom':'铜光 / 显影','shelter':'湿冷 / 等待','stairwell':'斜光 / 选择','riverside':'绿影 / 走近','bridge':'烈日 / 同框','roof':'金光 / 保留'}[key],C[0],12,outline=None,shadow=False)
 board.save(OUT/'colour-script.png')
 if (R/'story/story-data.json').exists():story_studies()
 (AS/'palettes').mkdir(exist_ok=True)
 (AS/'palettes/master-96.json').write_text(json.dumps({'status':'P3 proposal awaiting GATE-1','colours':C+[c for arr in F.values() for c in arr],'shared':C,'scene_families':F},ensure_ascii=False,indent=2)+'\n','utf-8')
 for folder in ['characters','props','titles']:
  for p in (AS/folder).glob('*.png'):indexed_asset(Image.open(p)).save(p,transparency=255)
 allpng=[]
 for p in sorted(OUT.rglob('*.png')):
  im=Image.open(p);used={v[:3] if isinstance(v,tuple) else v for n,v in im.convert('RGB').getcolors(100000)};allpng.append({'path':p.relative_to(R).as_posix(),'size':list(im.size),'colours':len(used),'palette_violations':len(used-set(MASTER)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 (OUT/'manifest.json').write_text(json.dumps({'version':'P3-r1','production_grid':[384,216,5],'alternative_grid':[480,270,4],'grid_recommendation':'384x216; awaiting user GATE-1 confirmation','master_colours':96,'scene_studies':manifest,'assets':allpng,'source':'Original hand-authored pixel geometry, clustered textures, native bitmap text. No image/video model or reference-asset copying.','animation_status':'Not yet animated; P4 tests required.'},ensure_ascii=False,indent=2)+'\n','utf-8')
 print(json.dumps({'images':len(allpng),'palette_violations':sum(x['palette_violations'] for x in allpng),'output':str(OUT)},ensure_ascii=False))

if __name__=='__main__':main()
