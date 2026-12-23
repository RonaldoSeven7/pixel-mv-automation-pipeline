"""Refine approved P3 story into P4 formal shot plans; no source edits/render."""
from pathlib import Path
if (Path(__file__).resolve().parents[1]/'story/p4-r1/shots.json').exists():
 raise RuntimeError('Formal P4-r1 exists and has reviewed staging refinements; version the next batch instead of overwriting')
from datetime import datetime,timezone
import copy,hashlib,json,math

R=Path(__file__).resolve().parents[1];O=R/'story/p4-r1';O.mkdir(parents=True,exist_ok=True)
SOURCE=R/'story/story-data.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def textfresh(p,s):
 with p.open('x',encoding='utf-8') as f:f.write(s)
def actor(who,x,foot,view='front',pose='calm',prop=None):
 return {'id':who.upper(),'who':who,'x':x,'foot':foot,'view':view,'pose':pose,'prop':prop,'scale':1,'coordinate_space':'384x216 logical canvas; whole-pixel anchors'}

# Layouts are native drawing instructions, not crops/zooms of small sprites.
# Insert modes require independently authored hands/faces/paper at that framing.
P={
'S01':dict(mode='wet_print_hands_insert',t=.70,actors=[],focus=[258,123],camera=[0,0,0,0],pose='raise_wet_print',recipe='左侧手绘标题A；右侧水盘、夹纸手与已处理的镜中共同工作湿印件。水面高光退去让原本影像可见，不能用旧水痕合照替代；右上铜／琥珀灯。',bounds=[[232,90,347,162]],props=['last_roll_wet_print:clamp','tray:workbench','old_photo:dry_area_offscreen']),
'S02':dict(mode='scene_full',t=.57,actors=[actor('m',177,167,'side','reach','wood_clip'),actor('f',231,168,'left','reach','wood_clip')],focus=[205,126],camera=[0,0,9,0],pose='receive_clip',recipe='两人朝内托篷，接夹子的两手在中心；人物与低位街面完整，篷边占上框。',bounds=[[160,107,246,172]],props=['camera:inside_rack','tripod:F_bag_side','wood_clip:M_hand_to_pocket']),
'S03':dict(mode='shelter_medium_independent',t=.64,actors=[actor('f',203,169,'left','lookdown','bag_tripod')],focus=[156,145],camera=[0,0,0,0],pose='leave_empty_place',recipe='女主在右半，左半干燥座位和放包后留下的空位占等重面积；中景身体独立绘制，不放大全身精灵。',bounds=[[175,103,232,173]],props=['bag:F_shoulder','tripod:F_bag_side','empty_place:left']),
'S04':dict(mode='protect_camera_hands_insert',t=.43,actors=[],focus=[192,127],camera=[0,0,0,0],pose='different_priorities',recipe='独立近景：左边苔绿袖把相机护向胸口，右边赭金袖抢救框中旧照；倾倒水杯与沿照片左侧形成的水痕同时可读。',bounds=[[53,85,329,161]],props=['camera:M_hands','old_photo:F_hands_watermark_forms_left','water_cup:table_tipped','frame:corner_wet']),
'S05':dict(mode='scene_full',t=.65,actors=[actor('f',249,156,'side','step','bag_tripod'),actor('m',156,149,'side','sad')],focus=[201,151],camera=[0,0,0,0],pose='leave_platform',recipe='女主沿右下台阶离开，男主在左后门内迟到；门槛上相机、旧照、钥匙和叠围裙形成一组可见退还物。',bounds=[[139,91,271,169]],props=['camera:platform','old_photo:platform','keys:platform','apron:platform','tripod:F_bag_side']),
'S06':dict(mode='studio_medium_independent',t=.67,actors=[actor('m',174,166,'side','hold','portrait')],focus=[241,133],camera=[0,0,12,0],pose='cover_empty_place',recipe='男主占左三分之一；台上完美单人肖像遮住旧框，右侧空凳清楚保留。中景主体独立绘制，不能与S15同构图。',bounds=[[147,99,205,169]],props=['keys:dish','old_photo:behind_frame','ideal_portrait:frame_front','camera:rack','last_roll:inside_camera']),
'S07':dict(mode='empty_chair_crop_insert',t=.58,actors=[],focus=[218,132],camera=[0,0,0,0],pose='push_mask_away',recipe='独立桌面俯视：苔绿袖手从右推开遮幅纸，旧单人样片的空椅角从下方露出；不出现未拍出的双人合照。',bounds=[[85,75,318,162]],props=['old_single_proof:table','mask_paper:pushed_right','camera:studio_rack_offscreen']),
'S08':dict(mode='scene_full',t=.60,actors=[actor('m',252,170,'left','reach')],focus=[178,145],camera=[0,0,-9,0],pose='late_empty_hand',recipe='与S03错开轴位：男主由右向左，左中空位旁有两位低对比路人互相让位；男主双手空着，背带和旧照都不能出现。',bounds=[[232,109,273,175]],props=['camera:studio_rack_offscreen','old_photo:studio_offscreen','background_pair:left_midground']),
'S09':dict(mode='old_photo_hands_insert',t=.48,actors=[],focus=[196,119],camera=[0,0,0,0],pose='keep_original',recipe='独立近景：水痕旧合照及乳白保护背板占中心，完美单人肖像放倒在后；左水痕固定，人物服色与桥景清楚。结尾才以半身挂背带衔接下一镜。',bounds=[[71,35,325,177]],props=['old_photo:M_hands_to_coat_pocket','backboard:under_old_photo','camera:neck_after_insert','frame:studio_table']),
'S10':dict(mode='scene_wide',t=.64,actors=[actor('m',173,181,'side','step','camera_neck')],focus=[200,163],camera=[0,0,18,-6],pose='ascend_alone',recipe='远景河堤台阶呈左下到右上，男主只占小面积；近层草、人物中层与远河岸同时可读，旧照只露衣袋边。',bounds=[[153,121,195,185]],props=['camera:M_neck','old_photo:M_coat_pocket','backboard:M_coat_pocket']),
'S11':dict(mode='scene_full',t=.66,actors=[actor('m',241,178,'left','hold','old_photo')],focus=[185,135],camera=[0,0,0,0],pose='compare_photo_to_bridge',recipe='男主位于右三分之一面对左侧桥拱，旧照中的两人和现实左侧空位形成对照；无三脚架、无女主。',bounds=[[219,116,263,183]],props=['camera:M_neck','old_photo:M_left_hand','backboard:under_old_photo','tripod:absent']),
'S12':dict(mode='scene_wide',t=.55,actors=[actor('m',258,179,'left','camera','camera_hand_old_photo_other')],focus=[174,146],camera=[0,0,0,0],pose='unfilled_position',recipe='开阔烈日桥面，男主缩在画面右侧，左侧旧双人站位空着；以空间扩张回应副歌，不重复S11相同人物位置。',bounds=[[238,119,280,184]],props=['camera:M_right_hand','old_photo:M_left_hand','tripod:absent']),
'S13':dict(mode='tear_face_photo_insert',t=.62,actors=[],focus=[230,117],camera=[0,0,0,0],pose='stop_before_watermark',recipe='独立脸／手近景：苔绿领口与男主侧脸在右，左下旧照只露固定水痕边；拇指离开脸颊后在旧照上方停手，泪只落背板边。',bounds=[[89,42,328,163]],props=['camera:M_chest','old_photo:M_left_hand','backboard:under_old_photo','tear:backboard_edge']),
'S14':dict(mode='last_roll_mirror_print_insert',t=.69,actors=[],focus=[248,121],camera=[0,0,0,0],pose='discover_existing_image',recipe='与开场同一湿印件、夹持方向与盘沿；女主拿相机的镜中形象和镜外工作男主可见。不是旧水痕合照，不是桥上新照。回忆白纸边从本镜移除。',bounds=[[152,49,348,164]],props=['last_roll_wet_print:clamp_to_drying_rack','old_photo:dry_studio_area_offscreen','frame:dry_studio_area_offscreen']),
'S15':dict(mode='studio_medium_independent',t=.66,actors=[actor('m',186,162,'side','hold','old_frame'),actor('f',311,160,'left','listen','bag_tripod')],focus=[235,134],camera=[0,0,0,0],pose='repair_frame_seen',recipe='从门口看进：右侧门框和女主肩部形成前景，男主在中层修框，旧痕仍清楚，右后新湿印件留暗房架。与S06空凳角度相反。',bounds=[[159,98,335,166]],props=['old_photo:repaired_frame','frame:workbench','ideal_portrait:aside','last_roll_wet_print:darkroom_rack_offscreen','tripod:F_bag_side']),
'S16':dict(mode='tripod_feet_shelter_insert',t=.64,actors=[actor('f',252,171,'left','reach','tripod')],focus=[172,145],camera=[0,0,0,-6],pose='prepare_two_places',recipe='低位中景，展开的三条脚架腿在前层，女主移一腿到干燥区，左右两个空站位可读。与S03看包等待完全不同。',bounds=[[146,91,276,177]],props=['tripod:F_hand_unfolded','camera:absent','two_standing_positions:empty']),
'S17':dict(mode='mirror_two_people_insert',t=.63,actors=[],focus=[202,115],camera=[0,0,0,0],pose='invite_into_reflection',recipe='独立近景镜面：女主在右前持共享相机、左手向忙碌男主伸出，男主半身在左镜边；按快门前保留一瞬共同工作，不能只画水痕旧照。',bounds=[[84,34,324,165]],props=['camera:F_hands','last_roll:inside_camera','tripod:door_bag_offscreen']),
'S18':dict(mode='tripod_bag_hands_insert',t=.62,actors=[],focus=[230,131],camera=[0,0,6,0],pose='unbuckle_tripod',recipe='独立手部近景：赭金袖、摄影包侧带、折叠脚架三者对应；右手解扣接住脚架，结尾回头向左门内。包不能随脚架消失。',bounds=[[99,63,327,165]],props=['bag:F_shoulder_after_unbuckle','tripod:F_right_hand','camera:studio_rack_offscreen']),
'S19':dict(mode='studio_medium_independent',t=.61,actors=[actor('m',173,163,'side','reach','tripod_end'),actor('f',222,163,'left','reach','tripod_end')],focus=[199,142],camera=[0,0,0,0],pose='accept_tripod_invitation',recipe='桌面在后而不是挡住交接；M左、F右相向，折叠脚架横在两人手间。旧框单独在后方台上，不被男主持出。',bounds=[[150,101,244,168]],props=['tripod:F_to_shared_to_M','old_photo:repaired_frame_on_table','camera:rack_to_F_neck']),
'S20':dict(mode='scene_full',t=.51,actors=[actor('m',229,168,'side','reach','keys'),actor('f',275,169,'side','calm','camera_neck')],focus=[238,128],camera=[0,0,24,0],pose='lock_door_then_leave',recipe='门锁在M右手、折叠脚架在另一手；F站右侧不催促，理相机背带。末段两人向右并行，留下门一瞬。',bounds=[[209,106,294,173]],props=['tripod:M_left_hand','camera:F_neck','keys:M_right_hand_to_pocket','old_frame:inside_store_offscreen']),
'S21':dict(mode='scene_full',t=.64,actors=[actor('m',180,177,'side','reach','tripod_left_hand'),actor('f',219,167,'left','reach','camera_neck')],focus=[202,137],camera=[0,0,18,-6],pose='take_empty_hand',recipe='女主在右上一级回身朝左，男主在左下一级先稳脚架后递空手；两只空手在中心接触，台阶高度区别清楚。',bounds=[[159,107,240,182]],props=['tripod:M_left_hand','camera:F_neck','empty_hands:brief_contact','old_photo:store_offscreen']),
'S22':dict(mode='scene_wide',t=.60,actors=[actor('m',173,180,'side','reach','tripod'),actor('f',224,178,'left','camera','camera')],focus=[194,145],camera=[0,0,12,0],pose='stabilise_camera_together',recipe='远景由桥入口向中层，男主撑脚架、女主装相机；桥面有足够路径表明抵达，无旧照或框。',bounds=[[152,118,247,184]],props=['tripod:M_hands_to_ground','camera:F_hands_to_tripod','old_photo:store_offscreen']),
'S23':dict(mode='bridge_medium_independent',t=.65,actors=[actor('m',211,178,'side','step'),actor('f',250,177,'left','reach')],focus=[228,137],camera=[0,0,0,0],pose='step_into_shared_frame',recipe='相机和脚架在左前景、两人在中层。女主伸手邀请，男主已经主动离开镜头后走向她；关键帧不是两人盯着相机站立。',bounds=[[187,110,272,181]],props=['tripod:ground_left_foreground','camera:tripod','old_photo:store_offscreen']),
'S24':dict(mode='ribbon_faces_hands_insert',t=.61,actors=[],focus=[209,104],camera=[0,0,0,0],pose='retie_ribbon_together',recipe='独立双人脸手近景：先有对视再伸手，青绿发带在女主发旁，两人手共同系好；背景相机仍在脚架上，不让道具瞬移到手。',bounds=[[57,31,331,163]],props=['ribbon:F_hair_to_hands_to_F_hair','camera:tripod_offscreen','tripod:ground_offscreen']),
'S25':dict(mode='scene_full',t=.58,actors=[actor('m',224,164,'left','hold','folding_tripod'),actor('f',186,167,'side','camera','camera')],focus=[205,140],camera=[0,0,-12,6],pose='pack_and_descend',recipe='河堤上平台开始收架而非桥中央瞬移；相机先由F收回挂颈，再共同扶脚架；下行路径与去程相反。',bounds=[[163,106,245,172]],props=['camera:F_hands_to_neck','tripod:shared_then_M','old_photo:store_offscreen']),
'S26':dict(mode='scene_wide',t=.62,actors=[actor('m',192,173,'side','clip','wood_clip'),actor('f',233,173,'left','newprint','new_photo')],focus=[205,122],camera=[0,0,0,0],pose='hang_new_print',recipe='金色屋顶远景，绳高可触及；新照无水痕，旧框独立在桌左。人物有共同劳动，三类照片不能混用。',bounds=[[173,110,253,177]],props=['new_photo:drying_line','old_photo:repaired_frame_on_table_left','last_roll_print:studio_archive_offscreen','camera:roof_table']),
'S27':dict(mode='old_new_photo_hands_insert',t=.60,actors=[],focus=[199,113],camera=[0,0,0,0],pose='keep_watermark_and_new_image',recipe='独立双照片近景：修好的旧框左水痕、新合照无水痕；两人手扶稳框角和新纸边。两张图的人物衣色相同但姿态不同，不能同图复制加水线。',bounds=[[50,38,337,165]],props=['old_photo:frame_table','new_photo:drying_line_adjacent','M_hand:frame_corner','F_hand:outside_watermark']),
'S28':dict(mode='scene_wide',t=.40,actors=[actor('m',192,173,'side','calm'),actor('f',231,173,'left','smile')],focus=[215,134],camera=[0,0,0,0],pose='leave_space_for_future',recipe='回屋顶远景，工具收好，旧框和新照仍原位；近处帘角占一角，末帧保留环境结束感。8级调色板抖色是收束，不把4秒误写为实际入夜。',bounds=[[172,111,253,177]],props=['old_photo:frame_table','new_photo:line','tools:put_away','camera:table'])
}

