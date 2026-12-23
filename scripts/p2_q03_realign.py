"""Read saved user text; realign only L07/L17 to their separate audio windows."""
from pathlib import Path
import json,hashlib,subprocess,re,os,time
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-review/q03-r2';O.mkdir(exist_ok=True)
os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['HF_HUB_OFFLINE']='1';os.environ['NUMBA_CACHE_DIR']=str(A/'p2-alignment/numba-cache')
def save(p,d):
 with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def parse(s):
 out={};key=None
 for l in s.splitlines():
  if l.startswith('[') and l.endswith(']'):key=l[1:-1];out[key]=[]
  elif key and l and not l.startswith('#'):out[key].append(l.split('\t'))
 return out
def main():
 import numpy as np
 from faster_whisper import WhisperModel
 from faster_whisper.tokenizer import Tokenizer
 from faster_whisper.audio import pad_or_trim
 before=(A/'lyrics.txt').read_bytes();d=parse(before.decode('utf-8'));canon={x[0]:x[1] for x in d['LINES']};user={x[0]:x[2] for x in d.get('USER_PROPOSED_LINES',[]) if len(x)>2}
 assert len(canon['L07'])==11 and len(user['L07'])==13
 save(O/'input-snapshot.json',{'lyrics_sha256':hashlib.sha256(before).hexdigest(),'user_review':json.loads((A/'p2-review/user-review.json').read_text('utf-8')),'canonical_L07_chars':11,'proposed_L07_chars':13,'canonical_L17_chars':len(canon['L17']),'text_storage':'lyrics.txt only','gate_approved':False})
 save(O/'before-word-timing.json',json.loads((A/'word-timing.json').read_text('utf-8')))
 ff=r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe';cmd=[ff,'-v','error','-i',str(R.parent/'song.mp3'),'-ar','16000','-ac','1','-f','f32le','-'];r=subprocess.run(cmd,capture_output=True,check=True);wav=np.frombuffer(r.stdout,dtype='<f4').copy()*10**(.95)
 model=WhisperModel(r'D:\codex\runtimes\models\faster-whisper-small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True);tokenizer=Tokenizer(model.hf_tokenizer,model.model.is_multilingual,task='transcribe',language='zh')
 windows={'L07':[45.94,54.22],'L17':[117.82,126.98]};rows=[];t=time.monotonic()
 for lid,(start,end) in windows.items():
  text=user['L07'] if lid=='L07' else canon[lid]
  features=model.feature_extractor(wav[round(start*16000):round(end*16000)]);nf=features.shape[-1];enc=model.encode(pad_or_trim(features));aligned=model.find_alignment(tokenizer,[tokenizer.encode(text)],enc,nf)[0];chars=[];index=0
  for w in aligned:
   ch=''.join(re.findall(r'[\u4e00-\u9fff]',w['word']))
   for j in range(len(ch)):
    chars.append({'line_id':lid,'char_index':index,'start':round(start+float(w['start'])+(float(w['end'])-float(w['start']))*j/len(ch),5),'end':round(start+float(w['start'])+(float(w['end'])-float(w['start']))*(j+1)/len(ch),5),'probability':float(w['probability']),'subdivided_word':len(ch)>1});index+=1
  assert index==len(text);row={'line_id':lid,'crop':[start,end],'characters':index,'chars':chars};rows.append(row);print(json.dumps(row),flush=True)
 save(O/'acoustic-candidates.json',{'method':'Fresh supplied-text attention/DTW alignment on two independent recordings; L07 uses saved user 13-char text. No L17 time transfer.','command':cmd,'analysis_gain_db':19,'lines':rows,'seconds':round(time.monotonic()-t,3),'approved':False,'limits':['Supplied-text alignment does not prove text correctness.','Adjacent onset/duration checks must reject collapsed intervals; confidence is not calibrated timing certainty.']})
 assert hashlib.sha256((A/'lyrics.txt').read_bytes()).hexdigest()==hashlib.sha256(before).hexdigest(),'Concurrent lyric edit; reconcile before incorporation'
if __name__=='__main__':main()
