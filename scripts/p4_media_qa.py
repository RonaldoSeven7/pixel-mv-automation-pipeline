"""Check actual P4 media, native motion, exact source slices and gain."""
from pathlib import Path
import json,math,subprocess,hashlib,re,argparse
import numpy as np
from PIL import Image
import p4_engine as E
from p4_render import FF,PROBE,decode_ok,probe,sha
R=Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser();args.add_argument('--out-dir',default='analysis/p4-final');opts=args.parse_args()
O=R/opts.out_dir;O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8'))
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def cmd(args):
 p=subprocess.run([str(FF),'-v','error',*map(str,args)],capture_output=True)
 if p.returncode:raise RuntimeError(p.stderr.decode('utf-8','replace'))
 return p.stdout
def pcm(path,start=None):
 args=['-i',path,'-vn']
 if start is not None:args+=['-af',f'atrim=start={start:.8f}:duration=4,asetpts=PTS-STARTPTS']
 args+=['-t','4','-ac','1','-ar','16000','-f','f32le','-']
 return np.frombuffer(cmd(args),dtype='<f4').astype(np.float64)
def sound_check(receipt):
 out=[]
 for variant in ['file','original_file']:
  p=R/receipt[variant];pinfo=probe(p);v=next(s for s in pinfo['streams'] if s['codec_type']=='video');a=next(s for s in pinfo['streams'] if s['codec_type']=='audio')
  meter=subprocess.run([str(FF),'-nostats','-i',str(p),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace').stderr
  tail=meter.split('Summary:')[-1];integrated=float(re.search(r'I:\s*([-\d.]+)\s*LUFS',tail)[1]);peak=float(re.search(r'Peak:\s*([-\d.]+)\s*dBFS',tail)[1])
  out.append({'path':receipt[variant],'variant':variant,'decoded':decode_ok(p),'frames':int(v['nb_frames']),'fps':v['r_frame_rate'],'dimensions':[v['width'],v['height']],'video_duration':float(v['duration']),'audio_duration':float(a['duration']),'av_duration_delta_s':abs(float(v['duration'])-float(a['duration'])),'sample_rate':a['sample_rate'],'lufs':integrated,'true_peak_dbtp':peak,'video_bitstream_hash':cmd(['-i',p,'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()})
 actual=pcm(R/receipt['file']);reference=pcm(R.parent/'song.mp3',receipt['start']);n=min(len(actual),len(reference));actual=actual[:n];reference=reference[:n]
 size=1<<(2*n-1).bit_length();corr=np.fft.irfft(np.fft.rfft(actual,size)*np.conj(np.fft.rfft(reference,size)),size);bound=800;small=np.concatenate([corr[-bound:],corr[:bound+1]]);lag=int(np.argmax(small))-bound;gain=20*math.log10(np.sqrt(np.mean(actual**2))/np.sqrt(np.mean(reference**2)))
 rho=float(np.dot(actual,reference)/(np.linalg.norm(actual)*np.linalg.norm(reference)))
 return {'variants':out,'identical_encoded_video_streams':out[0]['video_bitstream_hash']==out[1]['video_bitstream_hash'],'source_start_s':receipt['start'],'source_correlation_first4s':rho,'source_delay_samples_at16k':lag,'source_delay_s':lag/16000,'measured_rms_gain_db_first4s':gain,'gain_parameter_db':19,'metering_note':'AAC may change reconstructed peaks slightly; no compressor/limiter/EQ/tempo/pitch filter.'}

media={};native={};checks={}
for kind in ['sample','opening']:
 receipt=read(R/f'render/p4-r1/{kind}-current.json');media[kind]=sound_check(receipt);row=read(R/receipt['metadata']);last={};slips=[];bad=[];hand=[];identical=0;longest=0;last_hash=None;changes=[];lastimage=None
 for m in row:
  for a in m.get('actors',[]):
   key=(m['shot_id'],a['who']);prev=last.get(key)
   if prev:
    for foot,v in a['feet'].items():
     if v['contact'] and prev['feet'][foot]['contact']:
      delta=math.dist(v['world_point'],prev['feet'][foot]['world_point']);slips.append(delta)
      if delta>=1:bad.append({'frame':m['index'],'actor':a['who'],'foot':foot,'delta':delta})
   last[key]=a;hand.extend(a.get('hand_target_errors',{}).values())
  if m['native_sha256']==last_hash:identical+=1
  else:identical=0
  longest=max(longest,identical+1);last_hash=m['native_sha256']
  # Actual saved raster sample difference, keeping legitimate edits separate.
  if m['index']%15==0:
   im=np.asarray(Image.open(R/receipt['native_dir']/f"{m['index']:04}.png").convert('RGB')).astype(float)
   if lastimage is not None:changes.append(float(np.mean(np.abs(im-lastimage))/255))
   lastimage=im
 selected=[0,len(row)-1]+([90,218,219,436,437,570,650] if kind=='sample' else [42,90,159,200,250]);deterministic=[]
 for i in selected:
  im,_=(E.sample_frame if kind=='sample' else E.opening_frame)(i);deterministic.append(hashlib.sha256(im.tobytes()).hexdigest()==row[i]['native_sha256'])
 native[kind]={'frames':len(row),'max_same_foot_world_slip_px':max(slips,default=0),'foot_slip_failures':bad,'max_hand_target_error_px':max(hand,default=0),'max_identical_native_frame_run':longest,'sampled_half_second_mean_abs_differences':changes,'selected_frames_deterministic':all(deterministic)}
 checks[kind+'_media_decode_av_duration']=all(v['decoded'] and v['av_duration_delta_s']<=1/30 and v['dimensions']==[1920,1080] and v['fps']=='30/1' and v['sample_rate']=='44100' for v in media[kind]['variants'])
 checks[kind+'_same_video_two_levels']=media[kind]['identical_encoded_video_streams']
 checks[kind+'_exact_original_source_slice']=abs(media[kind]['source_delay_s'])<=1/30 and media[kind]['source_correlation_first4s']>.97
 checks[kind+'_linear_gain19_measured']=abs(media[kind]['measured_rms_gain_db_first4s']-19)<.15 and all(v['true_peak_dbtp']<0 for v in media[kind]['variants'])
 checks[kind+'_deterministic_native_frames']=native[kind]['selected_frames_deterministic']
 checks[kind+'_no_long_unintended_freeze']=native[kind]['max_identical_native_frame_run']<=30
checks['sample_same_foot_world_plants_below1']=native['sample']['max_same_foot_world_slip_px']<1
checks['sample_hand_targets_exact']=native['sample']['max_hand_target_error_px']==0
unit=read(R/'analysis/p4-character/manifest.json');units=[]
for r in unit['records']:
 p=R/r['video'];info=probe(p);v=next(x for x in info['streams'] if x['codec_type']=='video');units.append({'who':r['who'],'action':r['action'],'full_decode':decode_ok(p),'frames':int(v['nb_frames']),'expected_frames':r['frames'],'fps':v['r_frame_rate'],'distinct_drawings':r['distinct_strip_cells']})
checks['all28_action_videos_decode30fps']=len(units)==28 and all(x['full_decode'] and x['frames']==x['expected_frames'] and x['fps']=='30/1' for x in units)
checks['unit_action_minimums_and_plants']=unit['validation']['all_action_minimums_met'] and unit['validation']['all_tested_plants_below1']
opening=read(R/read(R/'render/p4-r1/opening-current.json')['metadata'])
checks['opening_title_and_credits_timing']=not opening[0]['title']['title_visible'] and opening[159]['title']['title_complete'] and opening[180]['title']['credits_visible'] and not opening[-1]['title']['title_visible']
checks['opening_no_lyrics_no_extra_audio_prefix']=all(x['no_lyrics'] and x['music_source_start']==0 for x in opening)
result={'scope':'Actual P4 media and native motion/source verification; not user artistic acceptance','all_pass':all(checks.values()),'checks':checks,'media':media,'native':native,'action_videos':units,'gate2_approved':False}
fresh(O/'media-motion-validation.json',result);print(json.dumps({'all_pass':result['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'source_delays_s':{k:v['source_delay_s'] for k,v in media.items()},'gain_db':{k:v['measured_rms_gain_db_first4s'] for k,v in media.items()},'native':{k:{a:b for a,b in v.items() if a in ['max_same_foot_world_slip_px','max_hand_target_error_px','max_identical_native_frame_run']} for k,v in native.items()}},ensure_ascii=False));assert result['all_pass']