PHASES={
 'S01':[(0,.18,'纸面与水盘先稳定'),(.18,.46,'夹纸抬起，角度改变'),(.46,.70,'反光退去，既有影像可见'),(.70,.88,'标题与署名停留'),(.88,1,'水纹／篷边形状匹配退出')],
 'S19':[(0,.16,'M误以为F取框，轻推旧框'),(.16,.32,'F先扶稳框，阻止误解'),(.32,.55,'F递出折叠脚架一端'),(.55,.70,'M预备后握住，短暂停顿'),(.70,.86,'F取相机理背带挂颈'),(.86,1,'M点头，脚架归M，双方准备出门')],
 'S20':[(0,.16,'M回头看店内未完工作'),(.16,.31,'M抬钥匙对准锁孔，F理背带'),(.31,.49,'旋锁并停一下确认'),(.49,.61,'钥匙收入夹克袋，M稳住脚架'),(.61,.94,'两人向右走，摄影规则短跟随'),(.94,1,'人物出画，留门一瞬')],
 'S21':[(0,.27,'F先一步上行，M持脚架跟随'),(.27,.43,'F停步转身，有脚底稳定和头肩先导'),(.43,.62,'F伸空手，M先稳脚架再递手'),(.62,.79,'握手借力，共同跨最后一级'),(.79,.93,'两人松手调整到同向，F指桥面'),(.93,1,'停步缓冲，落脚匹配桥上脚架落地')],
 'S23':[(0,.17,'M习惯性退回镜头后'),(.17,.36,'F回望伸手，先等M目光'),(.36,.57,'M迟疑半步后主动向F走'),(.57,.72,'F拨定时杆后离开相机'),(.72,1,'并肩三拍等待，自然对视')],
 'S28':[(0,.26,'双人收起最后工具'),(.26,.51,'手部回到安静站姿'),(.51,.76,'帘角规则步进，环境仍有层次'),(.76,1,'调色板8级抖色随原声余韵收束')]
}

