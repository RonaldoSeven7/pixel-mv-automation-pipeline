"""P5 authored movement for S02–S13; native RGB, no border/subtitles.

Shared P3/P4 files are imported read-only. Every hand-held object is drawn from
the returned hand anchor (or an independently authored insert hand), never a
detached decorative sprite. This module performs no video encoding.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np
from PIL import Image,ImageDraw
import p4_engine as E

R=Path(__file__).resolve().parents[1]
C=E.C;F=E.F

def u_at(s,f):return E.clamp((max(0,int(f))/30)/max(.001,s['end']-s['start']))
def stage(u):return 'anticipation' if u<.17 else 'process' if u<.52 else 'contact_hold' if u<.70 else 'consequence' if u<.88 else 'settle'
def seg(u,a,b):return E.ease(E.clamp((u-a)/max(.001,b-a)))
def xy(a,b,u):return E.point(a,b,u)

def _meta(s,f,t,u):
 return {'shot_id':s['id'],'time':round(t,6),'local_frame':int(f),'actors':[],'props':[],'contacts':[],'action_phase':stage(u),'action_progress':round(u,6),'face_boxes':[],'critical_boxes':[],'camera':{'x':0,'y':0,'zoom':1},'native_resolution':[384,216],'outer_border_and_subtitle_applied':False}

def _add(meta,m,medium=False):
 meta['actors'].append(m)
 x,y=m['root']
 box=[x-22,y-96,x+22,y-49] if medium else [x-10,y-52,x+10,y-29]
 meta['face_boxes'].append(box);meta['critical_boxes'].append(box)
 return m

def _sad_medium(q,m,frame):
 x,foot=m['root'];y=foot-94+[0,0,-1,-1,0,0][(frame//14)%6]
 q.rect((x-6,y+29,x+7,y+34),C[9]);q.line([(x-4,y+33),(x+1,y+31),(x+5,y+33)],C[6])

def _anchor(meta,prop,owner,point,bounds=None):
 item={'id':prop,'owner':owner,'anchor':list(point)}
 if bounds:item['bounds']=bounds;meta['critical_boxes'].append(bounds)
 meta['props'].append(item);return item

def _contact(meta,who,hand,prop,point,required=True):
 meta['contacts'].append({'actor':who,'hand':hand,'prop':prop,'hand_point':list(point),'prop_point':list(point),'distance_px':0,'required':required})

def _clip(q,p):
 x,y=p;q.rect((x-1,y-2,x+2,y+2),C[12]);q.line([(x,y-1),(x+1,y+1)],C[5]);q.rect((x-2,y-1,x-1,y+1),C[6])

def _bag(q,handle,large=False):
 x,y=handle;w,h=(35,30) if large else (17,16)
 q.line([(x-w//3,y+6),(x-w//4,y),(x+w//4,y),(x+w//3,y+6)],C[0],2)
 q.rect((x-w//2,y+5,x+w//2,y+h),C[6]);q.rect((x-w//2+2,y+7,x+w//2-2,y+h-2),C[7]);q.line([(x-w//2+3,y+9),(x+w//2-3,y+9)],C[12]);q.rect((x-2,y+11,x+2,y+13),C[13]);E.folded(q,[x+w//2+3,y+4],[x+w//2+5,y+h+1])
 return [x-w//2,y,x+w//2+8,y+h+2]

def _camera_big(q,x,y):
 q.rect((x,y,x+70,y+39),C[0]);q.rect((x+3,y+2,x+67,y+10),C[12]);q.rect((x+54,y-5,x+65,y+1),C[2]);q.ellipse((x+22,y+5,x+56,y+36),C[4]);q.ellipse((x+28,y+11,x+50,y+31),C[0]);q.ellipse((x+33,y+16,x+45,y+27),C[14]);q.rect((x+6,y+14,x+16,y+33),C[2])

def _table(scene='studio'):
 q=E.background(scene,0);p=q.p;q.rect((0,0,383,215),p[2])
 for y in range(9,216,15):q.line([(0,y),(383,y-4)],p[1])
 q.speckle((2,2,381,214),p[3],85,917)
 return q

def _photo(q,x,y,w,h,kind='old',damaged=True):
 E.picture(q,x,y,w,h,kind)
 if kind=='old' and not damaged:
  q.rect((x+5,y+1,x+21,y+4),C[5]);q.rect((x+5,y+5,x+21,y+h-11),F['bridge'][4]);q.line([(x+5,y+h//2),(x+21,y+h//2)],C[14],2);q.rect((x+3,y+h-9,x+21,y+h-2),C[5])

def _insert_actor(meta,who,hands,face=None,root=None):
 m={'who':who,'action':'independently_authored_insert','hands':hands,'feet':{},'root':root or [0,0],'asset_type':'independently_authored_insert','hand_target_errors':{k:0 for k in hands}}
 meta['actors'].append(m)
 if face:meta['face_boxes'].append(face);meta['critical_boxes'].append(face)
 return m

def _insert_hand(q,p,who='m',entry='right',open_hand=False):
 x,y=p;coat=C[10] if who=='m' else C[12]
 if entry=='right':
  q.poly([(383,y-21),(x+25,y-17),(x+9,y-9),(x+8,y+11),(x+27,y+17),(383,y+27)],coat)
  q.poly([(x+25,y-13),(x+8,y-11),(x-5,y-4),(x-9,y+3),(x-2,y+10),(x+11,y+10),(x+24,y+13)],C[9]);q.line([(x+9,y-5),(x-2,y+2)],C[8],2)
 elif entry=='left':
  q.poly([(0,y-20),(x-24,y-15),(x-8,y-8),(x-6,y+12),(x-23,y+17),(0,y+23)],coat)
  q.poly([(x-24,y-12),(x-8,y-10),(x+6,y-4),(x+9,y+4),(x+2,y+11),(x-11,y+10),(x-23,y+12)],C[9]);q.line([(x-8,y-4),(x+2,y+3)],C[8],2)
 else:
  q.poly([(x-22,215),(x-18,y+24),(x-9,y+6),(x+9,y+6),(x+20,y+25),(x+26,215)],coat)
  q.poly([(x-13,y+26),(x-10,y+5),(x-3,y-6),(x+3,y-7),(x+10,y+4),(x+14,y+25)],C[9]);q.line([(x-4,y+5),(x+5,y+15)],C[8],2)

def _plain_walk(q,x0,foot,who,view,lf,rate=1,**kwargs):
 af=max(0,int(lf))*rate;direction=-1 if view=='left' else 1
 x=x0+E.walk_root(af,direction)
 m=E.actor(q,x,foot,who,view,'walk',af,**kwargs)
 m['output_pose_rate']=15*rate
 return m

def _S02(s,f,t,u,meta):
 q=E.background('front',f)
 # The accepted opening ends with the same two casts and 40% reach pose.
 catch=seg(u,.12,.43);pocket=seg(u,.69,.88)
 mr=xy([194,145],[196,143],catch);fr=xy([200,145],[199,142],catch)
 if u>.58:mr=xy([196,143],[185,150],seg(u,.58,.70))
 if u>.69:fr=xy([199,142],[185,150],pocket)
 m=_add(meta,E.actor(q,177,167,'m','side','reach',f,progress=.4+.6*catch,targets={'left':[174,141],'right':mr}))
 # One short approach makes the second hand-to-pocket gesture physically
 # reachable; no remote hand is stretched from the original 215px mark.
 left=[232,140] if u<.63 else xy([232,140],[213,149],seg(u,.63,.79))
 walk_start=round(.63*(s['end']-s['start'])*30);lf=f-walk_start
 if lf<0:ff=_add(meta,E.actor(q,215,168,'f','left','reach',f,progress=.4+.6*catch,targets={'left':left,'right':fr}))
 elif lf<24:ff=_add(meta,_plain_walk(q,213,168,'f','left',lf,targets={'left':left,'right':fr}))
 elif lf<48:ff=_add(meta,E.actor(q,202,168,'f','left','stop',lf-24,progress=(lf-24)/23,targets={'left':left,'right':fr}))
 else:ff=_add(meta,E.actor(q,202,168,'f','left','reach',f,progress=pocket,targets={'left':left,'right':fr}))
 # Canopy poles are gripped at hand and brace the canopy at their upper end.
 q.line([(174,62),m['hands']['left']],C[6],2)
 q.line([(237,62),ff['hands']['left'] if u<.63 else [239,155]],C[6],2)
 if u<.43:
  cp=xy(ff['hands']['right'],m['hands']['right'],catch)
  if u<.2:cp[1]-=E.lerp(5,0,seg(u,.12,.2))
  owner='F' if u<.25 else 'M'
 else:cp=m['hands']['right'];owner='M'
 _clip(q,cp);_anchor(meta,'wood_clip_1',owner,cp,[cp[0]-2,cp[1]-3,cp[0]+3,cp[1]+3]);_contact(meta,owner,'right','wood_clip_1',cp,u>=.28)
 if u>.69:
  second=ff['hands']['right'] if u<.88 else [185,150]
  _clip(q,second);_anchor(meta,'wood_clip_2','F' if u<.88 else 'M_pocket',second)
  if u<.88:_contact(meta,'F','right','wood_clip_2',second)
 meta['critical_boxes']+=[[164,131,210,158]];meta['support_poles']=[{'top':[174,62],'grip':m['hands']['left']},{'top':[237,62],'grip':ff['hands']['left'] if u<.63 else None}]
 return q.im

def _S03(s,f,t,u,meta):
 q=E.background('shelter',f);q.rect((57,153,170,159),C[7]);q.rect((61,159,64,194),C[6]);q.rect((162,159,165,194),C[6])
 bx=E.lerp(320,253,seg(u,0,.2)) if u<.2 else 253
 if u>.83:bx=E.lerp(253,344,seg(u,.83,1))
 by=195+([0,1,0,-1][(f//4)%4] if u<.2 or u>.83 else 0)
 carry=[bx-28,by-33];placed=[191,154]
 bagpoint=xy(carry,placed,seg(u,.2,.37)) if u<.37 else placed
 if u>.76:bagpoint=xy(placed,carry,seg(u,.76,.86))
 target=bagpoint if .18<u<.87 else carry
 woman=_add(meta,E.medium(q,bx,by,'f','left','sad',f,targets={'right':target,'left':[bx+23,by-22]}),True)
 _sad_medium(q,woman,f)
 if .38<u<.64:
  # Slow change of the gaze and shoulder, while the empty dry place stays.
  q.line([(bx-9,by-73),(bx-5,by-72)],C[6]);q.rect((bx-8,by-71,bx-7,by-70),C[0])
 bounds=_bag(q,bagpoint,True);_anchor(meta,'bag_with_folded_tripod','F' if u<.37 or u>.76 else 'dry_floor',bagpoint,bounds)
 if u<.37 or u>.76:_contact(meta,'F','right','bag_with_folded_tripod',woman['hands']['right'])
 meta['empty_place_box']=[86,161,166,194];meta['critical_boxes'] += [[175,145,218,190]]
 meta['departure_direction']='right' if u>.83 else None
 return q.im

def _S04(s,f,t,u,meta):
 q=_table();spill=seg(u,.18,.48);rescue=seg(u,.27,.58);release=seg(u,.77,.94)
 anticipation=seg(u,0,.18)
 cam=[E.lerp(96,61,seg(u,.13,.43)),E.lerp(90,72,seg(u,.13,.43))]
 if u>.77:cam=xy(cam,[103,92],release)
 photo=[E.lerp(219,235,rescue),E.lerp(103,89,rescue)]
 q.rect((photo[0]-4,photo[1]-4,photo[0]+121,photo[1]+88),C[6]);_photo(q,*photo,117,84,'old',False)
 if spill>0:
  pts=[(photo[0]+10,photo[1]+1),(photo[0]+15,photo[1]+17),(photo[0]+11,photo[1]+30),(photo[0]+17,photo[1]+43),(photo[0]+14,photo[1]+81)];n=max(2,math.ceil(spill*len(pts)));q.line(pts[:n],C[15],2)
 # Cup rotates by redrawn integer outlines, not a transformed bitmap.
 cx=164;cy=65+round(6*spill);rim_tilt=round(3*anticipation+8*spill)
 q.poly([(cx-10,cy-12),(cx+12,cy-8+rim_tilt),(cx+7,cy+17),(cx-13,cy+10)],C[4]);q.line([(cx-10,cy-11),(cx+11,cy-7+rim_tilt)],C[0],2)
 if spill>0:
  end=E.point([178,87],[photo[0]+13,photo[1]+27],spill);q.line([(174,83),(196,102),end],C[15],3)
  for j in range(4):
   yy=91+(f//2+j*9)%39;q.rect((184+j*9,yy,185+j*9,yy+2),C[15])
 mh=[cam[0]+29,cam[1]+31];fh=[photo[0]+12,photo[1]+43]
 _insert_hand(q,mh,'m','left');_camera_big(q,*cam);_insert_hand(q,fh,'f','right')
 # Before the large rescue motion, the thumb visibly tightens around the
 # leather camera grip as the elbow begins to tip the cup. This is a finite
 # articulated anticipation, not background motion added to break a hold.
 squeeze=min(3,f//8) if u<.77 else E.lerp(3,0,release)
 q.line([(cam[0]+10,cam[1]+18+squeeze),(cam[0]+14,cam[1]+21+squeeze),(cam[0]+17,cam[1]+20+squeeze)],C[9],3)
 q.line([(cam[0]+11,cam[1]+21+squeeze),(cam[0]+14,cam[1]+23+squeeze)],C[8])
 # F's other hand receives the strap only after the camera is safely down.
 strap_end=xy([cam[0]+65,cam[1]+13],[photo[0]-8,photo[1]+50],release)
 q.line([(cam[0]+4,cam[1]+6),(cam[0]+1,cam[1]+51),strap_end,(cam[0]+65,cam[1]+6)],C[6],2)
 _insert_actor(meta,'m',{'right':mh});_insert_actor(meta,'f',{'left':fh,'right':strap_end})
 _anchor(meta,'camera','M' if u<.85 else 'dry_table',mh,[cam[0],cam[1]-5,cam[0]+70,cam[1]+40]);_contact(meta,'M','right','camera',mh,u<.85)
 _anchor(meta,'old_photo','F_left',fh,[photo[0],photo[1],photo[0]+117,photo[1]+84]);_contact(meta,'F','left','old_photo',fh)
 _anchor(meta,'camera_strap','F_right' if u>.85 else 'camera',strap_end)
 meta['anticipation_thumb_squeeze_px']=squeeze;meta['cup_rim_tilt_px']=rim_tilt
 meta['watermark']={'side':'left','visible_progress':spill,'formed_by_spill':True};meta['critical_boxes']+=[[146,52,227,143]]
 return q.im

def _S05(s,f,t,u,meta):
 q=E.background('stairwell',f);px=129;py=132
 # The platform has a readable dry ledge supporting the returned group.
 q.rect((110,143,168,147),F['stairwell'][1]);q.line([(110,142),(168,142)],F['stairwell'][4])
 place=seg(u,.06,.31);fx=146 if u<.34 else 146+E.walk_root(round((u-.34)*(s['end']-s['start'])*30)*2)
 if u<.34:
  woman=_add(meta,E.actor(q,fx,153,'f','front','reach',f,progress=place,targets={'right':xy([152,137],[141,136],place),'left':xy([137,137],[125,132],place)}))
 else:
  lf=max(0,f-round(.34*(s['end']-s['start'])*30));woman=_add(meta,_plain_walk(q,148,153,'f','side',lf,rate=2))
 if u<.31:
  hand=woman['hands']['left'];campos=[hand[0]-5,hand[1]-3];E.art.camera(q,*campos);paperpos=woman['hands']['right'];E.art.print_photo(q,paperpos[0]-7,paperpos[1]-4,13,9,True)
  _anchor(meta,'camera','F_left',hand);_contact(meta,'F','left','camera',hand)
  _anchor(meta,'old_photo','F_right',paperpos);_contact(meta,'F','right','old_photo',paperpos)
 else:
  E.art.camera(q,119,130);E.art.print_photo(q,134,129,19,12,True);q.ellipse((155,134,159,138),C[13]);q.line([(158,137),(163,140)],C[13],2)
  q.poly([(113,141),(119,137),(139,138),(147,142),(146,145),(113,145)],C[4]);q.line([(121,139),(120,144)],C[5]);q.line([(132,140),(141,143)],C[3])
  for prop,p in [('camera',[124,133]),('old_photo',[144,135]),('keys',[157,136]),('folded_apron',[129,142])]:_anchor(meta,prop,'platform',p)
 # Delayed entry from the doorway, then a real rightward step toward returns.
 start=round(.47*(s['end']-s['start'])*30);lf=f-start
 if lf<0:man=_add(meta,E.actor(q,92,149,'m','side','idle',f))
 elif lf<96:man=_add(meta,_plain_walk(q,94,149,'m','side',lf))
 elif lf<120:man=_add(meta,E.actor(q,141,149,'m','side','stop',lf-96,progress=(lf-96)/23))
 else:
  take=seg(u,.90,.98);man=_add(meta,E.actor(q,141,149,'m','side','reach',lf,progress=take,targets={'left':xy([124,133],[128,129],take),'right':xy([144,135],[145,130],take)}))
  if u>.94:
   # Lift the complete returned bundle from the platform with both actual
   # hands; the next shot can truthfully begin with these things recovered.
   q.rect((111,124,166,142),F['stairwell'][3]);lh=man['hands']['left'];rh=man['hands']['right'];q.line([lh,rh],C[4],3);E.art.camera(q,lh[0]-5,lh[1]-3);E.art.print_photo(q,rh[0]-7,rh[1]-5,13,9,True);q.ellipse((rh[0]-1,rh[1]+1,rh[0]+2,rh[1]+4),C[13])
   meta['props']=[p for p in meta['props'] if p['id'] not in ['camera','old_photo','keys','folded_apron']]
   for prop,point in [('camera',lh),('old_photo',rh),('keys',rh),('folded_apron',lh)]:_anchor(meta,prop,'M_returned_bundle',point)
   _contact(meta,'M','left','camera',lh);_contact(meta,'M','right','old_photo',rh)
 if u>.34:
  bp=[woman['root'][0]-5,woman['root'][1]-18];q.line([(bp[0]+4,bp[1]-15),(bp[0]-6,bp[1]+4)],C[6],2);_bag(q,bp);_anchor(meta,'bag_with_folded_tripod','F_shoulder',bp)
 meta['critical_boxes']+=[[110,124,168,148]];meta['return_group_on_platform']=u>=.31
 return q.im

def _S06(s,f,t,u,meta):
 q=E.background('studio',f);put=seg(u,.15,.41);cover=seg(u,.43,.77)
 E.old_frame(q,194,109,76,66);px=E.lerp(132,154,cover);py=E.lerp(126,111,cover)
 E.picture(q,px,py,110,79,'portrait')
 q.rect((284,150,325,156),C[6]);q.rect((286,154,290,195),C[6]);q.rect((321,154,325,195),C[6]);q.ellipse((105,177,132,185),C[6]);q.ellipse((108,179,129,183),F['studio'][3])
 left=xy([91,181],[118,179],put);right=[px+2,py+51]
 man=_add(meta,E.medium(q,105,204,'m','side','sad',f,targets={'left':left,'right':right}),True)
 _sad_medium(q,man,f)
 key=man['hands']['left'] if u<.41 else [118,181];q.ellipse((key[0]-2,key[1]-2,key[0]+2,key[1]+2),C[13]);q.line([(key[0]+1,key[1]+1),(key[0]+5,key[1]+4)],C[13])
 _anchor(meta,'keys','M_left' if u<.41 else 'dish',key);_contact(meta,'M','left','keys',key,u<.41)
 _anchor(meta,'portrait','M_right' if u<.77 else 'in_front_of_old_frame',man['hands']['right'],[px,py,px+110,py+79]);_contact(meta,'M','right','portrait',man['hands']['right'],u<.77)
 _anchor(meta,'old_photo','behind_portrait',[220,146]);_anchor(meta,'camera','shelf',[54,109]);meta['empty_chair_box']=[284,150,325,195]
 return q.im

def _S07(s,f,t,u,meta):
 q=_table('darkroom');q.rect((59,39,310,185),C[5]);q.rect((65,45,304,174),F['studio'][1]);q.rect((86,86,137,140),C[6]);q.rect((92,93,132,132),F['studio'][3]);q.line([(91,141),(91,164)],C[6],3);q.line([(134,141),(134,164)],C[6],3)
 E.medium(q,258,174,'f',pose='sad',frame=0)
 # Only the photographed woman is static; the live hand pushes the mask.
 sweep=seg(u,.27,.74);mx=E.lerp(75,248,sweep);q.rect((mx,39,mx+78,181),C[4]);q.rect((mx+1,40,mx+9,179),C[5])
 hp=xy([352,143],[mx+15,141],seg(u,.03,.21)) if u<.21 else [mx+15,141]
 if u>.82:hp=xy(hp,[364,158],seg(u,.82,1))
 _insert_hand(q,hp,'m','right');_insert_actor(meta,'m',{'right':hp});_anchor(meta,'mask_paper','M_right' if .21<u<.82 else 'table',[mx+15,141],[mx,39,mx+78,181]);_contact(meta,'M','right','mask_paper',hp,.21<u<.82)
 _anchor(meta,'old_single_sample','table',[186,111],[59,39,310,185]);meta['empty_chair_revealed']=mx>140;meta['critical_boxes']+=[[86,86,137,165]]
 return q.im

def _S08(s,f,t,u,meta):
 q=E.background('shelter',f);wf=min(f,71)
 if f<72:m=_add(meta,_plain_walk(q,320,170,'m','left',wf,rate=2))
 elif f<96:m=_add(meta,E.actor(q,249,170,'m','left','stop',f-72,progress=(f-72)/23))
 elif f<140:m=_add(meta,E.actor(q,249,170,'m','left','reach',f-96,progress=(f-96)/43))
 elif f<174:m=_add(meta,E.actor(q,249,170,'m','left','withdraw',f-140,progress=(f-140)/33))
 else:m=_add(meta,E.actor(q,249,170,'m','left','turn',f-174,progress=min(1,(f-174)/28)))
 # A different pair makes space for one another; not clones of the leads.
 a=E.passer(q,E.lerp(143,132,seg(u,.19,.54)),158,True,.36<u<.73);b=E.passer(q,E.lerp(184,169,seg(u,.40,.73)),158,False,False)
 meta['extras']=[a,b];meta['prop_absence_enforced']=['camera','old_photo'];meta['empty_place_box']=[91,139,218,169]
 return q.im

def _S09(s,f,t,u,meta):
 if u<.73:
  q=_table();lift=seg(u,.23,.64)
  # Both hands and the paper share the same small breath-driven rise. The
  # tabletop and frame stay fixed; this is an actual held-object articulation.
  hold_breath=[0,1,1,0,-1,-1][(f//9)%6];py=E.lerp(39,24,lift)+hold_breath
  q.rect((64,19,321,183),C[6]);q.rect((70,25,315,177),F['studio'][1]);E.picture(q,256,131,105,69,'portrait')
  q.poly([(72,py+7),(310,py+8),(316,py+154),(77,py+158)],C[4]);E.picture(q,80,py,224,143,'old')
  lh=[82,py+132];rh=[306,py+131];_insert_hand(q,lh,'m','left');_insert_hand(q,rh,'m','right');_insert_actor(meta,'m',{'left':lh,'right':rh})
  # Native finger creases firm and relax against the two actual lower edges;
  # the paper-border sheen changes with that one-pixel wrist angle.
  pressure=[0,1,2,1][(f//14)%4]
  q.line([(lh[0]-5,lh[1]+2),(lh[0]+1,lh[1]+pressure),(lh[0]+5,lh[1]+2)],C[8])
  q.line([(rh[0]-5,rh[1]+2),(rh[0]-1,rh[1]+pressure),(rh[0]+4,rh[1]+2)],C[8])
  q.line([(87,py+3),(119,py+3+(1 if hold_breath>0 else 0))],C[4])
  _anchor(meta,'old_photo','M_both_hands',[193,py+70],[80,py,304,py+143]);_anchor(meta,'protective_backboard','under_old_photo',[196,py+144]);_contact(meta,'M','left','old_photo',lh);_contact(meta,'M','right','old_photo',rh)
  meta['internal_edit']='paper_hand_match_to_medium_at_0.73'
  meta['paper_hold_breath_px']=hold_breath;meta['paper_grip_pressure_phase']=pressure
  return q.im
 q=E.background('studio',f);v=seg(u,.73,1);camera_hand=xy([208,181],[182,166],v);paper_hand=xy([161,181],[187,187],seg(u,.73,.91))
 m=_add(meta,E.medium(q,177,210,'m','side','hold',f,targets={'left':paper_hand,'right':camera_hand}),True)
 _sad_medium(q,m,f)
 # The old original slides into the inner pocket, not into the new-print tray.
 pp=[paper_hand[0]-7,E.lerp(paper_hand[1]-10,194,seg(u,.87,.97))];E.art.print_photo(q,pp[0],pp[1],16,11,True)
 if u>.91:q.rect((pp[0]-1,193,pp[0]+17,207),C[10]);q.line([(pp[0]-1,193),(pp[0]+17,193)],C[11])
 if u<.94:
  q.line([(camera_hand[0]-4,camera_hand[1]),(171,157),(184,156),(camera_hand[0]+4,camera_hand[1])],C[6],2);E.art.camera(q,camera_hand[0]-5,camera_hand[1]-3)
 else:E.neck_camera(q,m)
 _anchor(meta,'old_photo','M_inner_pocket' if u>.94 else 'M_left',paper_hand);_anchor(meta,'camera','M_chest' if u>.94 else 'M_right',camera_hand)
 meta['internal_edit']='matched_insert_to_medium';meta['critical_boxes']+=[[165,151,200,205]]
 return q.im

def _climb(q,x,foot,frame,progress,targets=None):
 # Reuse the approved upper-body raster, but author real two-level legs.
 # This avoids moving a planted shoe when the root rises up the step.
 u=E.clamp(progress);bx=E.lerp(x,x+7,u);fy=E.lerp(foot,foot-4,u)
 layer=E.PX(alpha=True);layer.p=q.p;m=E.actor(layer,bx,fy,'m','side','grip',0,targets=targets)
 hip=m['hip'];cut=hip[1]-1;upper=layer.im.crop((0,0,384,cut+1));rq=E.PX(alpha=True);rq.p=q.p
 r=xy([x+4,foot-1],[x+9,foot-5],seg(u,0,.46));l=xy([x-4,foot-1],[x+4,foot-5],seg(u,.48,1))
 feet={'left':{'point':l,'contact':u<.48},'right':{'point':r,'contact':u>=.46}}
 for name,point in [('left',l),('right',r)]:
  knee=[E.lerp(hip[0],point[0],.5)+2,E.lerp(hip[1],point[1],.5)-2]
  rq.line([hip,knee,point],C[0],5);rq.line([hip,knee,point],C[1],3);rq.line([knee,(point[0],point[1]-2)],C[2]);rq.rect((point[0]-2,point[1]-1,point[0]+3,point[1]),C[0])
 rq.im.paste(upper,(0,0),upper);q.im.paste(rq.im,(0,0),rq.im);m.update(action='authored_step_up',root=[bx,fy],feet=feet,actual_two_level_leg_redraw=True,step_height=4)
 return m

def _S10(s,f,t,u,meta):
 q=E.background('riverside',f)
 # Grounded level walk, explicit ascent, then a new level. Each planted
 # stance is evaluated on a constant world plane rather than sloping root y.
 if f<96:m=_add(meta,_plain_walk(q,129,185,'m','side',f))
 elif f<120:m=_add(meta,E.actor(q,176,185,'m','side','stop',f-96,progress=(f-96)/23))
 elif f<168:m=_add(meta,_climb(q,176,185,f-120,(f-120)/47,targets={'left':[174,162]}))
 else:m=_add(meta,_plain_walk(q,183,181,'m','side',f-168))
 E.neck_camera(q,m);hx,hy=m['hands']['left'];q.rect((m['root'][0]-7,m['root'][1]-24,m['root'][0]-2,m['root'][1]-22),C[5]);_anchor(meta,'old_photo','M_inner_pocket',[m['root'][0]-4,m['root'][1]-23]);_anchor(meta,'camera','M_chest',[m['root'][0]-5,m['hip'][1]-7])
 meta['ascent_height']=4 if f>=168 else 0;meta['route']='left_lower_to_right_upper';return q.im

def _S11(s,f,t,u,meta):
 q=E.background('bridge',f);lift=seg(u,.12,.53);paper=xy([232,151],[224,146],lift)
 lh=[paper[0]+12,paper[1]+16];rh=xy([246,157],[237,148],seg(u,.78,1))
 m=_add(meta,E.actor(q,241,178,'m','left','grip',f,targets={'left':lh,'right':rh}))
 q.rect((paper[0]-2,paper[1]-2,paper[0]+26,paper[1]+18),C[4]);E.art.print_photo(q,*paper,24,16,True)
 if u<.78:E.neck_camera(q,m);camera_owner='M_chest';cam_anchor=[236,154]
 else:
  cam_anchor=m['hands']['right'];E.art.camera(q,cam_anchor[0]-5,cam_anchor[1]-3);q.line([(238,151),cam_anchor,(245,151)],C[6]);camera_owner='M_right';_contact(meta,'M','right','camera',cam_anchor)
 _anchor(meta,'old_photo','M_left',m['hands']['left'],[paper[0],paper[1],paper[0]+24,paper[1]+16]);_contact(meta,'M','left','old_photo',m['hands']['left']);_anchor(meta,'protective_backboard','under_old_photo',[paper[0]+12,paper[1]+17]);_anchor(meta,'camera',camera_owner,cam_anchor);meta['empty_place_box']=[89,129,210,181];meta['no_tripod']=True
 return q.im

def _S12(s,f,t,u,meta):
 q=E.background('bridge',f);up=seg(u,.12,.40);down=seg(u,.76,.97);right=xy([253,155],[254,142],up)
 if u>.76:right=xy(right,[253,155],down)
 left=[266,155];m=_add(meta,E.actor(q,258,179,'m','left','turn' if .48<u<.73 else 'grip',f,progress=seg(u,.48,.73)*.4 if .48<u<.73 else None,targets={'right':right,'left':left}))
 camera_hand=m['hands']['right'];E.art.camera(q,camera_hand[0]-5,camera_hand[1]-3);paper=[left[0]-6,left[1]-5];E.art.print_photo(q,*paper,13,10,True)
 q.line([(camera_hand[0]-4,camera_hand[1]+1),(255,149),(camera_hand[0]+4,camera_hand[1]+1)],C[6])
 _anchor(meta,'camera','M_right',camera_hand);_contact(meta,'M','right','camera',camera_hand);_anchor(meta,'old_photo','M_left',m['hands']['left']);_contact(meta,'M','left','old_photo',m['hands']['left']);meta['empty_place_box']=[67,119,224,185];meta['shutter_pressed']=False;meta['no_tripod']=True
 return q.im

def _S13(s,f,t,u,meta):
 q=E.background('bridge',f);q.poly([(12,117),(306,128),(316,215),(16,215)],C[4]);E.picture(q,16,123,122,85,'old')
 face=E.art.face_asset('m');arr=np.asarray(face);mask=np.zeros(arr.shape[:2],dtype=np.uint8)
 for c in C:mask[np.all(arr==E.art.rgb(c),axis=2)]=255
 q.im.paste(face,(70,68),Image.fromarray(mask));q.d=ImageDraw.Draw(q.im)
 q.rect((240,180,271,190),C[9]);q.line([(244,187),(255,184),(267,187)],C[6],2)
 # Face is independently authored; brow/eye changes accompany the live hand.
 if u>.20:q.line([(215,141),(224,144)],C[6],2);q.line([(271,144),(279,141)],C[6],2)
 if .27<u<.56:
  drop_y=E.lerp(155,172,seg(u,.27,.50));q.rect((277,155,278,drop_y),C[15])
 hand=xy([330,204],[279,166],seg(u,.07,.33))
 if u>.42:hand=xy([279,166],[274,175],seg(u,.42,.53))
 if u>.55:hand=xy([274,175],[151,172],seg(u,.55,.79))
 _insert_hand(q,[32,202],'m','bottom');_insert_hand(q,hand,'m','bottom');_insert_actor(meta,'m',{'right':hand,'left':[32,202]},[184,77,326,210],[252,209])
 if u>.59:
  dy=E.lerp(177,210,seg(u,.59,.88));q.rect((278,dy,279,dy+2),C[15])
 _anchor(meta,'old_photo','M_left_on_backboard',[77,166],[16,123,138,208]);_anchor(meta,'protective_backboard','M_left',[282,212],[12,117,316,215]);_anchor(meta,'tear','backboard_edge' if u>.88 else 'falling',[278,E.lerp(177,210,seg(u,.59,.88))]);meta['watermark_side']='left';meta['wipe_old_photo']=False;meta['hand_stops_before_paper']=u>.79;meta['stop_gap_to_paper_px']=7 if u>.79 else None;meta['critical_boxes'] += [[16,123,142,212],[139,148,297,200]]
 return q.im

FUNCTIONS={f'S{i:02}':globals()[f'_S{i:02}'] for i in range(2,14)}

def render(shot,local_frame,global_time):
 """Render an actual action on one locked logical canvas. No external writes."""
 sid=shot['id']
 if sid not in FUNCTIONS:raise ValueError(f'Part A does not own {sid}')
 f=max(0,int(local_frame));u=u_at(shot,f);meta=_meta(shot,f,global_time,u);im=FUNCTIONS[sid](shot,f,global_time,u,meta)
 return im.convert('RGB'),meta

def self_check():
 folder=R/'analysis/p5-production/part-a';folder.mkdir(parents=True,exist_ok=True)
 shots=[s for s in E.SHOTS if s['id'] in FUNCTIONS];board=Image.new('RGB',(384*3,248*len(shots)),E.art.rgb(C[4]));checks=[]
 for j,s in enumerate(shots):
  hashes=[];details=[]
  for k,u in enumerate([.1,.5,.9]):
   f=round(u*(s['end']-s['start'])*30);t=s['start']+f/30;im,meta=render(s,f,t);again,_=render(s,f,t);colours={v for n,v in im.getcolors(100000)};h=hashlib.sha256(im.tobytes()).hexdigest();hashes.append(h)
   details.append({'progress':u,'size_ok':im.size==(384,216),'palette_ok':not(colours-set(E.MASTER)),'deterministic':im.tobytes()==again.tobytes(),'hash':h,'action_phase':meta['action_phase'],'actors':meta['actors'],'props':meta['props']})
   board.paste(im,(384*k,248*j));E.text(board,(384*k+8,248*j+220),f"{s['id']} / {u:.1f}",C[0],12,outline=None,shadow=False)
  checks.append({'shot':s['id'],'distinct3':len(set(hashes))==3,'samples':details})
 board.save(folder/'contact-sheet.png');report={'scope':'12 owned shots, three native deterministic samples each; not full-video or user acceptance','all_pass':all(c['distinct3'] and all(d['size_ok'] and d['palette_ok'] and d['deterministic'] for d in c['samples']) for c in checks),'checks':checks,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};(folder/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8');print(json.dumps({'all_pass':report['all_pass'],'shots':len(checks),'samples':36,'output':str(folder)},ensure_ascii=False))
 if not report['all_pass']:raise AssertionError('Part-A self-check failed')

if __name__=='__main__':self_check()
