"""P2 music-only evidence. No lyric transcription and no source modification."""
from pathlib import Path
from datetime import datetime, timezone
import os,sys,json,subprocess,time,hashlib,re

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parents[2]/'song.mp3'
FFBIN=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
SKILL=Path(r'D:\codex\skills\codex\music-mv\scripts\analyze_song.py')
for p in [ROOT/'logs',ROOT/'temp',ROOT/'numba-cache']:p.mkdir(parents=True,exist_ok=True)
os.environ['PATH']=str(FFBIN)+os.pathsep+os.environ['PATH']
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['NUMBA_CACHE_DIR']=str(ROOT/'numba-cache')
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'temp')
def fresh(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def run(name,cmd):
    t=time.monotonic();r=subprocess.run([str(x) for x in cmd],capture_output=True,cwd=ROOT)
    d={'command':[str(x) for x in cmd],'exit_code':r.returncode,'seconds':round(time.monotonic()-t,3),'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
    fresh(ROOT/'logs'/(name+'.json'),d);r.check_returncode();return d

source_digest_before=digest(SOURCE);print('Music-only evidence: probe/decode/loudness/silence.',flush=True)
probe=run('probe',[FFBIN/'ffprobe.exe','-v','error','-show_streams','-show_format','-of','json',SOURCE]);fresh(ROOT/'probe.json',json.loads(probe['stdout']))
run('decode',[FFBIN/'ffmpeg.exe','-v','error','-xerror','-i',SOURCE,'-map','0:a:0','-f','null','-'])
meter=run('loudness',[FFBIN/'ffmpeg.exe','-hide_banner','-nostats','-i',SOURCE,'-map','0:a:0','-af','ebur128=peak=true','-f','null','-'])
tail=meter['stderr'][meter['stderr'].rfind('Summary:'):]
stats={}
for key,pat in [('integrated_lufs',r'I:\s+(-?[\d.]+) LUFS'),('lra_lu',r'LRA:\s+([\d.]+) LU'),('true_peak_dbtp',r'Peak:\s+(-?[\d.]+) dBFS')]:
    match=re.search(pat,tail);stats[key]=float(match[1]) if match else None
sil=run('silence',[FFBIN/'ffmpeg.exe','-hide_banner','-nostats','-i',SOURCE,'-map','0:a:0','-af','silencedetect=noise=-65dB:d=0.1','-f','null','-'])
stats['silence_threshold_dbfs']=-65;stats['minimum_silence_s']=.1
stats['silence_events']=[{'kind':m[1],'time_s':float(m[2])} for m in re.finditer(r'silence_(start|end):\s*([\d.]+)',sil['stderr'])]
fresh(ROOT/'media-metering.json',stats)
print('Running current local upstream music analysis.',flush=True)
run('upstream-auto',[sys.executable,'-B','-X','utf8',SKILL,SOURCE,'-o',ROOT/'upstream-auto.json'])
run('upstream-hint66',[sys.executable,'-B','-X','utf8',SKILL,SOURCE,'--tempo-hint','66','-o',ROOT/'upstream-hint66.json'])
print('Computing grid, spectra and key candidates.',flush=True)
import numpy as np
import librosa
from scipy.signal import find_peaks
from importlib.metadata import version
y,sr=librosa.load(str(SOURCE),sr=22050,mono=True,dtype=np.float32)
hop=256;nfft=2048
S=np.abs(librosa.stft(y,n_fft=nfft,hop_length=hop));power=S*S
freq=librosa.fft_frequencies(sr=sr,n_fft=nfft);times=librosa.frames_to_time(np.arange(S.shape[1]),sr=sr,hop_length=hop)
rms=librosa.feature.rms(S=S,frame_length=nfft,hop_length=hop)[0];rms_db=20*np.log10(np.maximum(rms,1e-12))
onset=librosa.onset.onset_strength(S=librosa.power_to_db(power,ref=np.max),sr=sr,hop_length=hop)
centroid=librosa.feature.spectral_centroid(S=S,sr=sr)[0];highfrac=(power[freq>=3000].sum(axis=0)/np.maximum(power.sum(axis=0),1e-20))
lowfrac=power[freq<180].sum(axis=0)/np.maximum(power.sum(axis=0),1e-20)
peak_idx,_=find_peaks(onset,distance=round(.3*sr/hop),prominence=.5)
up=json.loads((ROOT/'upstream-auto.json').read_text('utf-8'));hint=json.loads((ROOT/'upstream-hint66.json').read_text('utf-8'))
bt=np.array(up['beats']);beat_window=(bt>=10)&(bt<=190);i=np.arange(len(bt))[beat_window];fit=np.polyfit(i,bt[beat_window],1);res=bt[beat_window]-np.polyval(fit,i)
fast_interval=float(fit[0]);fast_bpm=60/fast_interval
anchor=5.30;slow=60/66;bar=slow*4
grid=[]
for j in range(55):
    t=anchor+j*bar
    if t<=len(y)/sr:grid.append({'bar':j+1,'time_s':round(t,6)})
phase=[]
for parity in [0,1]:
    sel=bt[parity::2];sel=sel[(sel>=10)&(sel<=190)]
    d=((sel-anchor+slow/2)%slow)-slow/2
    phase.append({'fast_beat_parity':parity,'median_signed_residual_s':float(np.median(d)),'median_absolute_residual_s':float(np.median(np.abs(d))),'p95_absolute_residual_s':float(np.percentile(abs(d),95)),'count':len(sel)})
onset_t=librosa.frames_to_time(peak_idx,sr=sr,hop_length=hop)
nearest_onset=[]
for b in grid:
    j=int(np.argmin(abs(onset_t-b['time_s'])));dt=float(onset_t[j]-b['time_s'])
    nearest_onset.append({**b,'nearest_onset_s':float(onset_t[j]),'offset_s':dt,'strength':float(onset[peak_idx[j]])})

# Chroma profile correlation gives candidates, not a proved musical key.
chroma=librosa.feature.chroma_stft(S=power,sr=sr,n_fft=nfft,hop_length=hop,tuning=None)
major=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]);minor=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def key_candidates(mask):
    profile=chroma[:,mask].mean(axis=1);scores=[]
    for k,n in enumerate(names):
        for mode,template in [('major',major),('minor',minor)]:scores.append({'key':n+' '+mode,'correlation':float(np.corrcoef(profile,np.roll(template,k))[0,1])})
    return sorted(scores,key=lambda x:-x['correlation'])[:6]