CONTACTS={
 'S01':{'props':{'wet_print':[258,123],'paper_clamp':[314,99],'tray_edge':[246,158]},'hands':{'M_right':[314,99]}},
 'S04':{'props':{'camera':[124,110],'old_photo':[244,127],'tipped_cup':[198,111]},'hands':{'M_right':[130,113],'F_left':[239,129]}},
 'S07':{'props':{'mask_paper_edge':[224,113],'empty_chair_image':[172,133]},'hands':{'M_right':[258,129]}},
 'S09':{'props':{'old_photo':[196,113],'backboard':[196,123]},'hands':{'M_left':[83,165],'M_right':[309,166]}},
 'S13':{'props':{'old_photo_left_watermark':[119,143],'backboard_edge':[132,161],'camera_chest':[245,174]},'hands':{'M_left':[138,157],'M_right':[247,87]}},
 'S14':{'props':{'wet_print':[250,116],'paper_clamp':[315,86]},'hands':{'M_right':[315,86]}},
 'S15':{'props':{'old_frame':[211,127],'new_print_rack_offscreen':[363,78]},'hands':{'M_right':[223,126]}},
 'S16':{'props':{'tripod_head':[186,119],'tripod_dry_leg':[168,166]},'hands':{'F_left':[188,121]}},
 'S17':{'props':{'camera':[230,112],'mirror_edge':[88,88]},'hands':{'F_right':[236,112],'F_left':[173,126]}},
 'S18':{'props':{'bag_buckle':[217,123],'folded_tripod':[246,132]},'hands':{'F_right':[247,132],'F_left':[216,123]}},
 'S19':{'props':{'folded_tripod_center':[199,141],'tripod_M_end':[191,141],'tripod_F_end':[205,141],'old_frame_table':[213,117],'camera_rack':[269,111]},'hands':{'M_right':[191,141],'F_left':[205,141]}},
 'S20':{'props':{'door_lock':[238,126],'tripod_M_left_grip':[219,151],'camera_F_neck':[275,149]},'hands':{'M_right':[238,126],'M_left':[219,151],'F_right':[277,149]}},
 'S21':{'props':{'tripod_M_left_grip':[172,159],'camera_F_neck':[220,145],'joint_empty_hands':[202,146]},'hands':{'M_right':[202,146],'F_left':[202,146],'M_left':[172,159]}},
 'S22':{'props':{'tripod_head':[185,146],'tripod_left_foot':[171,180],'tripod_right_foot':[201,180],'camera_on_head':[185,139]},'hands':{'M_right':[182,151],'F_left':[191,142]}},
 'S23':{'props':{'tripod_head':[168,148],'camera_on_head':[168,141],'timed_release':[172,141],'shared_sleeve_touch':[230,155]},'hands':{'F_left':[230,155],'M_right':[230,155]}},
 'S24':{'props':{'ribbon_knot':[225,84]},'hands':{'M_right':[219,87],'F_left':[229,88]}},
 'S25':{'props':{'tripod_joint':[208,145],'camera_F_neck':[187,147]},'hands':{'M_right':[211,145],'F_left':[202,145]}},
 'S26':{'props':{'drying_clip':[204,119],'new_print':[240,153],'old_frame_table':[128,132]},'hands':{'M_right':[204,119],'F_left':[240,153]}},
 'S27':{'props':{'old_watermark':[117,119],'old_frame_corner':[95,151],'new_photo_corner':[298,126]},'hands':{'M_right':[95,151],'F_left':[298,126]}}
}

