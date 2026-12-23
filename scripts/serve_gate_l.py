"""Loopback-only GATE-L review with byte ranges; text persisted only in lyrics.txt."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import json,re,argparse,threading,hashlib
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[1];A=R/'analysis';lock=threading.Lock()
def parsed():
 out={};key=None
 for line in (A/'lyrics.txt').read_text('utf-8').splitlines():
  if line.startswith('[') and line.endswith(']'):key=line[1:-1];out[key]=[]
  elif key and line and not line.startswith('#'):out[key].append(line.split('\t'))
 return out
def payload():
 s=parsed();text={x[0]:x[1] for x in s['LINES']};proposed={x[0]:x[2] for x in s.get('USER_PROPOSED_LINES',[]) if len(x)>2};checked={x[0]:x[1]=='1' for x in s.get('USER_PROPOSED_LINES',[]) if len(x)>2};d=json.loads((A/'word-timing.json').read_text('utf-8'))
 rows=[{'id':l['line_id'],'text':text[l['line_id']],'proposed':proposed.get(l['line_id']),'checked':checked.get(l['line_id'],False),'start':l['display_start'],'end':l['display_end'],'score_start':l['score_start'],'score_end':l['score_end'],'corrected':l['acoustic_corrections'],'words':[e for e in d['events'] if e['line_id']==l['line_id']]} for l in d['lines']]
 approved=(R/'docs/gate-l-approval-20261103.json').exists()
 return {'status':'approved_GATE-L' if approved else 'pending_GATE-L','approved':approved,'next_review':'http://127.0.0.1:8776/' if approved else None,'lines':rows,'questions':json.loads((A/'p2-review/questions.json').read_text('utf-8')),'notes':'\n'.join(x[0] for x in s.get('USER_REVIEW_NOTES',[]))}
class Handler(BaseHTTPRequestHandler):
 def send_json(self,value,status=200):
  b=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/data':self.send_json(payload());return
  if self.path=='/':p=A/'p2-review/index.html';mime='text/html; charset=utf-8'
  elif self.path=='/song':p=R.parent/'song.mp3';mime='audio/mpeg'
  else:self.send_error(404);return
  size=p.stat().st_size;start=0;end=size-1;status=200
  value=self.headers.get('Range')
  if value:
   m=re.fullmatch(r'bytes=(\d+)-(\d*)',value)
   if not m:self.send_error(416);return
   start=int(m[1]);end=min(int(m[2]) if m[2] else end,end)
   if start> end:self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
   status=206
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(end-start+1))
  if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  self.end_headers()
  try:
   with p.open('rb') as f:
    f.seek(start);left=end-start+1
    while left:
     data=f.read(min(left,256*1024))
     if not data:break
     self.wfile.write(data);left-=len(data)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
 def do_POST(self):
  if self.path!='/save':self.send_error(404);return
  if (R/'docs/gate-l-approval-20261103.json').exists():
   self.send_json({'error':'GATE-L已由你在对话确认，本页已转为只读。后续修改请在当前对话说明。'},409);return
  if self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'):
   self.send_json({'error':'来源不匹配'},403);return
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<32000:raise ValueError('内容大小不符')
   body=json.loads(self.rfile.read(length));rows=body['lines'];s=parsed();ids=[x[0] for x in s['LINES']]
   if [x['id'] for x in rows]!=ids:raise ValueError('行号不符')
   for x in rows:
    if not isinstance(x['text'],str) or not x['text'].strip() or len(x['text'])>50 or any(c in x['text'] for c in '\r\n\t'):raise ValueError('请按行编辑，单行不超过50字')
   notes=str(body.get('notes','')).replace('\r','').replace('\t',' ')
   with lock:
    p=A/'lyrics.txt';text=p.read_text('utf-8');text=text.split('\n[USER_PROPOSED_LINES]')[0]
    text+='\n[USER_PROPOSED_LINES]\n# line_id checked proposed_text; pending incorporation, not gate approval\n'+'\n'.join(f"{x['id']}\t{int(bool(x['checked']))}\t{x['text'].strip()}" for x in rows)+'\n\n[USER_REVIEW_NOTES]\n'+notes+'\n'
    temp=p.with_suffix('.write-temp');temp.write_text(text,'utf-8');temp.replace(p)
    result={'saved_utc':datetime.now(timezone.utc).isoformat(),'checked_lines':[x['id'] for x in rows if x['checked']],'changed_lines':[x['id'] for x,old in zip(rows,s['LINES']) if x['text']!=old[1]],'text_storage':'analysis/lyrics.txt USER_PROPOSED_LINES / USER_REVIEW_NOTES','lyrics_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'gate_approved':False};(A/'p2-review/user-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
   self.send_json({'ok':True,'checked':len(result['checked_lines'])})
  except Exception as e:self.send_json({'error':str(e)},400)
 def log_message(self,fmt,*args):print(fmt%args,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8775);args=ap.parse_args();print(f'GATE-L review http://127.0.0.1:{args.port}/',flush=True);ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
