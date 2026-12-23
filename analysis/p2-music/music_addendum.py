"""Supplement slow time-domain RMS and boundary evidence; no lyrics."""
from pathlib import Path
import json,hashlib,os
_cache_root=Path(__file__).resolve().parent
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['NUMBA_CACHE_DIR']=str(_cache_root/'numba-cache')
os.environ['TEMP']=os.environ['TMP']=str(_cache_root/'temp')
import numpy as np
import librosa
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent;P=R.parents[2]/'song.mp3'
y,sr=librosa.load(str(P),sr=22050,mono=True,dtype=np.float32)
d=json.loads((R/'music-verification.json').read_text('utf-8'))
env=json.loads((R/'music-envelopes.json').read_text('utf-8'))['samples']
series=[]
for t in np.arange(0,len(y)/sr,.25):
 a=max(0,int((t-.5)*sr));b=min(len(y),int((t+.5)*sr));z=y[a:b].astype('float64');v=20*np.log10(max(np.sqrt(np.mean(z*z)),1e-12));series.append({'time_s':round(float(t),3),'time_domain_rms_1s_dbfs':float(v)})
v=np.array([x['time_domain_rms_1s_dbfs'] for x in series if 10<=x['time_s']<=185]);stats={'window':'Centered 1s, step0.25s, mono22.05kHz, no gain','active_interval_s':[10,185],'p05_dbfs':float(np.percentile(v,5)),'median_dbfs':float(np.median(v)),'p95_dbfs':float(np.percentile(v,95)),'min_dbfs':float(v.min()),'max_dbfs':float(v.max())}
nfft=2048;hop=256;S=np.abs(librosa.stft(y,n_fft=nfft,hop_length=hop))**2;freq=librosa.fft_frequencies(sr=sr,n_fft=nfft);t=librosa.frames_to_time(np.arange(S.shape[1]),sr=sr,hop_length=hop)
hi=S[freq>=3000].sum(axis=0);kernel=np.ones(round(.25*sr/hop));kernel/=len(kernel);hi=np.convolve(hi,kernel,'same');mask=(t>=10)&(t<=185);ii=np.flatnonzero(mask)[np.argmax(hi[mask])]
bound=[]
for anchor in [1.67,5.30]:
 for label,b,beat in [('bar27',27,1),('bar30beat3',30,3),('bar43',43,1),('bar51',51,1)]:
  tt=anchor+(b-1)*240/66+(beat-1)*60/66
  vals={}
  for side,a,z in [('before',tt-1,tt-.05),('after',tt+.05,tt+1)]:
   selected=[r for r in env if a<=r['time_s']<z]
   vals[side]={k:float(np.mean([r[k] for r in selected])) for k in ['rms_dbfs_median','spectral_centroid_hz_mean','high_power_fraction_mean']}
  bound.append({'anchor_s':anchor,'label':label,'time_s':tt,**vals})
baseline=json.loads((R.parent/'p0-old-audit/inputs-before.json').read_text('utf-8'))['files'];before=next(x['sha256'] for x in baseline if Path(x['path']).name=='song.mp3');now=hashlib.sha256(P.read_bytes()).hexdigest()
result={'time_domain_rms_1s_stats':stats,'series':series,'high_band_peak':{'range_hz':[3000,sr/2],'smoothing_s':.25,'active_interval_s':[10,185],'peak_time_s':float(t[ii]),'definition':'sum squared Hann STFT magnitudes, units relative; not perceptual loudness'},'anchor_comparison':bound,'source_integrity':{'protected_baseline_sha256':before,'current_sha256':now,'same':before==now},'caution':['Initial music-verification RMS is Hann-windowed STFT-derived ~93ms RMS and should not be compared directly with 1s time-domain RMS.','1.67 versus5.30 anchors differ by about one bar, so beat phase agreement alone cannot decide bar numbering; vocal/score-boundary evidence is needed.','Spectral differences can corroborate arrangement changes but cannot alone prove vocal absence.']}
with (R/'music-addendum.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
# One preexisting source digest variable in the first script was transiently reused by a
# spectral window. Make its preserved baseline provenance explicit, while code is fixed.
d['source_sha256_before']=before;d['source_sha256_before_provenance']='P0 protected-input snapshot; P2 current digest separately verified equal. Initial script reused a transient variable; fixed for future runs.'
with (R/'music-verification.json').open('w',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
font=lambda n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
im=Image.new('RGB',(1600,1100),'#f7f5ef');draw=ImageDraw.Draw(im);ink='#253642';draw.text((70,25),'P2 歌曲实测包络与简谱时间网格',font=font(30),fill=ink)
draw.text((70,72),'音乐分析候选；不包含歌词，不代替逐字听音校对。',font=font(20),fill=ink)
cuts=[(99.845,'27'),(112.573,'30.3'),(158.027,'43'),(172.573,'47'),(187.118,'51')]
def chart(top,title,values,lo,high,color):
 left,right=120,1530;bottom=top+210;draw.text((70,top-40),title,font=font(23),fill=ink)
 for v in np.linspace(lo,high,5):
  yy=bottom-(v-lo)/(high-lo)*210;draw.line((left,yy,right,yy),fill='#d6dad7');draw.text((45,yy-9),f'{v:.0f}',font=font(16),fill=ink)
 pts=[(left+x/205.662*(right-left),bottom-(max(lo,min(high,v))-lo)/(high-lo)*210) for x,v in values];draw.line(pts,fill=color,width=3)
 for x,label in cuts:
  xx=left+x/205.662*(right-left);draw.line((xx,top,xx,bottom),fill='#b3aea1');draw.text((xx-12,top+5),label,font=font(16),fill=ink)
 for x in [0,30,60,90,120,150,180,205.662]:draw.text((left+x/205.662*(right-left)-20,bottom+8),f'{x:.0f}s',font=font(16),fill=ink)
chart(165,'时域RMS（1秒窗，原电平，dBFS）',[(x['time_s'],x['time_domain_rms_1s_dbfs']) for x in series],-70,-25,'#477b94')
chart(495,'频谱重心（Hz）',[(x['time_s'],x['spectral_centroid_hz_mean']) for x in env],0,6000,'#549080')
chart(825,'3kHz以上功率占比（%）',[(x['time_s'],100*x['high_power_fraction_mean']) for x in env],0,35,'#a77749')
im.save(R/'music-profile.png')
print(json.dumps({'rms1s':stats,'high_band_peak_s':float(t[ii]),'source_same':before==now},ensure_ascii=False))