def beat_times(a,b):
 lo=math.ceil((a-5.3)/.9091-1e-6);hi=math.floor((b-5.3)/.9091+1e-6)
 return [round(5.3+i*.9091,5) for i in range(lo,hi+1)]
def marker(t):
 bar=math.floor((t-5.3)/3.6364)+1
 if bar<1:return '谱前'
 beat=1+(t-(5.3+(bar-1)*3.6364))/.9091
 return f'm{bar}b{beat:.3f}'

def build():
 data=json.loads(SOURCE.read_text('utf-8'));before=sha(SOURCE)
 rows=[]
 default=[(0,.17,'动作预备、视线先导'),(.17,.52,'主要动作过程'),(.52,.70,'物件／目光接触和停顿'),(.70,.88,'后果明确可读'),(.88,1,'缓冲与转场准备')]
 for src in data['shots']:
  s=copy.deepcopy(src);spec=P[s['id']];dur=s['end']-s['start'];past=s['id'] in {f'S{i:02}' for i in range(2,14)}|{'S16','S17'}
  frame_time=round(s['start']+dur*spec['t'],5)
  s['formal_stage']='P4 formal storyboard, waiting GATE-2';s['story_approved_under_GATE1']=True;s['approved']=False
  s['keyframe']={'time':frame_time,'progress':spec['t'],'render_mode':spec['mode'],'native_resolution':[384,216],
   'camera_scale':1,'independent_closeup_required':'insert' in spec['mode'] or 'medium_independent' in spec['mode'],
   'recipe':spec['recipe'],'actors':spec['actors'],'focal_point':spec['focus'],'critical_action_boxes':spec['bounds'],
   'action_state':spec['pose'],'past_memory_border':past,'memory_rule':'乳白纸边＋克制琥珀锚点' if past else '无回忆纸边',
   'title':'A' if s['id']=='S01' else None}
  contacts=CONTACTS.get(s['id'],{'props':{},'hands':{}})
  s['keyframe']['prop_anchors']=contacts['props'];s['keyframe']['hand_targets']=contacts['hands']
  s['keyframe']['contact_rule']='These are screen-space contact goals at representative frame, not default wrist coordinates. Bend/reach the relevant arm or author the insert; never move a prop independently to conceal missed grip.'
  cx,cy,ex,ey=spec['camera'];s['camera_start']={'x':cx,'y':cy,'zoom':1};s['camera_end']={'x':ex,'y':ey,'zoom':1}
  s['camera_motion_plan']={'method':'hold' if (cx,cy)==(ex,ey) else 'integer_step_with_hold_windows','minimum_step_px':1,
    'step_interval_frames':3 if abs(ex-cx)>0 or abs(ey-cy)>0 else None,'interpolation':'No fractional camera positions or resampling; move only in a bounded interval, hold before/after.','parallax_integer_ratio':[1,2,4] if s['id'] in ['S10','S21'] else None}
  s['prop_state']=spec['props'];s['prop_state_entry']=s['continuity']['entry'];s['prop_state_exit']=s['continuity']['exit']
  s['action_phases']=[{'start':round(s['start']+a*dur,5),'end':round(s['start']+b*dur,5),'start_progress':a,'end_progress':b,'action':txt,'render_frame_start':round((s['start']+a*dur)*30),'render_frame_end_exclusive':round((s['start']+b*dur)*30)} for a,b,txt in PHASES.get(s['id'],default)]
  s['time_markers']={'shot_start':s['start'],'shot_end_exclusive':s['end'],'start_music':marker(s['start']),'end_music':marker(s['end']),
    'nominal_beats_inside':beat_times(s['start'],s['end']),'keyframe_time':frame_time,'sampling_rule':'Time remains continuous; renderer samples t=frame/30 and never changes approved vocal timings.'}
  # Use approved display windows, not just P3 context IDs, when drawing captions.
  s['subtitle_plan']={'source':'analysis/lyrics.txt + lyrics.srt + word-timing.json; use original global t',
    'style':'none' if not s['lyric_lines'] else 'chorus' if s['id'] in ['S12','S13','S22','S23'] else 'memory' if past else 'verse',
    'preferred_slot':'none' if not s['lyric_lines'] else 'top_center' if s['id'] in ['S12','S13','S22','S23'] else 'bottom_left' if past else 'bottom_center',
    'font_logical_px':24 if s['id'] in ['S12','S13','S22','S23'] else 12,'max_characters_per_line':7 if s['id'] in ['S12','S13','S22','S23'] else 14,
    'max_lines':2,'critical_action_boxes':spec['bounds'],'avoidance':'Actual word/caption timing from approved P2; if a neighbouring line display overlaps a cut, preserve its approved display window and choose the next scene slot without resetting the line.'}
  if s['id']=='S01':s['subtitle_plan']['style']='title_A_only';s['subtitle_plan']['font_logical_px']=12
  s['render_requirements']={'fixed_palette':'assets/palettes/master-96.json','scale_nearest':5,'output':[1920,1080],
   'fps':30,'actor_pose_rate':15,'deterministic_seed':117,'never_scale_small_actor_for_closeup':True,
   'transition_alpha':'Forbidden without palette re-quantisation; prefer physical occlusion, matched cut, palette dither.'}
  s['silent_reading_test']={'expected':s['audience_reading'],'status':'awaits actual keyframe/animation human review; written expectation is not a passed test'}
  rows.append(s)
 preview={'start':134.3922,'end':158.0288,'duration':23.6366,'shot_ids':['S19','S20','S21'],
  'content':'接受三脚架邀请→锁门共同出发→河堤伸手互助','rationale':'包含真实角色行动、两次有依据转场、三个场景、歌词样式与音乐转折；不以风景滑动替代剧情。',
  'fps':30,'sample_frame_count':709,'audio_rule':'Use original song slice at exact global start; frame count 709 produces23.633333s, within one30fps frame of23.6366s. Do not stretch audio.',
  'critical_props':['tripod:F_to_M_in_S19','camera:rack_to_F_neck_in_S19','old_photo_and_frame:remain_store','keys:M_lock_to_pocket_S20'],
  'caption_line_context':['L20','L21','L22','L23','L24'],'caption_note':'L24 may begin its already-approved early display just before sample end; do not invent a different lyric onset. The global approved display windows govern actual drawing.',
  'opening_separate_preview':{'start':0,'end':8.9364,'title':'A','song_structure_unchanged':True}}
 result={'version':'p4-storyboard-r1','status':'formal storyboard prepared; waiting GATE-2','source_story':str(SOURCE),'source_story_sha256':before,
  'gate1_approved_in_user_message':True,'gate2_approved':False,'logical_canvas':[384,216],'output':[1920,1080],'fps':30,
  'duration':205.662041,'source_lyrics':'analysis/lyrics.txt / lyrics.srt only; JSON contains line IDs, no full lyric text',
  'preview':preview,'scene_dynamic_plan':dynamic_plan(),'shot_count':len(rows),'shots':rows,
  'limits':['Formal plans do not certify finished keyframes, loop animations, or human silent-view comprehension.','Do not use P3 generic hold pose for a different photo ID.','P4 implements and checks actual motion; GATE-1 approval did not approve these future tests.']}
 fresh(O/'shots.json',result)
 docs(result)
 checks={'28_contiguous_shots':len(rows)==28 and rows[0]['start']==0 and all(abs(a['end']-b['start'])<1e-6 for a,b in zip(rows,rows[1:])) and abs(rows[-1]['end']-205.662041)<1e-6,
  'P3_story_source_unchanged':sha(SOURCE)==before,'all_source_actions_times_scenes_preserved':all((a['id'],a['start'],a['end'],a['scene_id'],a['action'])==(b['id'],b['start'],b['end'],b['scene_id'],b['action']) for a,b in zip(rows,data['shots'])),
  'five_shot_sizes':len({s['shot_size'] for s in rows})==5,'28_distinct_composition_recipes':len({s['keyframe']['recipe'] for s in rows})==28,
  'all_keyframes_inside_shot':all(s['start']<s['keyframe']['time']<s['end'] for s in rows),'all_keyframes_native_scale1':all(s['keyframe']['camera_scale']==1 for s in rows),
  'all_closeups_require_independent_art':all(s['keyframe']['independent_closeup_required'] for s in rows if s['shot_size'] in ['特写','近景']),
  'all_action_phases_cover_shot':all(abs(s['action_phases'][0]['start']-s['start'])<1e-5 and abs(s['action_phases'][-1]['end']-s['end'])<1e-5 and all(abs(a['end']-b['start'])<1e-5 for a,b in zip(s['action_phases'],s['action_phases'][1:])) for s in rows),
  'preview23_6366s_three_shots':15<=preview['duration']<=30 and preview['shot_ids']==['S19','S20','S21'],
  'all_camera_coordinates_integer':all(all(isinstance(v,int) for v in s[k].values()) for s in rows for k in ['camera_start','camera_end']),
  'GATE2_unapproved':not result['gate2_approved'] and all(not s['approved'] for s in rows),'all_8_scenes_3_dynamics':len(result['scene_dynamic_plan'])==8 and all(len(x['elements'])>=3 for x in result['scene_dynamic_plan'])}
 fresh(O/'plan-validation.json',{'created_utc':datetime.now(timezone.utc).isoformat(),'all_pass':all(checks.values()),'checks':checks,'scope':'Formal plan structure and source preservation, not motion/art acceptance','shots_sha256':sha(O/'shots.json')})
 print(json.dumps({'shots':len(rows),'preview':preview,'all_pass':all(checks.values()),'checks':len(checks)},ensure_ascii=False));assert all(checks.values())

