"""P5 S14–S18 and S22–S28. Native articulated action; no outer overlays.

render(shot, local_frame, global_time) -> (RGB384x216, metadata).
The caller adds global transitions, memory border and approved subtitles.
"""
from pathlib import Path
import json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
import p4_engine as E
from p3_art import PX, C, F, MASTER

R=Path(__file__).resolve().parents[1]
IDS={f'S{i:02}' for i in [14,15,16,17,18,22,23,24,25,26,27,28]}

def V(v):return E.clamp(v)
def U(t,a,b):return E.ease((t-a)/(b-a))
def pt(a,b,u):return E.point(a,b,u)
def box(p,r=4):return [max(0,p[0]-r),max(0,p[1]-r),min(383,p[0]+r),min(215,p[1]+r)]
def put(im,q):q.im=im;q.d=ImageDraw.Draw(im);return q

def small_picture(q,x,y,w=27,h=22,kind='new'):
    """Native miniature motifs, no magnification of a lower-detail source."""
    q.rect((x,y,x+w,y+h),C[5]);q.rect((x+2,y+2,x+w-2,y+h-4),F['bridge'][4])
    q.line([(x+2,y+h//2),(x+w-2,y+h//2-1)],C[14])
    for xx,who in [(x+w//3,'m'),(x+2*w//3,'f')]:
        yy=y+4+(1 if kind=='new' and who=='m' else 0)
        q.rect((xx-2,yy,xx+2,yy+4),C[6]);q.rect((xx-1,yy+1,xx+1,yy+4),C[9]);q.rect((xx-2,yy+5,xx+2,y+h-5),C[10] if who=='m' else C[12])
        if who=='f':q.line([(xx-2,yy),(xx+1,yy)],C[11])
    if kind=='new':q.line([(x+w//3+2,y+10),(x+2*w//3-1,y+8)],C[9])
    if kind=='mirror':
        q.line([(x+w//2,y+2),(x+w//2,y+h-4)],C[6]);E.art.camera(q,x+2*w//3-4,y+9)
    if kind=='old':q.line([(x+4,y+1),(x+6,y+6),(x+4,y+12),(x+6,y+h-1)],C[15]);q.rect((x+2,y+h-3,x+8,y+h-2),C[13])

def forearm(q,start,tip,who='m',width=13):
    """An independently authored sleeve/palm/fingers for insert framing."""
    dx=tip[0]-start[0];dy=tip[1]-start[1];n=max(1,math.hypot(dx,dy));wrist=[round(tip[0]-dx/n*11),round(tip[1]-dy/n*11)]
    coat=C[10] if who=='m' else C[12]
    q.line([start,wrist],C[0],width+2);q.line([start,wrist],coat,width);q.line([wrist,tip],C[8],9);q.line([wrist,tip],C[9],7)
    q.rect((tip[0]-3,tip[1]-3,tip[0]+3,tip[1]+3),C[9]);q.line([(tip[0]-2,tip[1]+2),(tip[0]+2,tip[1]+2)],C[8])
    return {'who':who,'asset_type':'independently_authored_insert_hand','hands':{'right':list(tip)},'feet':{},'root':list(start),'hand_target_errors':{'right':0}}

def glance(q,m,dx=0,smile=False):
    if m.get('asset_type')!='independently_authored_medium':return
    x,y=m['root'];yy=y-94+m.get('head_offset',[0,0])[1]
    if not m.get('blink'):
        for xx in [-9,5]:q.rect((x+xx,yy+21,x+xx+4,yy+25),C[9]);q.rect((x+xx+1+dx,yy+21,x+xx+2+dx,yy+23),C[0])
    if smile:q.line([(x-4,yy+31),(x,yy+33),(x+6,yy+30)],C[6])

def tripod(q,head,left,right,center=None):
    center=center or [head[0]+1,max(left[1],right[1])]
    for p in [left,center,right]:q.line([head,p],C[0],3);q.line([(head[0]+1,head[1]),(p[0]+1,p[1])],C[2])
    q.rect((head[0]-3,head[1]-2,head[0]+3,head[1]+1),C[12])
    return {'id':'tripod','owner':'ground','head':list(head),'feet':[list(left),list(center),list(right)],'position':list(head),'bbox':[min(left[0],right[0])-2,head[1]-3,max(left[0],right[0])+3,max(left[1],right[1])+2]}

def cam(q,origin,owner,mounted=False):
    E.art.camera(q,*origin)
    return {'id':'camera','owner':owner,'position':list(origin),'mounted':mounted,'bbox':[origin[0],origin[1]-1,origin[0]+10,origin[1]+6]}

def _roof(frame):
    # Remove generic study cameras/prints; each physical photo below has one ID.
    old_p=E.art.print_photo;old_c=E.art.camera
    E.art.print_photo=lambda *a,**k:None;E.art.camera=lambda *a,**k:None
    try:q=E.background('roof',frame)
    finally:E.art.print_photo=old_p;E.art.camera=old_c
    # Original repaired frame remains on the left table, with fixed left stain.
    q.rect((111,122,143,141),C[6]);small_picture(q,114,125,26,14,'old');q.line([(112,123),(121,123)],C[13])
    for x,y in [(125,116),(161,117)]:small_picture(q,x,y,26,22,'mirror')
    E.art.camera(q,143,136)
    return q

def _meta(s,f,gt,phase,actors,props,extra=None):
    face=[];hands=[]
    for a in actors:
        if a.get('asset_type')=='independently_authored_medium':
            x,y=a['root'];dy=a.get('head_offset',[0,0])[1];face.append([x-20,y-96+dy,x+20,y-51+dy])
        elif a.get('asset_type')!='independently_authored_insert_hand':
            x,y=a['root'];dx,dy=a.get('head_offset',[0,0]);face.append([x-9+dx,y-51+dy,x+10+dx,y-29+dy])
        if a.get('hand_bbox'):hands.append(a['hand_bbox'])
        else:
            for p in a.get('hands',{}).values():hands.append(box(p,5 if a.get('asset_type')=='independently_authored_medium' else 4))
    allboxes=face+hands+[p['bbox'] for p in props if 'bbox' in p and p.get('critical',False)]
    def clip(b):return [max(0,min(383,int(b[0]))),max(0,min(215,int(b[1]))),max(0,min(383,int(b[2]))),max(0,min(215,int(b[3])))]
    for a in actors:
        a['world_root']=list(a['root'])
        for foot in a.get('feet',{}).values():foot['world_point']=list(foot['point'])
    result={'shot_id':s['id'],'local_frame':int(f),'global_time':round(float(gt),8),'phase':phase,
      'actors':actors,'props':props,'face_boxes':[clip(b) for b in face],'hand_boxes':[clip(b) for b in hands],
      'critical_boxes':[clip(b) for b in allboxes],'camera':{'x':0,'y':0,'zoom':1},'all_elements_same_native_canvas':True,
      'outer_overlays_drawn':False,'native_resolution':[384,216],'part':'p5_part_b'}
    if extra:result.update(extra)
    return result

def _s14(s,f,t):
    af=f//2*2;at=af/30;q=E.background('darkroom',f);p=q.p
    q.rect((164,73,377,205),C[0]);q.rect((169,78,371,199),p[3]);q.rect((174,84,366,192),p[2]);q.line([(171,80),(367,80)],p[5],2)
    py=E.lerp(107,81,U(at,.4,3.8));E.picture(q,197,py,141,91,'mirror')
    # Specular stripes reveal the already developed image as its angle changes.
    reflection=3-round(3*U(at,1.1,4.1))
    for j in range(reflection):q.line([(202,py+19+j*15),(331-j*7,py+19+j*15)],C[4],2)
    clamp=[352,py-15];q.line([(327,py+3),(346,py-18),(357,py-16)],C[4],3);q.line([(329,py+5),(348,py-15),(358,py-16)],C[0])
    hand=forearm(q,[383,py-29],clamp,'m',15)
    for j in range(5):
        xx=182+j*34+(f//3)%11;q.line([(xx,186+j%4),(xx+9,186+j%4)],p[4])
    if at>2.3:
        yy=py+93+(f%24)*2
        if yy<194:q.rect((315,yy,316,yy+2),C[4])
    phase='raise_processed_wet_print' if at<3.8 else 'hold_existing_mirror_image_and_drain'
    props=[{'id':'last_roll_mirror_print','kind':'mirror','watermark':False,'owner':'M_clamp','position':[197,py],'bbox':[197,py,338,py+91],'critical':True},{'id':'paper_clamp','owner':'M_right_hand','position':clamp,'contact':hand['hands']['right']},{'id':'old_photo_frame','owner':'dry_store_area_offscreen','leaves_store':False}]
    return q.im,_meta(s,f,t,phase,[hand],props)

def _s15(s,f,t):
    af=f//2*2;at=af/30;q=E.background('studio',f)
    # A foreground work surface keeps frame corners and hands legible.
    q.rect((83,190,314,215),C[7]);q.line([(83,190),(314,190)],C[12],2)
    press=U(at,.7,3.3);release=U(at,4.0,5.2)
    mr=pt([174,199],[179,187],press)
    if at>4:mr=pt([179,187],[165,198],release)
    ml=pt([130,200],[161,190],U(at,.2,1.5))
    m=E.medium(q,149,213,'m','side','hold',af,targets={'right':mr,'left':ml})
    frame_x=178;frame_y=138;q.rect((frame_x-3,frame_y-3,259,196),C[6]);E.picture(q,181,141,72,49,'old')
    gap=E.lerp(5,0,U(at,1.2,3.3));q.line([(175-gap,178),(175-gap,197),(193,197)],C[12],3)
    # The alternative perfect portrait stays visibly laid aside.
    E.picture(q,279,157,32,29,'portrait')
    fy=E.lerp(336,325,U(at,.2,2.1));relax=U(at,2.9,4.6)
    fm=E.medium(q,fy,212,'f','left','calm',af,targets={'right':[fy-22,193-E.lerp(0,3,relax)],'left':[fy+14,194]})
    q.rect((fy+7,181,fy+27,211),C[6]);q.line([(fy+10,176),(fy+10,192)],C[7],2);E.folded(q,[fy+25,178],[fy+29,208])
    q.rect((345,0,360,215),C[6]);q.rect((346,0,349,215),C[12]);glance(q,m,1,at>4.5);glance(q,fm,-1,at>4.0)
    props=[{'id':'old_photo_frame','owner':'workbench','kind':'old','watermark':True,'position':[178,138],'bbox':[175,135,259,197],'critical':True,'repair_corner_closed':gap==0},
      {'id':'tripod','owner':'F_bag_side','position':[fy+25,178]},{'id':'camera','owner':'studio_rack','position':[49,105]},{'id':'last_roll_mirror_print','owner':'darkroom_drying_rack_offscreen','kind':'mirror','watermark':False}]
    return q.im,_meta(s,f,t,'press_frame_corner' if at<3.6 else 'notice_each_other_and_relax_grip',[m,fm],props)

def _s16(s,f,t):
    af=f//2*2;at=af/30;q=E.background('shelter',f)
    open_u=U(at,.4,3.2);head=[187,104];left=pt([182,187],[144,190],open_u);right=pt([192,187],[230,190],open_u)
    dry=U(at,3.3,4.5);right=pt(right,[236,187],dry)
    target=pt(head,right,.62);fm=E.medium(q,264,213,'f','left','reach',af,targets={'right':target,'left':[286,191]})
    tr=tripod(q,head,left,right,[187,190]);q.rect((283,178,311,212),C[6]);q.line([(286,177),(287,187)],C[7],2)
    # No camera is installed in this remembered attempt.
    q.line([(238,190),(273,190)],F['shelter'][5],2);glance(q,fm,-1,False)
    q.rect((187,124,190,131),C[12]);q.line([(187,127),(190,127)],C[4])
    if at>4.7:q.line([(254,138),(259,138)],C[9]);q.line([(253,137),(258,137)],C[0])
    props=[tr,{'id':'camera','owner':'absent_in_this_memory','visible':False},{'id':'bag','owner':'F_shoulder','tripod_removed':open_u>0,'position':[283,178]}, {'id':'two_standing_positions','owner':'empty_floor','position':[105,171]}]
    return q.im,_meta(s,f,t,'unfold_tripod_without_camera' if at<3.3 else 'move_leg_to_dry_patch_and_wait',[fm],props)

def _s17(s,f,t):
    af=f//2*2;at=af/30;q=PX(key='studio');p=q.p;q.rect((0,0,383,215),p[2])
    q.rect((26,14,357,202),C[6]);q.rect((33,20,350,196),C[4]);q.rect((39,26,344,190),p[3])
    layer=PX(key='studio');layer.rect((0,0,383,215),p[3]);layer.rect((49,37,145,124),C[6]);layer.rect((54,42,140,119),p[5]);layer.line([(94,42),(94,119)],C[6],2);layer.line([(54,78),(140,78)],C[6],2)
    layer.rect((63,166,185,172),C[7]);layer.rect((66,172,70,195),C[6]);layer.rect((180,172,184,195),C[6])
    mx=E.lerp(123,52,U(at,2.8,6.0));m=E.medium(layer,mx,194,'m','side','hold',af,targets={'left':[mx-15,175],'right':[mx+21,174]});glance(layer,m,-1,False)
    E.picture(layer,m['hands']['right'][0]-11,m['hands']['right'][1]-16,25,18,'portrait')
    reach=U(at,1.1,3.3);fl=pt([241,162],[195,157],reach);fr=[260,161]
    fm=E.medium(layer,251,194,'f','front','reach',af,targets={'left':fl,'right':fr});glance(layer,fm,-1,at>5.5)
    # One camera remains bound to F's right hand; body is redrawn for rotation.
    origin=[fr[0]-11,fr[1]-15];layer.rect((origin[0],origin[1],origin[0]+27,origin[1]+16),C[0]);layer.rect((origin[0]+2,origin[1]+1,origin[0]+25,origin[1]+4),C[12]);lens=E.lerp(11,14,U(at,.3,2.2));layer.ellipse((origin[0]+lens-5,origin[1]+3,origin[0]+lens+6,origin[1]+14),C[4]);layer.ellipse((origin[0]+lens-2,origin[1]+6,origin[0]+lens+3,origin[1]+11),C[0])
    shutter=4.5<at<4.7;layer.rect((origin[0]+21,origin[1]-2+(1 if shutter else 0),origin[0]+25,origin[1]),C[12]);layer.line([(fr[0]-2,fr[1]),(fr[0]+2,fr[1])],C[9],2)
    q.im.paste(layer.im.crop((39,26,345,191)),(39,26));q.d=ImageDraw.Draw(q.im);q.line([(52,29),(90,29),(42,111)],C[5],2)
    props=[{'id':'camera','owner':'F_right_hand','position':origin,'bbox':[origin[0],origin[1]-2,origin[0]+27,origin[1]+17],'critical':True,'shutter_pressed':shutter}, {'id':'last_roll','owner':'inside_camera','kind':'mirror_memory_exposure','watermark':False},{'id':'tripod','owner':'door_bag_offscreen','visible':False}]
    return q.im,_meta(s,f,t,'turn_camera_and_offer_left_hand' if at<3.3 else 'M_moves_to_mirror_edge_F_keeps_the_image',[m,fm],props,{'reflection_clip':[39,26,344,190],'exposure_taken':at>=4.5})

def _s18(s,f,t):
    af=f//2*2;at=af/30;q=E.background('stairwell',f)
    # Dedicated near framing: bag and body are redrawn, not sprite-scaled.
    fx=E.lerp(291,280,U(at,4.6,6.5));unbuckle=U(at,.25,1.7);lift=U(at,1.8,4.2)
    grip=pt([266,171],[254,137],lift);support=pt([274,183],[267,164],unbuckle)
    fm=E.medium(q,fx,217,'f','left','hold',af,targets={'right':grip,'left':support})
    q.rect((186,143,254,208),C[6]);q.rect((191,148,249,203),C[7]);q.line([(198,145),(206,123),(243,124),(249,144)],C[0],4)
    # The strap opens before the one physical tripod is pulled free.
    buckle_x=E.lerp(255,244,unbuckle);q.rect((248,160,buckle_x+9,166),C[12]);q.line([(249,166),(buckle_x+7,171)],C[6],2)
    a=[grip[0]-1,grip[1]-17];b=[grip[0]+3,grip[1]+33];tr=E.folded(q,a,b);q.line([(grip[0]-2,grip[1]),(grip[0]+2,grip[1])],C[9],2)
    # An attached shoulder strap persists when the tripod leaves the bag.
    q.line([(fx-10,169),(247,178),(249,200)],C[6],3);glance(q,fm,-1,at>5.4)
    if at>4.8:q.line([(fx-9,144),(fx-5,145)],C[6]);q.line([(fx+5,145),(fx+9,144)],C[6])
    props=[tr,{'id':'bag','owner':'F_shoulder','position':[186,143],'buckle_open':unbuckle>.95,'tripod_removed':lift>.8}, {'id':'camera','owner':'studio_rack_offscreen','visible':False}]
    return q.im,_meta(s,f,t,'unbuckle_then_lift_folded_tripod' if at<4.2 else 'look_back_and_turn_toward_shop',[fm],props)

def _s22(s,f,t):
    af=f//2*2;at=af/30;q=E.background('bridge',f);open_u=U(at,.5,2.8)
    head=pt([169,142],[185,151],U(at,0,.9));left=pt([head[0]-1,head[1]+29],[168,180],open_u);right=pt([head[0]+2,head[1]+29],[201,180],open_u)
    ml=pt(head,left,.32);mr=pt([182,163],[184,151],U(at,.15,.9))
    m=E.actor(q,175,180,'m','side','reach',af,progress=open_u,targets={'left':ml,'right':mr})
    lift=U(at,2.5,4.8);fl=pt([209,160],[185,148],lift)
    if at>4.8:fl=pt([185,148],[191,146],U(at,4.8,5.7))
    fm=E.actor(q,209,178,'f','side','look_back',af,progress=1,targets={'left':fl,'right':[215,161]})
    tr=tripod(q,head,left,right,[head[0]+1,180]);props=[tr]
    if at<2.5:props.append(E.neck_camera(q,fm));props[-1]['mounted']=False
    elif at<4.8:props.append(cam(q,[fl[0]-5,fl[1]-6],'F_left_hand',False))
    else:props.append(cam(q,[180,142],'tripod',True))
    if at>=5.2:
        q.rect((181,150,189,151),C[12]);q.line([(191,146),(193,147)],C[9])
    props.append({'id':'old_photo_frame','owner':'inside_store_offscreen','visible':False,'leaves_store':False})
    phase='unfold_and_stabilise_tripod' if at<2.5 else 'lift_single_camera_from_neck' if at<4.8 else 'mount_and_level_single_camera'
    return q.im,_meta(s,f,t,phase,[m,fm],props,{'camera_instance_count':1,'tripod_instance_count':1})

def _walk_start(q,x,foot,who,frame,targets=None):
    # Reverse settle supplies a visible toe-off rather than teleporting shoes.
    m=E.actor(q,x,foot,who,'side','stop',frame,progress=1-V(frame/11),targets=targets)
    m['action']='walk_anticipation';m['source_action']='reverse_stop';return m

def _s23(s,f,t):
    af=f//2*2;at=af/30;q=E.background('bridge',f);people=[]
    if af<46:
        sleeve=U(at,.35,1.05);fr=pt([191,146],[188,154],sleeve)
        if at>1.05:fr=pt([188,154],[190,143],U(at,1.05,1.5))
        m=E.actor(q,175,180,'m','side','look_up',af,progress=U(at,.65,1.4),targets={'right':pt([184,151],[182,162],U(at,0,.5))})
        fm=E.actor(q,209,178,'f','side','look_back',af,progress=1,targets={'left':fr})
        phase='ask_by_sleeve_touch_then_set_timer'
    elif af<58:
        a=af-46;m=_walk_start(q,175,180,'m',a);fm=_walk_start(q,209,178,'f',a);phase='prepare_to_enter_frame'
    elif af<122:
        wf=af-58;m=E.actor(q,175+E.walk_root(wf),180,'m','side','walk',wf);fm=E.actor(q,209+E.walk_root(wf),178,'f','side','walk',wf);phase='both_walk_into_the_frame'
    elif af<134:
        st=af-122;m=E.actor(q,206,180,'m','side','stop',st,progress=V(st/11));fm=E.actor(q,240,178,'f','side','stop',st,progress=V(st/11));phase='settle_feet_and_wait'
    else:
        m=E.actor(q,206,180,'m','side','idle',af);fm=E.actor(q,240,178,'f','side','look_back',af,progress=1);phase='three_beat_shared_look'
    tr=tripod(q,[185,151],[168,180],[201,180],[186,180]);props=[tr,cam(q,[180,142],'tripod',True)]
    if 41<=af<=47:q.rect((188,140,190,141),C[12]);q.rect((190,141,191,143),C[2])
    props.append({'id':'old_photo_frame','owner':'inside_store_offscreen','visible':False,'leaves_store':False})
    return q.im,_meta(s,f,t,phase,[m,fm],props,{'timer_set':af>=46,'camera_instance_count':1,'shared_wait_frames':max(0,af-134)})

def _s24(s,f,t):
    af=f//2*2;at=af/30;q=E.background('bridge',f);approach=U(at,1.0,3.6);withdraw=U(at,5.2,6.6)
    mr=pt([203,195],[224,145],approach);fr=pt([219,194],[230,146],approach)
    if at>5.2:mr=pt([224,145],[207,184],withdraw);fr=pt([230,146],[223,183],withdraw)
    m=E.medium(q,181,214,'m','side','reach',af,targets={'right':mr,'left':[162,195]})
    fm=E.medium(q,241,214,'f','left','reach',af,targets={'right':fr,'left':[253,180]})
    glance(q,m,1,at>4.5);glance(q,fm,-1,at>4.5)
    loose=pt([249,163],[230,146],approach);knot=[226,143]
    q.line([(227,128),knot,loose],C[11],2);q.line([loose,(loose[0]+5,loose[1]+7)],C[15])
    if at>3.2:q.line([(222,143),(226,139),(230,143),(226,147),(222,143)],C[11],2)
    tr=tripod(q,[55,143],[42,173],[69,173],[57,173]);props=[tr,cam(q,[50,134],'tripod',True),{'id':'ribbon','owner':'F_hair_and_shared_hands' if at<5.2 else 'F_hair','position':knot,'bbox':[220,125,loose[0]+5,max(151,loose[1]+7)],'critical':True}]
    if af<4:q.rect((57,133,59,134),C[12])
    return q.im,_meta(s,f,t,'wait_for_look' if at<1 else 'tie_loose_ribbon_together' if at<5.2 else 'hands_withdraw_after_shared_care',[m,fm],props)

def _shoe_actor(q,x,foot,who,view,action,frame,feet,contacts,progress=None,targets=None):
    """Native lower-body IK for a real pivot/down-step, not metadata patching.

    Draw the articulated upper body on a transparent native canvas, redraw
    legs and shoes at the explicit physical anchors, then restore the torso.
    Returned feet/knees are precisely these newly drawn shoe/joint pixels.
    """
    original=PX(alpha=True);original.p=q.p
    m=E.actor(original,x,foot,who,view,action,frame,progress=progress,targets=targets)
    layer=PX(alpha=True);layer.p=q.p;hx,hy=m['hip'];direction=m['direction'];female=who=='f';knees={}
    far_y=max(p[1] for p in feet.values());layer.ellipse((x-10,far_y,x+10,far_y+2),q.p[1])
    for name,depth in [('left',-1),('right',1)]:
        fx,fy=feet[name];kx=round((hx+fx)/2)+direction*depth;ky=round((hy+fy)/2)
        if not contacts[name]:kx+=direction*2;ky-=2
        knees[name]=[kx,ky]
        layer.line([(hx+direction*depth*3,hy),(kx,ky),(fx,fy-1)],C[0],5)
        layer.line([(hx+direction*depth*3,hy),(kx,ky),(fx,fy-1)],C[14] if female else C[1],3)
        layer.line([(kx,ky),(fx,fy-2)],C[15] if female else C[2])
        if female:layer.line([(kx,ky+1),(fx,fy-2)],C[9],2)
        layer.rect((fx-2,fy-1,fx+3,fy),C[0]);layer.rect((fx-1,fy-1,fx,fy-1),C[3])
    if female:
        lag=direction*m.get('secondary_offset',0)
        layer.poly([(hx-6,hy-2),(hx+6,hy-2),(hx+9+lag,hy+10),(hx-8+lag,hy+10)],C[14])
        layer.line([(hx-3,hy+2),(hx-4+lag,hy+8)],C[15]);layer.line([(hx+3,hy+2),(hx+5+lag,hy+8)],C[2])
    cap=min(216,max(0,round(hy+4)));upper=original.im.crop((0,0,384,cap));layer.im.paste(upper,(0,0),upper)
    q.im.paste(layer.im,(0,0),layer.im)
    m['feet']={name:{'point':list(p),'contact':bool(contacts[name])} for name,p in feet.items()};m['knees']=knees
    m['lower_body_method']='native_redrawn_shoes_and_two_joint_legs';m['planted_metadata_is_actual_drawn_shoe_anchor']=True
    return m

def _arc_foot(a,b,u,height=3):
    p=pt(a,b,V(u));p[1]-=round(height*math.sin(math.pi*V(u)));return p

def _s25(s,f,t):
    af=f//2*2;at=af/30;q=E.background('riverside',f);dur=s['end']-s['start'];people=[];props=[]
    if at<4.8:
        lift=U(at,.35,1.55);fh=pt([208,136],[188,152],lift)
        if .8<at<1.15:fh[1]-=round(5*max(0,1-abs((at-.975)/.175)))
        if at>1.65:fh=pt([188,152],[209,151],U(at,1.65,2.6))
        mh=pt([211,147],[211,151],U(at,1.7,2.7))
        if af>=132:
            p=V((af-132)/10);mr=_arc_foot([228,168],[230,168],p,2)
            m=_shoe_actor(q,232,169,'m','left','reach',af,{'left':[236,168],'right':mr},{'left':True,'right':p>=1},progress=.8,targets={'right':mh})
        else:m=E.actor(q,232,169,'m','left','reach',af,progress=.8,targets={'right':mh})
        if af>=120:
            if af<126:
                p=V((af-120)/4);ff={'left':[184,169],'right':_arc_foot([192,169],[186,169],p,3)};fc={'left':True,'right':p>=1}
            elif af<132:
                p=V((af-126)/4);ff={'left':_arc_foot([184,169],[190,169],p,3),'right':[186,169]};fc={'left':p>=1,'right':True}
            else:ff={'left':[190,169],'right':[186,169]};fc={'left':True,'right':True}
            if af<132:
                fm=_shoe_actor(q,188,170,'f','side','turn',af,ff,fc,progress=V((af-120)/10),targets={'right':fh})
            else:fm=_shoe_actor(q,188,170,'f','left','reach',af,ff,fc,progress=.8)
        else:fm=E.actor(q,188,170,'f','side','reach',af,progress=.8,targets={'right':fh})
        close=U(at,1.65,3.2);left=pt([195,169],[208,169],close);right=pt([222,169],[212,169],close)
        if at<3.2:props.append(tripod(q,[208,139],left,right,[209,169]))
        else:props.append(E.folded(q,[210,137],[212,169]))
        if at<1.55:props.append(cam(q,[fh[0]-5,fh[1]-6],'F_right_hand',False))
        else:props.append(E.neck_camera(q,fm));props[-1]['mounted']=False
        phase='remove_camera_then_fold_tripod' if at<3.2 else 'both_support_folded_tripod'
        if at>=3.9:
            # F's free hand releases while M remains sole carrier.
            props[-2]['owner']='M_right_hand' if props[-2].get('id')=='tripod' else props[-2].get('owner','ground')
        people=[m,fm]
    else:
        wf=af-144
        if wf<32:
            mx=232+E.walk_root(wf,-1);fx=188+E.walk_root(wf,-1)
            if wf<2:
                m=_shoe_actor(q,mx,169,'m','left','walk',wf,{'left':[234,167],'right':[230,168]},{'left':False,'right':True},targets={'right':[mx-5,151]})
            else:m=E.actor(q,mx,169,'m','left','walk',wf,targets={'right':[mx-5,151]})
            fm=E.actor(q,fx,170,'f','left','walk',wf);phase='walk_back_along_platform'
        elif wf<44:
            st=wf-32;mx=217;fx=173;m=E.actor(q,mx,169,'m','left','stop',st,progress=V(st/11),targets={'right':[mx-5,151]});fm=E.actor(q,fx,170,'f','left','stop',st,progress=V(st/11));phase='prepare_descent'
        else:
            df=wf-44
            def descend(who,bx,ground):
                # Leading anatomical right foot swings to the lower tread;
                # the other shoe is fixed until weight has transferred.
                if df<14:
                    u=V(df/12);root=pt([bx,ground],[bx-3,ground+1],u)
                    feet={'left':[bx+4,ground-1],'right':_arc_foot([bx-4,ground-1],[bx-12,ground+3],u,3)}
                    contacts={'left':True,'right':u>=1}
                else:
                    u=V((df-14)/12);root=pt([bx-3,ground+1],[bx-8,ground+4],u)
                    feet={'left':_arc_foot([bx+4,ground-1],[bx-4,ground+3],u,3),'right':[bx-12,ground+3]}
                    contacts={'left':u>=1,'right':True}
                targets={'right':[root[0]-5,root[1]-18]} if who=='m' else None
                a=_shoe_actor(q,root[0],root[1],who,'left','reach' if who=='m' else 'idle',af,feet,contacts,progress=.8,targets=targets)
                a['action']='step_down';return a
            m=descend('m',217,169);fm=descend('f',173,170);phase='descend_one_step_together'
        people=[m,fm];props=[E.folded(q,m['hands']['right']),E.neck_camera(q,fm)]
    props.append({'id':'old_photo_frame','owner':'inside_store_offscreen','visible':False,'leaves_store':False})
    return q.im,_meta(s,f,t,phase,people,props,{'camera_instance_count':1,'tripod_instance_count':1})

def _s26(s,f,t):
    af=f//2*2;at=af/30;q=_roof(f);take=U(at,.5,2.1);raise_u=U(at,2.4,4.6);release=U(at,5.0,6.2)
    mh=pt([200,146],[211,140],take)
    if at>2.4:mh=pt([211,140],[203,118],raise_u)
    if at>5:mh=pt([203,118],[209,144],release)
    fr=pt([232,151],[213,140],take)
    if at>2.2:fr=pt([213,140],[224,155],U(at,2.2,3.5))
    if at>5:fr=pt([224,155],[215,145],release)
    q.rect((180,159,202,162),C[7]);q.rect((182,163,185,175),C[6]);q.rect((198,163,201,175),C[6])
    m=E.actor(q,192,160,'m','side','reach',af,progress=1,targets={'right':mh,'left':[184,145]})
    fm=E.actor(q,233,173,'f','side','look_back',af,progress=1,targets={'left':fr})
    if at<2.1:origin=[fr[0]-2,fr[1]];owner='F_left_hand'
    elif at<4.8:origin=list(m['hands']['right']);owner='M_right_hand'
    else:origin=[203,118];owner='drying_line'
    small_picture(q,*origin,27,22,'new')
    if at>=4.8:q.rect((202,114,205,120),C[12]);q.line([(203,114),(203,118)],C[13])
    if at>5:q.rect((fr[0]-1,fr[1]-1,fr[0]+2,fr[1]+1),C[12])
    props=[{'id':'new_bridge_print','kind':'new','watermark':False,'owner':owner,'position':origin,'bbox':[origin[0],origin[1],origin[0]+27,origin[1]+22],'critical':True}, {'id':'old_photo_frame','kind':'old','watermark':True,'owner':'roof_table_left','position':[113,125]}, {'id':'camera','owner':'roof_table','position':[143,136]}, {'id':'stool','owner':'roof_floor','position':[191,160],'height_px':13}, {'id':'wood_clip','owner':'F_to_M_right_hand' if at>5 else 'M_right_hand_to_rope','position':fr if at>5 else [203,118]}]
    return q.im,_meta(s,f,t,'offer_new_print' if at<2.1 else 'raise_new_print_and_clip_it' if at<5 else 'pass_spare_clip_after_hanging',[m,fm],props)

def _s27(s,f,t):
    af=f//2*2;at=af/30;q=PX(key='roof');p=q.p;q.rect((0,0,383,215),p[2])
    for yy in range(9,216,15):q.line([(0,yy),(383,yy-4)],p[1])
    # Two independently designed photographic compositions retain their IDs.
    settle=E.lerp(3,0,U(at,.3,2.6));q.rect((11,27+settle,181,174+settle),C[6]);E.picture(q,17,33+settle,158,134,'old')
    sway=[0,0,1,1,0,0,-1,-1][(f//9)%8];E.picture(q,204+sway,47,165,131,'new');q.line([(203,42),(369,42)],C[6]);q.rect((219,40,223,48),C[12]);q.rect((350,40,354,48),C[12])
    press=U(at,.2,2.1);release=U(at,5.0,6.8)
    mp=pt([19,203],[28,166+settle],press);fp=pt([98,205],[47,123],press)
    if at>5:mp=pt([28,166],[17,215],release);fp=pt([47,123],[105,220],release)
    hm=forearm(q,[0,215],mp,'m',18)
    # The close-up hand enters below the OLD photo. A broad tapered sleeve,
    # cuff, palm and individual pointing finger read as anatomy; no long
    # ochre rod crosses both pictures from the opposite screen edge.
    x,y=fp
    q.poly([(82,215),(129,215),(x+43,y+52),(x+29,y+37),(x+14,y+44),(x+16,y+56)],C[0])
    q.poly([(85,215),(125,215),(x+39,y+51),(x+28,y+40),(x+17,y+46),(x+20,y+56)],C[12])
    q.line([(x+17,y+47),(x+31,y+41)],C[13],4)
    q.poly([(x+17,y+43),(x+31,y+44),(x+36,y+32),(x+31,y+20),(x+23,y+14),(x+16,y+18),(x+13,y+30),(x+8,y+26),(x+4,y+31),(x+13,y+40)],C[8])
    q.poly([(x+18,y+40),(x+29,y+41),(x+33,y+31),(x+28,y+22),(x+22,y+18),(x+18,y+22),(x+16,y+33),(x+10,y+30),(x+8,y+32),(x+15,y+38)],C[9])
    q.poly([(x+17,y+23),(x+4,y+2),(x+1,y),(x-2,y+2),(x+4,y+20),(x+13,y+32)],C[8])
    q.poly([(x+14,y+23),(x+3,y+3),(x+1,y+2),(x+6,y+19),(x+13,y+28)],C[9])
    q.line([(x+21,y+22),(x+27,y+25)],C[8]);q.line([(x+21,y+29),(x+29,y+32)],C[8]);q.line([(x+18,y+35),(x+24,y+37)],C[8])
    hf={'who':'f','asset_type':'independently_authored_insert_hand','hands':{'right':list(fp)},'feet':{},'root':[105,215],
      'hand_bbox':[x-2,y,x+36,y+45],'hand_target_errors':{'right':0},'entry_edge':'bottom_below_old_photo','pointing_finger_stays_outside_fixed_left_watermark':True}
    q.line([(13,28+settle),(31,28+settle)],C[12],2)
    props=[{'id':'old_photo_frame','kind':'old','watermark':True,'watermark_position':'left_fixed','owner':'table','position':[11,27+settle],'bbox':[11,27+settle,181,174+settle],'critical':True},{'id':'new_bridge_print','kind':'new','watermark':False,'owner':'drying_line','position':[204+sway,47],'bbox':[204+sway,47,369+sway,178],'critical':True}]
    return q.im,_meta(s,f,t,'steady_old_frame_and_notice_stain' if at<5 else 'hands_leave_both_photos_in_place',[hm,hf],props)

def _grade_end(im,u):
    # Eight palette grades, ordered-dithered between neighbours; no RGB blend.
    values=np.asarray(MASTER,dtype=np.int16);base=np.asarray(im,dtype=np.uint8);flat=base.reshape(-1,3)
    idx=np.zeros(len(flat),dtype=np.int16)
    for i,c in enumerate(MASTER):idx[np.all(flat==c,axis=1)]=i
    stages=[]
    for k in range(8):
        factor=1-.40*k/7;goal=values.astype(float)*factor
        # Prefer roof/ink material colours while retaining a visible final room.
        candidates=list(range(16))+list(range(86,96));p=values[candidates].astype(float)
        dist=((goal[:,None,:]-p[None,:,:])**2).sum(axis=2);mapped=np.asarray(candidates,dtype=np.int16)[dist.argmin(axis=1)]
        stages.append(np.arange(96,dtype=np.int16) if k==0 else mapped)
    x=V(u)*7;lo=min(7,int(x));hi=min(7,lo+1);rank=round((x-lo)*16)
    matrix=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],dtype=np.uint8);mask=np.tile(matrix,(54,96)).reshape(-1)<rank
    mapped=stages[lo][idx];mapped[mask]=stages[hi][idx[mask]]
    return Image.fromarray(values[mapped].astype(np.uint8).reshape((216,384,3))),lo,rank

def _s28(s,f,t):
    af=f//2*2;at=af/30;dur=s['end']-s['start'];q=_roof(f);small_picture(q,203,118,27,22,'new')
    take=U(at,.15,.95);put_u=U(at,1.0,1.8)
    mr=pt([199,157],[202,143],take);fl=pt([224,157],[218,143],take)
    if at>1:mr=pt([202,143],[192,159],put_u);fl=pt([218,143],[231,160],put_u)
    m=E.actor(q,192,173,'m','side','reach',af,progress=1,targets={'right':mr});fm=E.actor(q,231,173,'f','side','look_back',af,progress=1,targets={'left':fl})
    for name,p0,h,colour in [('forceps',[202,143],m['hands']['right'],C[4]),('spare_clip',[218,143],fm['hands']['left'],C[12])]:
        pos=p0 if at<.9 else h if at<1.8 else None
        if pos:
            if name=='forceps':q.line([(pos[0]-2,pos[1]),(pos[0]+3,pos[1]+1)],colour);q.line([(pos[0]-2,pos[1]+2),(pos[0]+3,pos[1]+1)],colour)
            else:q.rect((pos[0]-1,pos[1]-1,pos[0]+2,pos[1]+1),colour)
    curtain=min(44,max(18,18+max(0,af-36)//6));q.poly([(0,0),(curtain,0),(curtain-9,181),(0,216)],F['roof'][1]);q.line([(curtain-9,0),(curtain-18,180),(0,212)],F['roof'][2],2)
    im,grade,rank=_grade_end(q.im,U(at,.8,max(1.0,dur-.05)))
    props=[{'id':'old_photo_frame','kind':'old','watermark':True,'owner':'roof_table_left','position':[113,125]}, {'id':'new_bridge_print','kind':'new','watermark':False,'owner':'drying_line','position':[203,118]}, {'id':'camera','owner':'roof_table','position':[143,136]}, {'id':'tools','owner':'table' if at<.9 else 'hands' if at<1.8 else 'put_away_pockets','position':None}, {'id':'foreground_curtain','owner':'roof_foreground','right_edge':curtain}]
    return im,_meta(s,f,t,'put_away_last_tools' if at<1.8 else 'hold_shared_space_with_music_decay',[m,fm],props,{'ending_palette_applied':True,'ending_grade':grade,'ending_dither_rank':rank,'last_frame_retains_scene':True})

_FUN={'S14':_s14,'S15':_s15,'S16':_s16,'S17':_s17,'S18':_s18,'S22':_s22,'S23':_s23,'S24':_s24,'S25':_s25,'S26':_s26,'S27':_s27,'S28':_s28}
def render(shot,local_frame,global_time):
    if shot['id'] not in _FUN:raise ValueError('part-b does not own '+shot['id'])
    im,metadata=_FUN[shot['id']](shot,max(0,int(local_frame)),float(global_time))
    if im.mode!='RGB':im=im.convert('RGB')
    if im.size!=(384,216):raise AssertionError('Native frame size drift')
    return im,metadata

def audit():
    out=R/'analysis/p5-production/part-b';out.mkdir(parents=True,exist_ok=True)
    source=R/'story/p5-r1/shots.json'
    if not source.exists():source=R/'story/p4-r1/shots.json'
    shots=[s for s in json.loads(source.read_text('utf-8'))['shots'] if s['id'] in IDS];rows=[];contact=Image.new('RGB',(384*3,240*len(shots)),E.art.rgb(C[4]));maxhand=0
    for row,s in enumerate(shots):
        hashes=[];data=[]
        for col,u in enumerate([.1,.5,.9]):
            f=round((s['end']-s['start'])*30*u);gt=s['start']+f/30;im,m=render(s,f,gt);im2,m2=render(s,f,gt)
            colours={c for _,c in im.getcolors(100000)};valid=not(colours-set(MASTER));det=im.tobytes()==im2.tobytes() and m==m2
            if not(valid and det):raise AssertionError((s['id'],u,'palette or determinism'))
            digest=hashlib.sha256(im.tobytes()).hexdigest();hashes.append(digest);contact.paste(im,(col*384,row*240));E.text(contact,(col*384+7,row*240+220),f"{s['id']} / {f}f",C[0],12,outline=None,shadow=False)
            errors=[v for a in m['actors'] for v in a.get('hand_target_errors',{}).values()];maxhand=max([maxhand]+errors)
            data.append({'progress':u,'frame':f,'sha256':digest,'palette_ok':valid,'deterministic':det,'phase':m['phase'],'actors':m['actors'],'props':m['props'],'face_boxes':m['face_boxes'],'hand_boxes':m['hand_boxes']})
        rows.append({'shot_id':s['id'],'three_times_distinct':len(set(hashes))==3,'samples':data})
    contact.save(out/'three-times-contact-sheet.png')
    report={'scope':'part-b native frame sampling; not full-film encoding or user GATE-3 acceptance','source_config':str(source),'all36_samples_palette_and_determinism_pass':True,'all12_shots_three_times_distinct':all(x['three_times_distinct'] for x in rows),'max_reported_full_actor_hand_target_error':maxhand,'shots':rows}
    (out/'sampling.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='shots'},ensure_ascii=False))

if __name__=='__main__':audit()
