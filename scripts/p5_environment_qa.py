"""Measure native scene layers and three spatially bounded motions per scene."""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image
import p5_engine as P
R=P.R
regions={
 'front':[(43,62,320,68),(43,174,322,195),(15,101,44,129)],
 'studio':[(276,33,355,120),(23,42,42,84),(334,133,384,193)],
 'darkroom':[(185,114,258,124),(45,37,54,49),(112,46,124,51)],
 'shelter':[(4,58,50,161),(6,178,302,195),(0,102,384,113)],
 'stairwell':[(13,48,80,140),(0,157,62,208),(110,95,122,124)],
 'riverside':[(77,87,285,139),(290,113,347,122),(328,160,384,210)],
 'bridge':[(67,110,292,127),(120,74,233,83),(302,65,384,99)],
 'roof':[(3,139,75,195),(103,111,285,121),(290,64,300,74)]}
rows=[]
for scene,boxes in regions.items():
 ims=[P.background(scene,f).im for f in [0,3,4,10,12,18,36,54,72]];tests=[]
 for name,box in zip(P.ENV[scene],boxes):
  hashes={hashlib.sha256(im.crop(box).tobytes()).hexdigest() for im in ims};tests.append({'process':name,'region':box,'distinct_actual_crops':len(hashes),'changes_observed':len(hashes)>1})
 merged=Image.new('RGBA',(384,216),(0,0,0,0));layers=[]
 for name in ['far','interaction','foreground']:
  p=R/'assets/scenes/p5-r1'/scene/(name+'.png');im=Image.open(p);rgba=im.convert('RGBA');a=np.asarray(rgba);layers.append({'layer':name,'indexed':im.mode=='P','binary_alpha':set(np.unique(a[:,:,3]))<={0,255},'opaque_pixels':int((a[:,:,3]>0).sum())});merged.alpha_composite(rgba)
 rows.append({'scene':scene,'motions':tests,'layers':layers,'layers_recompose_native_scene_exactly':merged.convert('RGB').tobytes()==ims[0].tobytes()})
checks={'eight_scenes_actual':len(rows)==8,'each_has_three_measured_environment_motions':all(len(r['motions'])==3 and all(t['changes_observed'] for t in r['motions']) for r in rows),'24_nonempty_indexed_binary_layers':sum(len(r['layers']) for r in rows)==24 and all(x['indexed'] and x['binary_alpha'] and x['opaque_pixels']>0 for r in rows for x in r['layers']),'all_scene_layers_recompose_exactly':all(r['layers_recompose_native_scene_exactly'] for r in rows)}
out=R/'analysis/p5-review/environment.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'all_pass':all(checks.values()),'checks':checks,'scope':'Runtime background and original scene-layer rasters, not an artistic depth/readability verdict','scenes':rows},ensure_ascii=False,indent=2),'utf-8');print(json.dumps({'all_pass':all(checks.values()),'failed':[k for k,v in checks.items() if not v],'motion_distincts':{r['scene']:[x['distinct_actual_crops'] for x in r['motions']] for r in rows}},ensure_ascii=False))