def dynamic_plan():
 values={
 'front':[('awning','篷边与下摆','±1px/48frame wind loop'),('plants','叶簇','±1px/36frame lag loop'),('puddles','残湿地面反光','16frame discrete glint tiles')],
 'studio':[('curtain','窗帘纸边','±1px/60frame air movement'),('paper_edge','台上纸边','1px delayed lift every72frame'),('light_patch','窗光分级斑','bounded1px step, no brightness flash')],
 'darkroom':[('water','盘内波纹','8phase discrete2px arcs'),('drip','夹纸滴水','one bounded drop every45–75frame'),('vent','通风扇叶','4phase native redraw, no subpixel rotation')],
 'shelter':[('roof_drip','廊檐余水','bounded drop every36frame'),('leaves','路树叶簇','±1px/48frame wind'),('road_life','远处车辆/路人','1px every3frame within far-plane bounds')],
 'stairwell':[('hanging_strap','摄影包带','±1px lag after body turn'),('window_leaf_shadow','窗外叶影','discrete1px/18frame bounded shift'),('air_paper','平台纸角','1px/60frame, not floating dust everywhere')],
 'riverside':[('water','河面分级反光','8phase tiles, no alpha'),('grass','近层草簇','±1–2px/48frame lag'),('far_traffic','远岸车辆','1px every3frame, bounded behind bank')],
 'bridge':[('water','河面反光','8phase discrete motion'),('hair_cloth','头发衣摆/发带','1–2px lag with same left-to-right wind'),('bank_traffic','远岸车辆/骑行者','integer step1px every3frame')],
 'roof':[('prints','晾片与纸角','1px bounded oscillation, clips stay fixed'),('cloth','近层布帘','integer step1px every6frame, bounded occlusion'),('plants','盆栽叶簇','1px wind lag, do not move pots')]
 }
 return [{'scene_id':key,'elements':[{'id':a,'subject':b,'motion_rule':c,'status':'P4 planned; must be measured after rendering'} for a,b,c in vals],'minimum_layers':['foreground','actor_interaction_midground','far_environment'],'palette_source':'master-96.json'} for key,vals in values.items()]

