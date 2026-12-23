"""Approved P3 silhouettes with articulated, integer-grid P4 animation.

frame is a local 30fps frame. Feet metadata are the actual drawn shoe anchors.
For a flat walk use x = base_x + walk_root(frame, direction), fixed foot.
"""
from pathlib import Path
from functools import lru_cache
import math, json, hashlib, subprocess
from PIL import Image, ImageDraw
from p3_art import PX,C,MASTER,person,indexed_asset,camera,print_photo,text

R=Path(__file__).resolve().parents[1]
OUT=R/'assets/animation/p4-r2';AN=R/'analysis/p4-character/r2'
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe')
ALIASES={'stand':'idle','lookdown':'look_down','lookup':'look_up','lookback':'look_back','sit_down':'sit','stand_up':'standup','offer':'reach','receive':'reach','carry':'grip','hold':'grip','wipe':'tear','turn_stop':'turn'}
ACTIONS=['idle','walk','stop','turn','sit','standup','look_down','look_up','look_back','reach','withdraw','grip','tear','step_up']
POSE_COUNTS={'idle':6,'walk':8,'stop':6,'turn':5,'sit':8,'standup':8,'look_down':6,'look_up':6,'look_back':5,'reach':8,'withdraw':8,'grip':6,'tear':8,'step_up':8}
ACTION_FRAMES={'idle':240,'walk':96,'stop':48,'turn':40,'sit':48,'standup':48,'look_down':48,'look_up':48,'look_back':40,'reach':48,'withdraw':48,'grip':90,'tear':48,'step_up':48}