windows=[]
for a,b in [(10,38),(40,83),(83.5,99.85),(99.85,112.58),(112.58,158.04),(158.04,172.59),(172.59,187.13),(187.13,201.66)]:
    mask=(times>=a)&(times<b);windows.append({'start_s':a,'end_s':b,'median_rms_dbfs':float(np.median(rms_db[mask])),'mean_spectral_centroid_hz':float(np.mean(centroid[mask])),'mean_high_power_fraction_3khz':float(np.mean(highfrac[mask])),'key_candidates':key_candidates(mask)})
active=(times>=10)&(times<=185)
rms_stats={'window_s':[10,185],'p05_dbfs':float(np.percentile(rms_db[active],5)),'median_dbfs':float(np.median(rms_db[active])),'p95_dbfs':float(np.percentile(rms_db[active],95)),'full_min_dbfs':float(np.min(rms_db[active])),'full_max_dbfs':float(np.max(rms_db[active])),'limits':'RMS measured in ~93ms centered windows; short phonetic/transient dips differ from slow envelope.'}

def averages(a,b):
    mask=(times>=a)&(times<b)
    return {'rms_dbfs_median':float(np.median(rms_db[mask])),'spectral_centroid_hz_mean':float(np.mean(centroid[mask])),'high_power_fraction_mean':float(np.mean(highfrac[mask])),'low_power_fraction_mean':float(np.mean(lowfrac[mask])),'onset_strength_mean':float(np.mean(onset[mask]))}