def docs(d):
 intro='''# P4正式分镜 r1

依据用户已确认的GATE-1推荐组合开发；384×216、30fps、D故事、两主角、片头A与三变体字幕已锁定。28镜仍保留P3已批准故事的时间、场景与具体行动，不添加剧情。此阶段细化实际构图、动作阶段、道具和摄影，所有新镜头／测试仍等待GATE-2。

机器配置为shots.json；正文仅用L编号。静态图和动画实际产物由主流程生成，本文件不能代替对实际画面的理解／流畅度验收。

'''
 sections=[intro]
 for s in d['shots']:
  k=s['keyframe'];sections.append(f"## {s['id']} · {s['title']} · {s['start']:.5f}–{s['end']:.5f}秒\n\n景别：{s['shot_size']}；场景：{s['scene_id']}；时空：{s['story_time']}。\n\n行动：{s['action']}\n\n正式构图：{k['recipe']}\n\n观众从画面读到：{s['audience_reading']}\n\n代表帧：{k['time']:.5f}秒；原生独立画法：{k['render_mode']}；{('需要独立细节资产，不放大全身精灵。' if k['independent_closeup_required'] else '人物与环境同网格。')}\n\n摄影：{s['camera']} 位置从{s['camera_start']}到{s['camera_end']}；位移按整数步进且有前后停留。\n\n字幕：{s['subtitle_plan']['style']}／{s['subtitle_plan']['preferred_slot']}，L编号{', '.join(s['lyric_lines']) or '无词'}；保持P2实际显示窗。\n\n关键道具：{'；'.join(s['prop_state'])}。\n\n动作节奏：\n\n"+'\n'.join(f"- {p['start']:.3f}–{p['end']:.3f}：{p['action']}。" for p in s['action_phases'])+f"\n\n转出：{s['transition_out']}\n\n风险：{s['risk']}\n\n")
 textfresh(O/'storyboard.md',''.join(sections))
 shots=['# P4正式镜头清单\n\n下列时间保持已批准故事配置，不把30fps取样误作改变音乐时间。具体动作、构图和素材在storyboard.md／shots.json。\n\n']
 for s in d['shots']:
  shots.append(f"- **{s['id']} {s['title']}**：{s['start']:.5f}–{s['end']:.5f}秒；{s['shot_size']}；{s['scene_id']}；{s['keyframe']['render_mode']}；歌词行{', '.join(s['lyric_lines']) or '无词'}；关键帧{s['keyframe']['time']:.5f}秒。\n")
 textfresh(O/'shot-list.md',''.join(shots))
 continuity=['# P4逐镜连续性与道具锁\n\n旧照左侧水痕固定；湿印件来自最后一卷的镜中共同工作；新合照无水痕，三个ID不得混用。S20后旧框／旧照留店，桥上只有相机／三脚架；屋顶旧框在桌、新照在绳。\n\n']
 for s in d['shots']:
  continuity.append(f"## {s['id']} · {s['title']}\n\n入镜：{s['continuity']['entry']}\n\n出镜：{s['continuity']['exit']}\n\n光／天气：{s['continuity']['weather_light']}\n\n画面关键道具：{'；'.join(s['prop_state'])}。\n\n回忆状态：{s['keyframe']['memory_rule']}。\n\n演员锚点："+('；'.join(f"{a['id']} x={a['x']} foot={a['foot']} view={a['view']} pose={a['pose']} prop={a['prop']}" for a in s['keyframe']['actors']) or '独立近景中只绘画外袖口、手或脸，不误加全身角色')+'。\n\n')
 continuity.append('''## 代表样片的接触锚点

S19两手握折叠脚架端点(191,141)/(205,141)，旧框在后方台(213,117)。S20男主右手触门锁(238,126)，左手稳脚架(219,151)，女主相机挂颈(275,149)。S21两只空手共同接触(202,146)，男主另一手稳脚架(172,159)，女主相机仍挂颈(220,145)。这些是代表帧接触目标，需要弯臂／抬手达到，不能沿用普通P3水平伸手导致手与锁／脚架脱离。完整各镜手／道具锚点在shots.json的keyframe。
''')
 textfresh(O/'continuity.md',''.join(continuity))
 transition=['# P4正式转场与摄影执行\n\n采用动作／物件／遮挡匹配与调色板抖色；不做普通alpha交叉淡化或连续分数缩放。摄影的整数步进必须有运动窗口与前后停留，不能把目标12px摊到全部七秒造成不规则量化。\n\n']
 for i,s in enumerate(d['shots']):
  transition.append(f"## {s['id']} → {d['shots'][i+1]['id'] if i+1<len(d['shots']) else '原曲结束'} · {s['end']:.5f}秒\n\n{s['transition_out']}\n\n构图锁：{s['keyframe']['recipe']}\n\n连续性锁：{s['continuity']['exit']}\n\n音乐点：{s['time_markers']['end_music']}。真实切点保持秒数，由30fps采样；误差不超过一帧。\n\n")
 transition.append('''## 代表性样片的两次转场

- S19→S20（141.66500秒）：脚架交接结束、M稳住物件的手，匹配到M转动门锁的手；靠道具重心和行动回应连接相邻空间，先确认F相机挂颈、M脚架归属。
- S20→S21（148.93780秒）：两人向右出门，前景门柱或近处叶簇短遮挡后，以河堤左下继续向右上入画。移除背景前须保留出场方向，不让两人从桥中心凭空出现。
- 样片134.39220–158.02880秒共23.63660秒，S19/S20/S21完整。S18若完整加入会达30.45485秒，超出15–30秒要求，故不纳入本次样片。

开场0–8.93640秒单独出预览，从0秒原曲起，不在音频前加静帧或额外音乐。GATE-2之前不得全片动画渲染。
''')
 textfresh(O/'transition-plan.md',''.join(transition))
 textfresh(O/'README.md','''# P4正式分镜包 r1

shots.json为主配置，继承已批准P3故事，仅细化构图／动作／锚点。28镜原起止时间和故事行动不变，完整覆盖205.662041秒。预览推荐S19–S21，134.39220–158.02880秒，23.63660秒；片头另出0–8.93640秒。

storyboard.md、shot-list.md、continuity.md、transition-plan.md供人读。keyframe中的独立近景模式需要另画脸／手／纸／镜面资产；不能把P3小精灵放大。原生所有坐标整数，近景也不使用亚像素旋转或分数缩放。动画实际结果与接触表由主流程补齐；本包自身不声称完成真人无字幕理解测试或动作验收。GATE-2未批准。
''')

if __name__=='__main__':build()
