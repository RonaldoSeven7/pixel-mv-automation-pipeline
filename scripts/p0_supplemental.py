"""Cache negative fixture and decoded source/audio identity; only new evidence writes."""
from pathlib import Path
import json, subprocess, hashlib
ROOT=Path(__file__).resolve().parents[1];OLD=ROOT.with_name('泪桥_像素MV');OUT=ROOT/'analysis/p0-old-audit'
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
def save(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
fixture=OUT/'rerender/render-r902';fixture.mkdir(exist_ok=False)
with (fixture/'S35.mp4.json').open('xb') as f:f.write((OUT/'rerender/render-r900/S35.mp4.json').read_bytes())
save(OUT/'cache-negative-fixture.json',{'purpose':'Deliberately create metadata-only cache in NEW audit folder; old source untouched.','file_present':(fixture/'S35.mp4').exists(),'metadata_present':(fixture/'S35.mp4.json').exists(),'expected_robust_behavior':'missing clip must be rejected or rerendered; cached success is a defect.'})
pcm=[]
for path in [ROOT.parent/'song.mp3',OLD/'ASSETS/audio/song.wav']:
    cmd=[str(FF/'ffmpeg.exe'),'-v','error','-i',str(path),'-map','0:a:0','-ar','44100','-ac','2','-f','s16le','-']
    r=subprocess.run(cmd,capture_output=True);r.check_returncode()
    pcm.append({'path':str(path),'command':cmd,'exit_code':r.returncode,'pcm_bytes':len(r.stdout),'pcm_frames':len(r.stdout)//4,'decoded_duration_s':len(r.stdout)/4/44100,'sha256_pcm_s16le':hashlib.sha256(r.stdout).hexdigest(),'stderr':r.stderr.decode('utf-8','replace')})
save(OUT/'audio-pcm-identity.json',{'same_decoded_s16le':pcm[0]['sha256_pcm_s16le']==pcm[1]['sha256_pcm_s16le'],'inputs':pcm,'limits':'Identity is at 44.1k stereo s16 decode, not comparison of AAC output; final AAC is lossy. This is input provenance, not lyric timing approval.'})
skill=Path(r'D:\codex\skills\codex\music-mv');git=subprocess.run(['git','-C',str(skill),'rev-parse','HEAD'],capture_output=True,text=True)
records=[]
for rel in ['SKILL.md','scripts/video_rhythm.py','scripts/contact_sheet.py','scripts/_common.py','scripts/analyze_song.py','scripts/finalize_audio.py']:
    p=skill/rel;records.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
save(OUT/'local-skill-provenance.json',{'local_root':str(skill),'git_revision':git.stdout.strip() if git.returncode==0 else None,'git_stderr':git.stderr,'used_in_this_P0':['scripts/video_rhythm.py','scripts/contact_sheet.py','scripts/_common.py'],'execution_result':'Actual fresh-qa outputs/logs establish these local scripts execute. This is not a claim that remote HEAD has been checked.','files':records})
print(json.dumps({'pcm_identity':pcm[0]['sha256_pcm_s16le']==pcm[1]['sha256_pcm_s16le'],'pcm_lengths':[x['decoded_duration_s'] for x in pcm],'fixture':str(fixture)},ensure_ascii=False))
