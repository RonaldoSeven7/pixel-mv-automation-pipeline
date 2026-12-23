from pathlib import Path
import numpy as np
import subprocess,json
R=Path(__file__).resolve().parents[1];O=R.with_name('泪桥_像素MV');F=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
arr=[];commands=[]
for p in [R.parent/'song.mp3',O/'ASSETS/audio/song.wav']:
 c=[str(F/'ffmpeg.exe'),'-v','error','-i',str(p),'-map','0:a:0','-ar','44100','-ac','2','-f','f32le','-'];s=subprocess.run(c,capture_output=True,check=True);arr.append(np.frombuffer(s.stdout,dtype='<f4'));commands.append(c)
a,b=arr;delta=a.astype('float64')-b.astype('float64');gain=float(np.dot(a.astype('float64'),b)/np.dot(a.astype('float64'),a))
probe=subprocess.run([str(F/'ffprobe.exe'),'-v','error','-show_streams','-of','json',str(O/'ASSETS/audio/song.wav')],capture_output=True,check=True)
result={'commands':commands,'samples_each':len(a),'max_abs_difference_float':float(np.max(np.abs(delta))),'rms_difference_float':float(np.sqrt(np.mean(delta**2))),'rms_source_float':float(np.sqrt(np.mean(a.astype('float64')**2))),'relative_rms_db':float(20*np.log10(np.sqrt(np.mean(delta**2))/np.sqrt(np.mean(a.astype('float64')**2)))),'least_squares_gain':gain,'old_wav_streams':json.loads(probe.stdout)['streams'],'conclusion':'Not byte-identical when decoded to s16le. These measured differences must be reported; same duration/loudness alone does not establish sample identity. New master must originate directly from designated song.mp3.'}
with (R/'analysis/p0-old-audit/audio-difference.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in result.items() if k not in ['commands','old_wav_streams']},ensure_ascii=False))
