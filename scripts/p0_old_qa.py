"""Measure every delivered frame and full original audio; retain warnings as evidence."""
from pathlib import Path
import argparse,json,subprocess,sys,os,math
import numpy as np
from prepare_complex_preview import measure_loudness
root=Path('D:\\桌面文件\\新建文件夹 (2)\\泪桥_像素MV');ap=argparse.ArgumentParser();ap.add_argument('--revision',required=True);args=ap.parse_args()
v=args.revision;movie=root/f'mv-{v}.mp4';folder=Path('D:\\桌面文件\\新建文件夹 (2)\\泪桥_像素MV_重制版\\analysis\\p0-old-audit\\fresh-qa');folder.mkdir(parents=True,exist_ok=True)
ffbin=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin');ff=ffbin/'ffmpeg.exe';probe=ffbin/'ffprobe.exe'
os.environ['PATH']=str(ffbin)+os.pathsep+os.environ['PATH'];os.environ['TEMP']=os.environ['TMP']=r'D:\codex\cache\music-mv\temp'
skill=Path(r'D:\codex\skills\codex\music-mv\scripts')
def run(c):return subprocess.run([str(x) for x in c],capture_output=True,check=True)
info=json.loads(run([probe,'-v','error','-show_streams','-show_format','-of','json',movie]).stdout)
vs=next(x for x in info['streams'] if x['codec_type']=='video');au=next(x for x in info['streams'] if x['codec_type']=='audio')
run([ff,'-v','error','-i',movie,'-f','null','-']);print('Full decode passed.',flush=True)
for c in [
 ['video_rhythm.py',movie,'--analysis',root/'analysis/song-analysis.json','-o',folder/'rhythm.json'],
 ['contact_sheet.py',movie,'--every','.5','--width','384','--cols','6','--per-sheet','48','-o',folder/'contact-sheet.jpg'],
 ['contact_sheet.py',movie,'--srt',root/'analysis/lyrics.srt','--width','480','--cols','4','-o',folder/'lyrics-check.jpg']]:
 r=run([sys.executable,'-X','utf8',skill/c[0],*c[1:]]);print(r.stdout.decode('utf-8','replace'),flush=True)
rh=json.loads((folder/'rhythm.json').read_text('utf-8'));duration=float(vs['duration']);still=[[s,min(e,duration)] for s,e in rh['still'] if s<duration and min(e,duration)-s>=1]
story=json.loads((root/'storyboard/shots-approved-v1.json').read_text('utf-8'));assembly=json.loads(Path(str(movie)+'.json').read_text('utf-8'));cues=story['approved_lyric_manifest']
timing=[];geometry=[];frames=[]
for chunk in assembly['chunks']:
 m=json.loads(Path(chunk['path']+'.json').read_text('utf-8'));frames.extend(m['frameAudit'])
for f in frames:
 expected=next((c['id'] for c in cues if c['start']<=f['time']<c['end']),None)
 if expected!=f['cueId']:timing.append(f['time'])
 for p in f['projected']:
  if p.get('intentionalCrop'):continue
  if p.get('faceTop',p['faceY']-10)<0 or p['faceY']>178 or p['handY']>184:geometry.append({'t':f['time'],'shot':f['shotId'],'id':p['id']})
source=measure_loudness(ff,root/'ASSETS/audio/song.wav');final=measure_loudness(ff,movie)
low_shots=[]
for s in story['shots']:
 overlap=sum(max(0,min(y,s['end'])-max(x,s['start'])) for x,y in still)
 if overlap:low_shots.append({'id':s['id'],'low_motion_seconds':round(overlap,3),'duration':s['end']-s['start']})
expected_cuts=[s['start'] for s in story['shots'][1:]]+[114.2]
unexpected=[x for x in rh['cuts'] if min(abs(x-b) for b in expected_cuts)>.22]
checks={'decode':True,'frame_count':int(vs['nb_frames'])==4936,'fps':vs['avg_frame_rate']=='24/1','resolution':(vs['width'],vs['height'])==(1920,1080),'audio_duration':abs(float(au['duration'])-205.662040816)<.002,'audio_original_level':abs(source['lufs']-final['lufs'])<=1,'no_black':not rh['black'],'subtitles':not timing,'faces_hands_safe':not geometry,'no_long_still':not still,'no_unexpected_hard_cuts':not unexpected}
result={'revision':v,'status':'passed_numeric_checks' if all(checks.values()) else 'needs_revision','checks':checks,'media':{'video_duration':duration,'audio_duration':float(au['duration']),'frames':int(vs['nb_frames']),'video_start':vs['start_time'],'audio_start':au['start_time']},'audio':{'source_lufs':source['lufs'],'final_lufs':final['lufs'],'source_peak':source['true_peak'],'final_peak':final['true_peak']},'long_still_actual':still,'low_motion_shots':low_shots,'unexpected_cuts':unexpected,'cuts':rh['cuts'],'black_frames':rh['black'],'subtitle_errors':timing,'geometry_errors':geometry,'limits':['Motion and contacts require visual inspection; numeric pass is not final user acceptance.','Automatic beat candidates are not a human-verified rhythm map.']}
(folder/'qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8');print(json.dumps({'status':result['status'],'failed':[k for k,v in checks.items() if not v],'low_motion_shots':low_shots,'geometry_errors':geometry[:8],'unexpected_cuts':unexpected},ensure_ascii=False),flush=True)
