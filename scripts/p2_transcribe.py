"""Local singing ASR candidate; lyric text stays only in analysis/lyrics.txt."""
from pathlib import Path
import subprocess,os,json,time,re,dataclasses,hashlib
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-alignment';O.mkdir(exist_ok=True)
os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['NUMBA_CACHE_DIR']=str(O/'numba-cache');os.environ['TEMP']=os.environ['TMP']=r'D:\codex\cache\music-mv\temp'
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
FF=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe')
MODEL=Path(r'D:\codex\runtimes\models\faster-whisper-small')
def main():
 import numpy as np
 from faster_whisper import WhisperModel
 cmd=[str(FF),'-v','error','-i',str(R.parent/'song.mp3'),'-map','0:a:0','-ar','16000','-ac','1','-f','f32le','-']
 r=subprocess.run(cmd,capture_output=True,check=True);wav=np.frombuffer(r.stdout,dtype='<f4').copy();wav*=10**(19/20)
 if float(np.max(abs(wav)))>=1:raise ValueError('Analysis gain clips')
 start=time.monotonic();model=WhisperModel(str(MODEL),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=True)
 opts=dict(language='zh',task='transcribe',beam_size=5,word_timestamps=True,vad_filter=False,condition_on_previous_text=False,temperature=0,initial_prompt='普通话歌曲的演唱内容，简体中文。')
 segs,info=model.transcribe(wav[:round(172.8*16000)],**opts);raw=[];meta=[];chars=[]
 for s in segs:
  raw.append((s.id,s.start,s.end,s.text))
  words=[]
  for w in s.words or []:
   k=len(chars);chars.append(w.word);words.append({'raw_word_index':k,'start':w.start,'end':w.end,'probability':w.probability,'char_count':len(re.sub(r'[^\u4e00-\u9fff]','',w.word))})
  meta.append({'segment_id':s.id,'start':s.start,'end':s.end,'avg_logprob':s.avg_logprob,'no_speech_prob':s.no_speech_prob,'words':words})
  print(json.dumps({'segment':s.id,'start':s.start,'end':s.end,'words':len(words)},ensure_ascii=False),flush=True)
 # Persist text only in the user-approved locations. No raw lyric JSON/SRT elsewhere.
 path=A/'lyrics.txt';content=path.read_text('utf-8')
 if '[ASR_RAW_SEGMENTS]' in content:raise ValueError('ASR already recorded')
 content+='\n[ASR_RAW_SEGMENTS]\n# 未校对机器识别，与上文简谱正文分开；不直接作最终字幕。\n'
 content+='\n'.join(f'{i}\t{s:.3f}\t{e:.3f}\t{t}' for i,s,e,t in raw)+'\n'
 content+='\n[ASR_RAW_WORDS]\n# index start end probability text\n'
 wi=0
 for row in meta:
  for w in row['words']:
   content+=f"{wi}\t{w['start']:.3f}\t{w['end']:.3f}\t{w['probability']:.4f}\t{chars[wi]}\n";wi+=1
 path.write_text(content,'utf-8')
 result={'status':'unreviewed_singing_ASR_candidate','command':cmd,'model':str(MODEL),'model_sha256':hashlib.sha256((MODEL/'model.bin').read_bytes()).hexdigest(),'options':opts,'analysis_gain_db':19,'input_peak_after_gain':float(np.max(abs(wav))),'sample_rate':16000,'audio_analyzed_end_s':172.8,'text_storage':'analysis/lyrics.txt ASR_RAW sections only','segments':meta,'seconds':round(time.monotonic()-start,3),'limits':['Singing ASR is not forced alignment or human listening.','Words absent from recognition remain uncertain; model timestamps require score/onset cross-check.']}
 with (O/'asr-metadata.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
 print(json.dumps({'done':True,'segments':len(meta),'words':len(chars),'seconds':result['seconds']},ensure_ascii=False))
if __name__=='__main__':main()