def walk_root(frame,direction=1):
    """Regular 1px per two output frames; eight pixels per gait cycle."""
    return (1 if direction>=0 else -1)*(max(0,int(frame))//2)

def blink_at(frame):
    """Deterministic irregular onsets, separated by 3.4–4.9 seconds."""
    f=max(0,int(frame));t=102
    if f<t:return False
    intervals=(129,114,147,109,102)
    i=0
    while t+4<=f:
        t+=intervals[i%len(intervals)];i+=1
    return t<=f<t+4

def _lerp(a,b,t):return round(a+(b-a)*t)
def _progress(action,frame,progress):
    if progress is not None:return max(0.,min(1.,float(progress)))
    length=ACTION_FRAMES.get(action,48)
    return min(1.,(int(frame)//2)/max(1,(length//2)-1))

@lru_cache(maxsize=48)
def _head(who,view,emotion):
    q=PX(alpha=True);person(q,64,100,who,view,emotion)
    # Independent head/neck part of the approved silhouette, no rescaling.
    return q.im.crop((56,50,73,70))

def _draw_head(layer,x,top,who,orientation,emotion,closed,tilt,lag):
    # Quarter views have independently redrawn cheek/eye/hair clusters.
    base='side' if orientation in ['side','left'] else 'back' if orientation=='back' else 'front'
    im=_head(who,base,emotion).copy()
    if orientation=='left':im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    d=ImageDraw.Draw(im)
    if orientation in ['quarter_right','quarter_left']:
        im=_head(who,'front',emotion).copy();d=ImageDraw.Draw(im)
        right=orientation=='quarter_right'
        if right:
            d.polygon([(1,5),(4,5),(4,15),(2,16),(1,12)],fill=C[6]);d.rectangle((5,9,6,9),fill=C[9]);d.rectangle((6,9,6,10),fill=C[0]);d.rectangle((12,9,13,9),fill=C[0]);d.rectangle((13,10,14,12),fill=C[8])
        else:
            d.polygon([(13,5),(16,5),(16,13),(14,16),(13,12)],fill=C[6]);d.rectangle((10,9,11,9),fill=C[9]);d.rectangle((10,9,10,10),fill=C[0]);d.rectangle((4,9,5,9),fill=C[0]);d.rectangle((2,10,3,12),fill=C[8])
    if closed and orientation!='back':
        if orientation=='side':d.line((11,10,13,10),fill=C[6]);d.rectangle((12,9,12,9),fill=C[9])
        elif orientation=='left':d.line((3,10,5,10),fill=C[6]);d.rectangle((4,9,4,9),fill=C[9])
        else:
            d.rectangle((5,9,6,10),fill=C[9]);d.rectangle((10,9,11,10),fill=C[9]);d.line((5,10,6,10),fill=C[6]);d.line((10,10,11,10),fill=C[6])
    # Hair/bob lag is attached to the head silhouette rather than translating it.
    if lag and who=='f':d.rectangle((1,15,2,16+abs(lag)),fill=C[6])
    elif lag:d.rectangle((1,5,2,5+abs(lag)),fill=C[7])
    layer.im.paste(im,(round(x)-8,round(top)-1+tilt),im)

def draw_actor(q,x,foot,who='m',view='front',action='idle',frame=0,prop=None,progress=None,hand_targets=None):
    """Draw into the existing 384-grid canvas, returning actual joint metadata.

    view is front/side/left/back. action frame zero starts the action; static
    holds are naturally repeatable. walk_root must also advance caller root x.
    prop can be 'camera', 'old_photo', 'new_photo', or 'tripod'; caller may bind
    its own prop using the returned two actual hand anchors instead.
    """
    if q.w!=384:raise ValueError('P4 actor rig is authored on the locked 384px grid')
    action=ALIASES.get(action,action);frame=max(0,int(frame));x=round(x);foot=round(foot)
    if action not in ACTIONS:raise ValueError(f'Unknown actor action: {action}')
    reverse=view=='left';direction=-1 if reverse else 1
    # All articulation happens in local coordinates. Mirror only the final
    # integer raster and transform all returned anchors by the same operation.
    layer=PX(alpha=True);layer.p=q.p;cx=64;ground=100;top=ground-49
    count=POSE_COUNTS[action];p=_progress(action,frame,progress)
    pose=min(count-1,round(p*(count-1)))
    body_dx=0;body_dy=0;head_tilt=0;orientation='side' if view in ['side','left'] else view
    lag=0;emotion='calm';root_y_shift=0;closed=blink_at(frame)
    feet={'left':[cx-4,ground-1],'right':[cx+4,ground-1]};contacts={'left':True,'right':True}
    if action=='walk':
        k=(frame//2)%8;pose=k
        if k<4:
            feet['right']=[cx+2-k,ground-1]
            feet['left']=[cx+[-2,-1,1,2][k],ground-1-[0,2,3,1][k]]
            contacts={'right':True,'left':False}
        else:
            j=k-4;feet['left']=[cx+2-j,ground-1]
            feet['right']=[cx+[-2,-1,1,2][j],ground-1-[0,2,3,1][j]]
            contacts={'right':False,'left':True}
        body_dy=[0,1,0,-1,0,1,0,-1][k];lag=[-1,-1,0,1,1,1,0,-1][k]
    elif action=='idle':
        pose=(frame//10)%6;body_dy=[0,0,-1,-1,0,1][pose];lag=[0,0,-1,-1,0,1][pose]
    elif action in ['sit','standup']:
        amount=pose/7 if action=='sit' else 1-pose/7
        body_dx=round(-4*amount+[0,1,2,3,3,2,1,0][pose]);body_dy=round(4*amount)
    elif action=='stop':
        body_dx=[2,2,1,0,-1,0][pose];body_dy=[-1,0,1,1,0,0][pose];lag=[1,1,0,-1,-1,0][pose]
        # Settle from the last gait phase: each moving foot releases contact.
        lx=[-1,-1,-1,-2,-3,-4][pose];rx=[2,3,4,4,4,4][pose]
        feet={'left':[cx+lx,ground-1-(1 if pose in [3,4] else 0)],'right':[cx+rx,ground-1-(1 if pose==0 else 0)]}
        contacts={'left':pose<2 or pose==5,'right':pose>=2}
    elif action in ['turn','look_back']:
        orientation=['side','quarter_right','front','quarter_left','left'][pose]
        body_dx=[0,0,0,-1,0][pose];lag=[1,1,0,-1,0][pose]
    elif action=='look_down':head_tilt=[0,1,2,2,1,0][pose];emotion='lookdown'
    elif action=='look_up':head_tilt=[0,-1,-2,-2,-1,0][pose];emotion='listen'
    elif action=='grip':
        pose=(frame//8)%6;body_dy=[0,0,-1,-1,0,0][pose]
    elif action=='tear':head_tilt=[0,0,1,1,1,1,0,0][pose];emotion='sad'
    elif action=='step_up':
        # One 4px ascent with planted feet declared on different actual levels.
        u=pose/7;body_dy=-round(4*u)
        approach=min(1,pose/3)
        feet['right']=[cx+4+round(5*approach),ground-1-round(4*approach)]
        feet['left']=[cx-4+round(8*max(0,(pose-3)/4)),ground-1-round(4*max(0,(pose-3)/4))]
        contacts={'left':pose<3 or pose==7,'right':pose>=3}
    hip=[cx+body_dx,top+32+body_dy];shoulder_y=top+22+body_dy
    # Rounded cluster silhouette and planted feet; limbs are drawn, never
    # shifted as a complete full-body bitmap to simulate gait.
    layer.ellipse((cx-9,ground-1,cx+10,ground+1),q.p[1])
    female=who=='f';coat=C[12] if female else C[10];highlight=C[13] if female else C[11]
    knee_pts={}
    for name,depth in [('left',-1),('right',1)]:
        fx,fy=feet[name]
        kx=round((hip[0]+fx)/2)+depth;ky=round((hip[1]+fy)/2)
        if action in ['sit','standup']:
            amount=pose/7 if action=='sit' else 1-pose/7;kx+=round(8*amount);ky-=round(3*amount)
        if action=='walk' and not contacts[name]:kx+=3;ky-=2
        knee_pts[name]=[kx,ky]
        layer.line([(hip[0]+depth*3,hip[1]),(kx,ky),(fx,fy-1)],C[0],5)
        layer.line([(hip[0]+depth*3,hip[1]),(kx,ky),(fx,fy-1)],C[14] if female else C[1],3)
        layer.line([(kx,ky),(fx,fy-2)],C[15] if female else C[2])
        if female:layer.line([(kx,ky+1),(fx,fy-2)],C[9],2)
        layer.rect((fx-2,fy-1,fx+3,fy),C[0]);layer.rect((fx-1,fy-1,fx,fy-1),C[3])
    if female:
        hem_sway=lag
        layer.poly([(hip[0]-6,hip[1]-2),(hip[0]+6,hip[1]-2),(hip[0]+9+hem_sway,hip[1]+10),(hip[0]-8+hem_sway,hip[1]+10)],C[14]);layer.line([(hip[0]-3,hip[1]+2),(hip[0]-4+hem_sway,hip[1]+8)],C[15]);layer.line([(hip[0]+3,hip[1]+2),(hip[0]+5+hem_sway,hip[1]+8)],C[2])
    bx=cx+body_dx;by=top+body_dy
    width=7 if orientation in ['front','back'] else 6
    layer.poly([(bx-width+1,by+19),(bx+width-2,by+19),(bx+width+1,by+23),(bx+width,by+34),(bx-width,by+34),(bx-width-1,by+23)],C[0]);layer.poly([(bx-width+2,by+20),(bx+width-3,by+20),(bx+width-1,by+23),(bx+width-2+lag,by+33),(bx-width+1,by+33),(bx-width+1,by+24)],coat)
    layer.rect((bx-4,by+21,bx-2,by+32),highlight);layer.rect((bx-1,by+20,bx+1,by+27),C[4]);layer.line([(bx+1,by+27),(bx+1,by+33)],C[0]);layer.rect((bx+2,by+28,bx+4,by+29),highlight)
    if orientation=='back':layer.rect((bx-4,by+21,bx+3,by+30),coat);layer.line([(bx-5,by+23),(bx+5,by+30)],C[6])
    arms={'left':[[bx-7,shoulder_y],[bx-10,by+31],[bx-8,by+35]],'right':[[bx+6,shoulder_y],[bx+9,by+31],[bx+7,by+35]]}
    if action=='walk':
        swing=[-3,-2,0,2,3,2,0,-2][pose]
        arms['right']=[[bx+6,shoulder_y],[bx+7+swing,by+29],[bx+5+swing,by+34]];arms['left']=[[bx-7,shoulder_y],[bx-8-swing,by+29],[bx-6-swing,by+34]]
    if action in ['reach','withdraw']:
        t=pose/7 if action=='reach' else 1-pose/7
        arms['right']=[[bx+6,shoulder_y],[_lerp(bx+9,bx+11,t),_lerp(by+31,by+27,t)],[_lerp(bx+7,bx+19,t),_lerp(by+35,by+27,t)]]
    if action=='grip' or (prop in ['tripod','old_photo','new_photo','camera'] and action not in ['reach','withdraw']):
        squeeze=[0,0,1,1,0,0][pose%6]
        arms['right']=[[bx+6,shoulder_y],[bx+9,by+28],[bx+2-squeeze,by+29]];arms['left']=[[bx-7,shoulder_y],[bx-8,by+28],[bx-2+squeeze,by+30]]
    if action=='tear':
        # Approach, contact, wipe, hold, release. Hand never jumps to face.
        hx=[7,8,8,5,4,4,6,7][pose];hy=[35,29,23,17,15,17,26,35][pose]
        arms['right']=[[bx+6,shoulder_y],[bx+10,by+21 if pose in [3,4,5] else by+28],[bx+hx,by+hy]]
    if action=='step_up':
        arms['right']=[[bx+6,shoulder_y],[bx+11,by+25],[bx+17,by+23]]
    # Native two-bone hand targets. World targets and the final raster share
    # the same mirror transform; inaccessible targets are reported, not hidden.
    target_errors={};target_reachable={}
    for name,target in (hand_targets or {}).items():
        if name not in arms:raise ValueError('Hand target must be left/right')
        endpoint=[cx+direction*(round(target[0])-x),ground+round(target[1])-foot]
        sx,sy=arms[name][0];dx=endpoint[0]-sx;dy=endpoint[1]-sy;distance=math.hypot(dx,dy);reachable=distance<=18+1e-7
        if distance>18:endpoint=[round(sx+dx*18/distance),round(sy+dy*18/distance)]
        dx=endpoint[0]-sx;dy=endpoint[1]-sy;distance=max(.01,math.hypot(dx,dy));height=math.sqrt(max(0,81-(distance/2)**2));sign=1 if (-dy/distance)*(1 if name=='right' else -1)>=0 else -1
        elbow=[round((sx+endpoint[0])/2+sign*(-dy/distance)*height),round((sy+endpoint[1])/2+sign*(dx/distance)*height)]
        arms[name]=[[sx,sy],elbow,endpoint];actual=[x+direction*(endpoint[0]-cx),foot+(endpoint[1]-ground)];target_errors[name]=round(math.dist(actual,target),6);target_reachable[name]=reachable
    for name,points in arms.items():
        layer.line(points,C[0],4);layer.line(points,coat,2);hx,hy=points[-1];layer.rect((hx-1,hy-1,hx+1,hy+1),C[9])
    layer.rect((bx-2,by+16,bx+2,by+20),C[8])
    _draw_head(layer,bx,by,who,orientation,emotion,closed,head_tilt,lag)
    # Distinct breathing / squeeze phases include local seam/fold changes,
    # retaining the approved silhouette and palette rather than six duplicates.
    if action in ['idle','grip']:
        k=pose%6;layer.rect((bx-5+(k%3),by+25+(k//3),bx-5+(k%3),by+26+(k//3)),highlight)
    if action=='tear' and pose in [3,4,5]:layer.rect((bx+3,by+11+head_tilt,bx+3,by+14+head_tilt),C[15])
    hand_r=arms['right'][-1]
    if prop=='camera':camera(layer,bx-4,by+26)
    elif prop in ['old_photo','new_photo']:print_photo(layer,bx-4,by+27,9,7,prop=='old_photo')
    elif prop=='tripod':
        hx,hy=hand_r;layer.line([(hx,hy-7),(hx+1,hy+15)],C[0],3);layer.line([(hx+2,hy-6),(hx+4,hy+14)],C[2],2);layer.rect((hx-1,hy-5,hx+3,hy-3),C[12])
    # Local raster placement/mirroring and anchor transform use identical x.
    box=layer.im.getbbox();crop=layer.im.crop(box)
    if reverse:crop=crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT);local_left=2*cx-(box[2]-1)
    else:local_left=box[0]
    q.im.paste(crop,(x-cx+local_left,foot-ground+box[1]),crop)
    def point(v):return [x+direction*(v[0]-cx),foot+(v[1]-ground)]
    foot_meta={name:{'point':point(v),'contact':contacts[name]} for name,v in feet.items()}
    return {'who':who,'action':action,'frame':frame,'pose_id':pose,'pose_count':count,'root':[x,foot],'direction':direction,'orientation':orientation,'feet':foot_meta,'hands':{name:point(v[-1]) for name,v in arms.items()},'hand_target_errors':target_errors,'hand_target_reachable':target_reachable,'knees':{name:point(v) for name,v in knee_pts.items()},'hip':point(hip),'head_offset':[body_dx,body_dy+head_tilt],'body_offset':[body_dx,body_dy],'secondary_offset':lag,'blink':closed,'prop':prop,'planted_metadata_is_actual_drawn_shoe_anchor':True,'frame_hold':2,'approved_by_user':False}

def make_assets():
    OUT.mkdir(parents=True,exist_ok=True);AN.mkdir(parents=True,exist_ok=True)
    if (AN/'manifest.json').exists():raise RuntimeError('P4-r1 action evidence exists; preserve it and version the next batch')
    records=[];gait=[];allmeta=[]
    for who in ['m','f']:
        for action in ACTIONS:
            folder=OUT/who;folder.mkdir(exist_ok=True)
            count=POSE_COUNTS[action];cells=[]
            for k in range(count):
                q=PX(alpha=True);arg=None if action in ['idle','walk','grip'] else k/(count-1)
                frame=k*10 if action=='idle' else k*2 if action=='walk' else k*8 if action=='grip' else round(k/(count-1)*(ACTION_FRAMES[action]-1))
                draw_actor(q,192,142,who,'side' if action in ['walk','stop','sit','standup','step_up'] else 'front',action,frame=frame,progress=arg)
                cell=q.im.crop((163,87,224,148));cells.append(cell)
            strip=Image.new('RGBA',(61*count,61))
            for i,cell in enumerate(cells):strip.paste(cell,(61*i,0),cell)
            indexed_asset(strip).save(folder/f'{action}-strip.png',transparency=255)
            duration=ACTION_FRAMES[action];metadata=[]
            cmd=[str(FF),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','384x216','-r','30','-i','-','-an','-vf','scale=768:432:flags=neighbor','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(folder/f'{action}.mp4')]
            process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
            for frame in range(duration):
                q=PX(key='studio');q.rect((0,0,383,215),C[4]);q.line([(0,166),(383,166)],C[2]);x=125+walk_root(frame) if action=='walk' else 192
                if action in ['sit','standup']:
                    q.rect((176,151,196,153),C[7]);q.rect((176,153,178,167),C[6]);q.rect((194,153,196,167),C[6]);q.rect((175,136,178,151),C[6])
                meta=draw_actor(q,x,166,who,'side' if action in ['walk','stop','sit','standup','step_up'] else 'front',action,frame)
                metadata.append(meta);text(q.im,(14,14),f'{who.upper()} / {action}',C[0],12,outline=None,shadow=False);process.stdin.write(q.im.tobytes())
            process.stdin.close();error=process.stderr.read().decode();rc=process.wait()
            if rc:raise RuntimeError(error)
            path=folder/f'{action}-metadata.json';path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n','utf-8')
            record={'who':who,'action':action,'poses':count,'frames':duration,'fps':30,'video':(folder/f'{action}.mp4').relative_to(R).as_posix(),'strip':(folder/f'{action}-strip.png').relative_to(R).as_posix(),'metadata':path.relative_to(R).as_posix(),'distinct_strip_cells':len({hashlib.sha256(c.tobytes()).hexdigest() for c in cells})};records.append(record)
            allmeta+=metadata
            if action in ['walk','stop','step_up']:gait+=metadata
            print(json.dumps(record),flush=True)
    # Ground-relative numeric check uses consecutive frames of the same
    # explicitly planted foot only, on a constant world plane.
    slip=[]
    action_slip={}
    for action in ['walk','stop','step_up']:
        local=[]
        for who in ['m','f']:
            row=[m for m in gait if m['who']==who and m['action']==action]
            for a,b in zip(row,row[1:]):
                for foot in ['left','right']:
                    if a['feet'][foot]['contact'] and b['feet'][foot]['contact']:
                        aa=a['feet'][foot]['point'];bb=b['feet'][foot]['point'];local.append(math.dist(aa,bb))
        action_slip[action]=max(local,default=0);slip+=local
    blinks=[f for f in range(900) if blink_at(f) and not blink_at(f-1)]
    minima={'idle':4,'walk':8,'stop':4,'turn':4,'sit':6,'standup':6,'look_down':3,'look_up':3,'look_back':4,'reach':6,'withdraw':6,'grip':4,'tear':6,'step_up':6}
    validation={'scope':'P4 articulated action technical checks, not artistic/user acceptance','walk_planted_slip_max_px':action_slip['walk'],'walk_slip_below1':action_slip['walk']<1,'planted_slip_by_action_px':action_slip,'all_tested_plants_below1':max(slip)<1,'blink_onsets_frames':blinks,'blink_intervals_seconds':[(b-a)/30 for a,b in zip(blinks,blinks[1:])],'all_actions_independent_video_and_strip':len(records)==28,'all_strips_distinct_pose_count':all(r['distinct_strip_cells']==r['poses'] for r in records),'distinct_pose_minimums':minima,'all_action_minimums_met':all(r['distinct_strip_cells']>=minima[r['action']] for r in records),'secondary_offsets_seen':sorted({m['secondary_offset'] for m in allmeta}),'all_pending_gate2':True,'repeated_hold_or_return_poses_are_not_new_distinct_drawings':True}
    (AN/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n','utf-8')
    (AN/'manifest.json').write_text(json.dumps({'records':records,'validation':validation,'interface':'draw_actor(q,x,foot,who,view,action,frame=0,prop=None,progress=None)','walk_rule':'x=base+walk_root(frame,direction); foot fixed during stance; 1px/2 output frames','source_file':str(Path(__file__)),'palette':'approved master96','approved':False},ensure_ascii=False,indent=2)+'\n','utf-8')
    # Publish current pointers while retaining the complete original r1 batch.
    if (AN.parent/'manifest.json').exists() and not (AN.parent/'first-r1').exists():
        archive=AN.parent/'first-r1';archive.mkdir()
        for name in ['manifest.json','validation.json']:
            if (AN.parent/name).exists():(archive/name).write_bytes((AN.parent/name).read_bytes())
    for name in ['manifest.json','validation.json']:(AN.parent/name).write_bytes((AN/name).read_bytes())
    print(json.dumps(validation),flush=True)

if __name__=='__main__':make_assets()
