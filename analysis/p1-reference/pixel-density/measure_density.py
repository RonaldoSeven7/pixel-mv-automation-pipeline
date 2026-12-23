"""Estimate recorded pixel period; do not infer exact native canvas from a recording."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parent;SRC=OUT.parent/'full-frames'
# Scene-only, subtitle-free areas. Avoid UI half, screen-recording close/cursor overlays.
ROIS={1800:(300,400,1100,1140),3000:(200,500,1450,1110),4500:(20,450,1100,1140),6000:(30,350,2200,1140),7500:(300,500,1800,1130)}
rows=[]
for f,box in ROIS.items():
 with Image.open(SRC/f'crop-f{f:04d}.png') as im:ar=np.asarray(im.convert('RGB'),dtype=float);crop=ar[box[1]:box[3],box[0]:box[2]]
 axes={}
 for name,axis in [('x',1),('y',0)]:
  e=np.abs(np.diff(crop,axis=axis)).max(axis=2)
  # Threshold rejects most codec noise; no claim to reconstruct palette/asset pixels.
  profile=(e>20).sum(axis=0 if axis==1 else 1).astype(float);profile-=profile.mean()
  vals=[]
  for lag in range(2,37):
   a,b=profile[:-lag],profile[lag:];den=np.sqrt((a*a).sum()*(b*b).sum());corr=float((a*b).sum()/den) if den else 0
   vals.append({'lag_px':lag,'correlation':corr})
  peak=max([v for v in vals if 8<=v['lag_px']<=18],key=lambda a:a['correlation'])
  axes[name]={'peak_in_8_to_18_px':peak,'correlations':vals}
 rows.append({'frame':f,'time_s':f/30,'roi_xyxy':box,'axes':axes})
result={'method':'Threshold max RGB neighbor difference >20 in scene-only ROIs; sum strong edges by coordinate; zero-mean normalized autocorrelation. Search 8-18 px because v3 hypothesis is about 12 px, while full correlations 2-36 are retained. Independent corroboration is needed; this is not blind universal period discovery.','frames':rows,'hypothesis_check':{'recording_pixel_period':'Three sampled frames have 12 px x/y peaks; two later samples have 13 px peaks. Coarse appearance around 12-13 recording pixels is corroborated, not a uniform exact grid.','native_canvas':'2312/12=192.67 and 1294/12=107.83. This supports an about-192x108 coarse appearance only. Fractional recording scale, interpolation, and close-up asset scale prevent exact native-canvas proof.'},'head_measurements':[{'frame':3000,'time_s':100,'method':'Warm dark-brown fill mask inside manually selected head ROI x900:1350,y580:800: R-B>12,R-G>3,maxRGB<120. This measures fill extent, not complete head outline.','fill_bbox_xyxy':[996,602,1230,778],'fill_width_recording_px':234,'fill_width_at_12px_per_cell':19.5,'interpretation':'About 20 logical-looking cells across hair fill; full head silhouette is somewhat wider. Treat 20-22 cells as approximate visual scale, not a recovered sprite dimension.'}],'limits':['UI and subtitles use different apparent density; excluded from period estimate.','Camera scaling and recorded browser/display resizing may introduce different periods.','Screen recording has blur/compression and visible overlays; exact source palette/grid cannot be reconstructed.','Five representative frames are a sample, not proof of every frame.']}
with (OUT/'pixel-density.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps([{'frame':r['frame'],'peaks':{k:v['peak_in_8_to_18_px'] for k,v in r['axes'].items()}} for r in rows],ensure_ascii=False))
# Measurement evidence crop, original pixels, only labels outside crop.
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
im=Image.open(SRC/'crop-f3000.png').convert('RGB');box=(960,580,1260,820);detail=im.crop(box)
board=Image.new('RGB',(620,570),(24,28,34));d=ImageDraw.Draw(board)
board.paste(detail.resize((600,480),Image.Resampling.NEAREST),(10,50));d.text((10,10),'f3000 / 100.0s  人物头部局部 · 原录屏最近邻2×',font=font,fill='#e5d8a8');d.text((10,538),f'裁切区域 {box}；仅用于量测，不作新版素材',font=font,fill='#d5d9dd');board.save(OUT/'head-detail.png')
