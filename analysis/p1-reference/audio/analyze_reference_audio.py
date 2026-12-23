"""P1 reference-only audio timing candidates; never transcribe or edit source."""
from pathlib import Path
import os,sys,json,subprocess,hashlib,time,importlib.metadata
from datetime import datetime,timezone
R=Path(__file__).resolve().parent
R.mkdir(parents=True,exist_ok=True)
os.environ['NUMBA_CACHE_DIR']=str(R/'numba-cache')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['TEMP']=os.environ['TMP']=str(R/'temp')
(R/'temp').mkdir(exist_ok=True)
import numpy as np
import librosa,soundfile as sf
from scipy.signal import find_peaks
SOURCE=Path(r'D:\桌面文件\新建文件夹 (2)\cankao.mp4')
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
logs=[]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def run(cmd):
 t=time.monotonic();p=subprocess.run([str(x) for x in cmd],capture_output=True)
 logs.append({'command':[str(x) for x in cmd],'returncode':p.returncode,'seconds':round(time.monotonic()-t,3),'stderr':p.stderr.decode('utf-8','replace')})
 p.check_returncode();return p.stdout
def save(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
t0=time.monotonic();initial=digest(SOURCE)
info=json.loads(run([FF/'ffprobe.exe','-v','error','-show_streams','-show_format','-of','json',SOURCE]))
wav=R/'reference-analysis-mono-22050.wav'
run([FF/'ffmpeg.exe','-v','error','-n','-i',SOURCE,'-map','0:a:0','-vn','-ac','1','-ar','22050','-c:a','pcm_f32le',wav])
y,sr=sf.read(wav,dtype='float32');hop=512
onset=librosa.onset.onset_strength(y=y,sr=sr,hop_length=hop,aggregate=np.mean)
tempo,frames=librosa.beat.beat_track(onset_envelope=onset,sr=sr,hop_length=hop,start_bpm=120,tightness=100,trim=True)
beats=librosa.frames_to_time(frames,sr=sr,hop_length=hop)
intervals=np.diff(beats)
tempos=[]
for a in np.arange(0,len(y)/sr,30):
 b=min(a+30,len(y)/sr);i=int(a*sr/hop);j=int(b*sr/hop)
 if j-i<128:continue
 z=librosa.feature.tempo(onset_envelope=onset[i:j],sr=sr,hop_length=hop,start_bpm=120,aggregate=np.mean)
 tempos.append({'start_s':float(a),'end_s':round(float(b),6),'tempo_bpm':float(np.asarray(z).ravel()[0])})
# Independent envelope autocorrelation candidates are not ground-truth beat labels.
centered=onset.astype('float64')-float(np.mean(onset));acf=librosa.autocorrelate(centered,max_size=int(sr/hop*60/35)+2)
acf=acf/(len(centered)-np.arange(len(acf)));acf=acf/(acf[0] or 1)
lo=int(sr/hop*60/210);hi=min(len(acf)-1,int(sr/hop*60/40))
peaks,_=find_peaks(acf[lo:hi+1]);peaks=peaks+lo
candidates=[{'bpm':float(60*sr/(hop*k)),'lag_frames':int(k),'correlation':float(acf[k])} for k in sorted(peaks,key=lambda k:acf[k],reverse=True)[:8]]
threshold=float(np.percentile(onset,90));pk,props=find_peaks(onset,height=threshold,distance=max(1,int(.35*sr/hop)),prominence=float(np.std(onset))*.5)
strong=[{'time_s':round(float(k*hop/sr),6),'strength':float(onset[k]),'prominence':float(v)} for k,v in zip(pk,props['prominences'])]
rms=librosa.feature.rms(y=y,frame_length=2048,hop_length=hop)[0]
env=[]
for a in np.arange(0,len(y)/sr,.25):
 i=int(a*sr/hop);j=min(len(rms),max(i+1,int((a+.25)*sr/hop)));value=float(np.mean(rms[i:j]**2)**.5)
 env.append({'time_s':round(float(a),3),'rms_dbfs':round(float(20*np.log10(max(value,1e-10))),3),'onset_mean':round(float(np.mean(onset[i:min(j,len(onset))])),5)})
result={'created_utc':datetime.now(timezone.utc).isoformat(),'scope':'P1 cankao.mp4 music rhythm candidates only; NOT song.mp3 analysis, lyric alignment or new film beat map.',
 'source':str(SOURCE),'source_sha256_before':initial,'source_sha256_after':digest(SOURCE),
 'source_audio_stream':next(s for s in info['streams'] if s['codec_type']=='audio'),
 'derived_audio':{'path':str(wav),'sample_rate':sr,'channels':1,'samples':len(y),'duration_s':len(y)/sr,'purpose':'temporary mono analysis derivative, never for final soundtrack'},
 'method':{'python':sys.version,'packages':{n:importlib.metadata.version(n) for n in ['librosa','numpy','soundfile','scipy']},'onset':'librosa.onset.onset_strength mean aggregation','hop_length':hop,'time_resolution_s':hop/sr,'beat_track':{'start_bpm':120,'tightness':100,'trim':True},'acf':'mean-centered onset, lag-dependent normalization; local peaks 40-210 BPM'},
 'beat_track':{'tempo_bpm':float(np.asarray(tempo).ravel()[0]),'beats_count':len(beats),'beats_s':[round(float(t),6) for t in beats],'median_interval_s':float(np.median(intervals)),'interval_cv':float(np.std(intervals)/np.mean(intervals)),'interval_p10_p90_s':[float(x) for x in np.percentile(intervals,[10,90])]},
 'autocorrelation_tempo_candidates':candidates,'tempo_windows_30s':tempos,'strong_transients_90th_percentile':strong,'rms_onset_250ms':env,
 'limits':['Automatic beat tracker labels pulse candidates, not a listener-verified musical meter or downbeat.','BPM may be half or double the perceived pulse; tempo-window variation may reflect octave choice or sparse accents.','Video transition duration, not just one detected frame, matters for sync judgments.','The reference track differs from song.mp3; do not copy its beat times into the remake.','No ASR, lyric transcription or song.mp3 processing was performed.'],'elapsed_seconds':round(time.monotonic()-t0,3)}
save(R/'reference-audio-rhythm.json',result);save(R/'audio-commands.json',logs)
print(json.dumps({'tempo':result['beat_track']['tempo_bpm'],'beats':len(beats),'duration_s':len(y)/sr,'interval_cv':result['beat_track']['interval_cv'],'tempo_candidates':candidates[:5],'windows':tempos,'strong_transients':len(strong),'source_unchanged':initial==result['source_sha256_after'],'seconds':result['elapsed_seconds']},ensure_ascii=False))
