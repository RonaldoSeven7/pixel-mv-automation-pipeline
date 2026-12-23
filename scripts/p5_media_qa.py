"""Actual encoded full-film decoding, exact source/gain checks and review frames."""
from pathlib import Path
import argparse,hashlib,json,math,re,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from p4_render import FF,PROBE,decode_ok,probe,sha,run
import p5_engine as P
R=P.R
ap=argparse.ArgumentParser();ap.add_argument('--out-dir',default='analysis/p5-review/r1');args=ap.parse_args();O=R/args.out_dir;O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8'))
def fresh(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def command(args):
 r=subprocess.run([str(FF),*map(str,args)],capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr.decode('utf-8','replace')[-4000:])
 return r.stdout
def meter(path):
 r=subprocess.run([str(FF),'-hide_banner','-nostats','-i',str(path),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace');assert r.returncode==0;tail=r.stderr.split('Summary:')[-1]
 return {'lufs':float(re.search(r'I:\s*([-\d.]+)\s*LUFS',tail)[1]),'lra':float(re.search(r'LRA:\s*([-\d.]+)\s*LU',tail)[1]),'true_peak_dbtp':float(re.search(r'Peak:\s*([-\d.]+)\s*dBFS',tail)[1])}
def pcm(path,start):
 return np.frombuffer(command(['-v','error','-i',path,'-vn','-af',f'atrim=start={start:.8f}:duration=4,asetpts=PTS-STARTPTS','-t','4','-ac','1','-ar','16000','-f','f32le','-']),dtype='<f4').astype(np.float64)
def alignment(path,start,reference):
 a=pcm(path,start);b=pcm(reference,start);n=min(len(a),len(b));a=a[:n];b=b[:n];size=1<<(2*n-1).bit_length();c=np.fft.irfft(np.fft.rfft(a,size)*np.conj(np.fft.rfft(b,size)),size);bound=800;offset=int(np.argmax(np.concatenate([c[-bound:],c[:bound+1]])))-bound
 return {'start_s':start,'samples':n,'lag_at16k_samples':offset,'lag_s':offset/16000,'correlation':float(a@b/(np.linalg.norm(a)*np.linalg.norm(b))),'rms_gain_db':20*math.log10(np.sqrt(np.mean(a*a))/np.sqrt(np.mean(b*b)))}
def category(im):
 hsv=np.asarray(im.convert('HSV')).astype(float)/255;h=hsv[:,:,0]*360;s=hsv[:,:,1];v=hsv[:,:,2];weight=s*(v>.08);den=weight.sum();w=float((weight*((h<=70)|(h>=330))).sum()/den) if den else 0;c=float((weight*((h>=150)&(h<=300))).sum()/den) if den else 0
 return {'mean_v':float(v.mean()),'mean_s':float(s.mean()),'warm_weight_share':w,'cool_weight_share':c,'category':'warm' if w>=.5 and w-c>=.1 else 'cool' if c>=.5 and c-w>=.1 else 'mixed'}
def sheet(items,path,columns=4):
 font=ImageFont.truetype(str(R/'assets/fonts/Cubic_11.ttf'),24);rows=math.ceil(len(items)/columns);im=Image.new('RGB',(columns*384,rows*244),P.C[4]);d=ImageDraw.Draw(im)
 for i,(label,p) in enumerate(items):
  x=i%columns*384;y=i//columns*244;im.paste(Image.open(p).convert('RGB').resize((384,216),Image.Resampling.NEAREST),(x,y));d.text((x+6,y+217),label,font=font,fill=P.C[0])
 im.save(path)
current=read(R/'render/p5-r1/current.json');source=R.parent/'song.mp3';source_meter=meter(source);checks={};variants={}
for level in ['gain19','original-level']:
 rec=current['variants'][level];p=R/rec['file'];pr=probe(p);v=next(x for x in pr['streams'] if x['codec_type']=='video');a=next(x for x in pr['streams'] if x['codec_type']=='audio');stats=meter(p);align=[alignment(p,s,source) for s in [0,40,83,112,158,187,201]]
 stats.update({'path':rec['file'],'sha256_matches':sha(p)==rec['sha256'],'full_decode':decode_ok(p),'frames':int(v['nb_frames']),'width':v['width'],'height':v['height'],'fps':v['r_frame_rate'],'profile':v['profile'],'pix_fmt':v['pix_fmt'],'video_duration':float(v['duration']),'audio_duration':float(a['duration']),'av_delta_s':abs(float(v['duration'])-float(a['duration'])),'video_start_s':float(v.get('start_time',0)),'audio_start_s':float(a.get('start_time',0)),'audio_sample_rate':int(a['sample_rate']),'video_stream_sha256':command(['-v','error','-i',p,'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip(),'source_alignment_windows':align});variants[level]=stats
 checks[level+'_codec_dimensions_fps_frames']=stats['frames']==6170 and stats['fps']=='30/1' and stats['width']==1920 and stats['height']==1080 and stats['profile']=='High' and stats['pix_fmt']=='yuv420p' and stats['audio_sample_rate']==44100
 checks[level+'_full_decode_and_hash']=stats['full_decode'] and stats['sha256_matches']
 checks[level+'_AV_within_one_frame_starts0']=stats['av_delta_s']<1/30 and stats['video_start_s']==0 and stats['audio_start_s']==0
 checks[level+'_seven_windows_no_audio_offset']=all(abs(x['lag_s'])<1/30 and x['correlation']>.97 for x in align)
 checks[level+'_only_expected_linear_gain']=all(abs(x['rms_gain_db']-rec['gain_db'])<.25 for x in align)
 checks[level+'_no_reconstructed_clipping']=stats['true_peak_dbtp']<0
 print(json.dumps({'media_checked':level,'frames':stats['frames'],'lufs':stats['lufs'],'peak':stats['true_peak_dbtp']},ensure_ascii=False),flush=True)
checks['identical_encoded_video_two_levels']=variants['gain19']['video_stream_sha256']==variants['original-level']['video_stream_sha256']
checks['metered_gain19_and_original_matches_source']=abs((variants['gain19']['lufs']-source_meter['lufs'])-19)<=.2 and abs(variants['original-level']['lufs']-source_meter['lufs'])<=.2
checks['SRT_exact_approved_copy']=sha(R/current['srt'])==sha(R/'analysis/lyrics.srt')
timestamps=json.loads(run([PROBE,'-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',R/current['file']])[0])['frames']
pts=[float(f['best_effort_timestamp_time']) for f in timestamps if 'best_effort_timestamp_time' in f]
pts_report={'frames':len(pts),'first':pts[0],'last':pts[-1],'max_global_frame_grid_error_s':max(abs(t-i/30) for i,t in enumerate(pts)),'max_frame_interval_error_s':max(abs(b-a-1/30) for a,b in zip(pts,pts[1:]))}
checks['encoded_video_PTS_follows_global_clock_within_one_frame']=len(pts)==6170 and pts_report['max_global_frame_grid_error_s']<1/30
frames=O/'encoded-half-second';frames.mkdir(exist_ok=True);run([FF,'-v','error','-y','-i',R/current['file'],'-vf',"select=not(mod(n\\,15)),scale=384:216:flags=neighbor",'-fps_mode','vfr',frames/'frame-%04d.png'])
paths=sorted(frames.glob('frame-*.png'));checks['full_encoded_half_second_samples']=len(paths)==math.ceil(6170/15)
colour=[{'index':i*15,'time_s':i/2,**category(Image.open(p).convert('RGB'))} for i,p in enumerate(paths)];summary={'samples':len(colour),'method':'Fixed n=15*k only; P1 PIL HSV weighted hue rule, V>0.08. Cut extras excluded from proportions. Encoded yuv420p->RGB frames, nearest downsample384216.','warm_pct':100*sum(x['category']=='warm' for x in colour)/len(colour),'cool_pct':100*sum(x['category']=='cool' for x in colour)/len(colour),'bright_meanV_over045_pct':100*sum(x['mean_v']>.45 for x in colour)/len(colour)}
fresh(O/'encoded-color-series.json',{'summary':summary,'frames':colour})
pages=[]
for a in range(0,len(paths),24):
 p=O/f'contact-sheet-{a//24+1:02d}.png';sheet([(f'{(a+j)/2:06.2f}s',f) for j,f in enumerate(paths[a:a+24])],p);pages.append(p.relative_to(R).as_posix())
overview=Image.new('RGB',(1536,math.ceil(len(paths)/8)*124),P.C[4]);d=ImageDraw.Draw(overview);font=ImageFont.truetype(str(R/'assets/fonts/Cubic_11.ttf'),12)
for i,p in enumerate(paths):
 x=i%8*192;y=i//8*124;overview.paste(Image.open(p).resize((192,108),Image.Resampling.NEAREST),(x,y));d.text((x+3,y+108),f'{i/2:06.2f}s',font=font,fill=P.C[0])
overview.save(O/'contact-sheet.png')
# Exact cut-neighbour and lyric frames in one decode pass. Extra samples are
# used only for visual review, never added to colour-proportion weights.
cut_indices={s['id']:list(range(max(0,P.bounds(s)[0]-8),min(6170,P.bounds(s)[0]+9),2)) for s in P.SHOTS[1:]}
lyric_indices={line['line_id']:math.ceil((next(e for e in P.E.TIMING['events'] if e['line_id']==line['line_id'])['start']+.15)*30) for line in P.E.TIMING['lines']}
selected=sorted(set(n for ns in cut_indices.values() for n in ns)|set(lyric_indices.values()));cuts=O/'selected-encoded';cuts.mkdir(exist_ok=True);by_index={}
# FFmpeg's expression parser has a finite recursion budget. Small batches
# preserve exact global frame selection without a hundreds-term expression.
for start in range(0,len(selected),48):
 batch=selected[start:start+48];folder=cuts/f'batch-{start//48:02}';folder.mkdir(exist_ok=True);selection='+'.join(f'eq(n\\,{n})' for n in batch)
 run([FF,'-v','error','-y','-i',R/current['file'],'-vf','select='+selection+',scale=384:216:flags=neighbor','-fps_mode','vfr',folder/'frame-%04d.png'])
 paths0=sorted(folder.glob('frame-*.png'));assert len(paths0)==len(batch);by_index.update(zip(batch,paths0))
cutpages=[]
for shot in P.SHOTS[1:]:
 n=P.bounds(shot)[0];indices=cut_indices[shot['id']];files=[(f'{f/30:.3f}s f{f}',by_index[f]) for f in indices]
 p=O/(shot['id']+'-cut.png');sheet(files,p,3);cutpages.append({'entering_shot':shot['id'],'frame':n,'file':p.relative_to(R).as_posix()})
lyricitems=[(lid+f' {n/30:.2f}s',by_index[n]) for lid,n in lyric_indices.items()]
sheet(lyricitems,O/'lyrics-check.png',4)
receipt={'all_pass':all(checks.values()),'checks':checks,'source_audio':{'path':str(source),'sha256':sha(source),**source_meter},'variants':variants,'encoded_video_timestamps':pts_report,'encoded_colour':summary,'contact_sheet':(O/'contact-sheet.png').relative_to(R).as_posix(),'contact_pages':pages,'cut_pages':cutpages,'lyrics_check':(O/'lyrics-check.png').relative_to(R).as_posix(),'scope':'Actual encoded full-film media and fixed-interval/cut/lyric visual evidence. Not artistic GATE-3 acceptance.','gate3_approved':False}
fresh(O/'media-qa.json',receipt);print(json.dumps({'all_pass':receipt['all_pass'],'failed':[k for k,v in checks.items() if not v],'encoded_colour':summary},ensure_ascii=False));assert receipt['all_pass']