boundaries=[]
for label,t in [('bar27',anchor+26*bar),('bar30beat3',anchor+29*bar+2*slow),('bar43',anchor+42*bar),('bar47',anchor+46*bar),('bar51',anchor+50*bar)]:
    before=averages(t-1,t-.05);after=averages(t+.05,t+1)
    search=(times>=t-.5)&(times<=t+.5)
    # Largest local spectral-flux peak is evidence of a nearby attack, not vocal entry.
    ks=np.flatnonzero(search);mx=ks[np.argmax(onset[ks])]
    boundaries.append({'label':label,'predicted_time_s':t,'before':before,'after':after,'strongest_local_onset_s':float(times[mx]),'onset_offset_s':float(times[mx]-t)})
envelope=[]
for t in np.arange(0,len(y)/sr,.25):
    mask=(times>=t)&(times<t+.25)
    if np.any(mask):envelope.append({'time_s':round(float(t),3),'rms_dbfs_median':round(float(np.median(rms_db[mask])),4),'spectral_centroid_hz_mean':round(float(centroid[mask].mean()),3),'high_power_fraction_mean':round(float(highfrac[mask].mean()),6),'low_power_fraction_mean':round(float(lowfrac[mask].mean()),6),'onset_mean':round(float(onset[mask].mean()),5)})
fresh(ROOT/'music-envelopes.json',{'sample_interval_s':.25,'method':{'sr':sr,'hop':hop,'n_fft':nfft,'source_gain_db':0},'samples':envelope})
data={'scope':'Fresh P2 music-only measurements, no lyrics or story.','client_date':'2026-11-03','source':str(SOURCE),'source_sha256_before':source_digest_before,'source_sha256_after':digest(SOURCE),'packages':{p:version(p) for p in ['numpy','librosa','soundfile','scipy']},'duration_decoded_s':len(y)/sr,'metering':stats,'upstream_auto_tempo_bpm':up['bpm'],'upstream_hint66_tempo_bpm':hint['bpm'],'beat_fit':{'window_s':[10,190],'candidate_fast_bpm':fast_bpm,'half_time_bpm':fast_bpm/2,'fast_interval_s':fast_interval,'intercept_s':float(fit[1]),'residual_median_abs_s':float(np.median(abs(res))),'residual_p95_abs_s':float(np.percentile(abs(res),95))},'score_grid':{'anchor_s':anchor,'bpm_hypothesis':66,'meter_from_score':'4/4','beat_interval_s':slow,'bar_duration_s':bar,'phase_against_fast_tracker':phase,'bar_nearest_onsets':nearest_onset},'rms_active_stats':rms_stats,'key_candidates_global':key_candidates((times>=8)&(times<=187)),'section_windows':windows,'score_boundary_evidence':boundaries,'strong_onset_peaks':[{'time_s':float(times[k]),'strength':float(onset[k])} for k in peak_idx],'limits':['No listener verification, vocal isolation or lyric analysis performed.','4/4 is score annotation; automatic low-frequency downbeat inference is not meter proof.','Beat-fit residuals compare a tracker with a grid, not independent musical truth.','Section labels and boundaries are hypotheses supplied for score comparison, not classifications from loudness.','Chroma correlations are key candidates; cover arrangement may differ from score key.']}
fresh(ROOT/'music-verification.json',data)
print(json.dumps({'done':True,'auto_bpm':up['bpm'],'hint66_bpm':hint['bpm'],'fit_fast_bpm':fast_bpm,'half_time_bpm':fast_bpm/2,'loudness':stats,'key_candidates':data['key_candidates_global'],'phase':phase},ensure_ascii=False),flush=True)
