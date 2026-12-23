"""Force-align score text to audio with installed Whisper attention/DTW alignment.

Does not verify that supplied words were sung. Text is loaded only from lyrics.txt.
"""
from pathlib import Path
import os,json,re,time,subprocess
R=Path(__file__).resolve().parents[1];A=R/'analysis';O=A/'p2-alignment'
os.environ['HF_HUB_OFFLINE']='1';os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['NUMBA_CACHE_DIR']=str(O/'numba-cache')
def text_lines():
 text=(A/'lyrics.txt').read_text('utf-8').split('[LINES]')[1].split('[SCORE_EVENTS]')[0]
 return {l.split('\t')[0]:l.split('\t')[1] for l in text.splitlines() if l.startswith('L')}
def main():
 import numpy as np
 from faster_whisper import WhisperModel
 from faster_whisper.tokenizer import Tokenizer
 from faster_whisper.audio import pad_or_trim
 FF=r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe'
 cmd=[FF,'-v','error','-i',str(R.parent/'song.mp3'),'-ar','16000','-ac','1','-f','f32le','-']
 wav=np.frombuffer(subprocess.run(cmd,capture_output=True,check=True).stdout,dtype='<f4').copy();wav*=10**(19/20)
 model=WhisperModel(r'D:\codex\runtimes\models\faster-whisper-small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
 tokenizer=Tokenizer(model.hf_tokenizer,model.model.is_multilingual,task='transcribe',language='zh')
 summary=json.loads((O/'text-comparison.json').read_text('utf-8'))['line_summary'];lines=text_lines();rows=[];started=time.monotonic()
 for s in summary:
  lid=s['line_id'];start=max(0,s['first_asr_s']-.8);end=min(172.8,s['last_asr_s']+.8);audio=wav[round(start*16000):round(end*16000)]
  features=model.feature_extractor(audio);frames=features.shape[-1];encoder=model.encode(pad_or_trim(features));tokens=tokenizer.encode(lines[lid])
  align=model.find_alignment(tokenizer,[tokens],encoder,frames)[0];chars=[];idx=0
  for w in align:
   text=''.join(re.findall(r'[\u4e00-\u9fff]',w['word']));n=len(text)
   for j in range(n):
    chars.append({'line_id':lid,'char_index':idx,'start':round(start+float(w['start'])+(float(w['end'])-float(w['start']))*j/n,4),'end':round(start+float(w['start'])+(float(w['end'])-float(w['start']))*(j+1)/n,4),'probability':float(w['probability']),'subdivided_word':n>1});idx+=1
  row={'line_id':lid,'crop':[start,end],'expected_chars':len(lines[lid]),'aligned_chars':len(chars),'chars':chars,'zero_durations':sum(x['end']<=x['start'] for x in chars),'low_token_probability':sum(x['probability']<.3 for x in chars)};rows.append(row)
  print(json.dumps({k:v for k,v in row.items() if k not in ['chars']}),flush=True)
 result={'status':'unreviewed_acoustic_alignment','method':'faster-whisper 1.2.1 installed WhisperModel.find_alignment -> CTranslate2 attention alignment / DTW; supplied score text, line crops seeded from fresh ASR.','text_source':'analysis/lyrics.txt LINES','analysis_gain_db':19,'sample_rate':16000,'time_resolution_s':.02,'lines':rows,'seconds':round(time.monotonic()-started,3),'limits':['Alignment places supplied text; it cannot prove the supplied characters were sung.','Singing, accompaniment and long melisma can shift attention boundaries.','Multi-character word intervals are proportionally subdivided and flagged.','Zero-duration/low-probability and score-grid disagreements require GATE-L review.']}
 with (O/'acoustic-candidates.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
 print(json.dumps({'done':True,'seconds':result['seconds']}))
if __name__=='__main__':main()
