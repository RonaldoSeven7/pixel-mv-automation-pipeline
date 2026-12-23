"""Local read-only full first-cut review. Approval only comes from the chat."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import unquote,urlsplit
import argparse,json,mimetypes,re
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8')) if p.is_file() else None
def data():
 index=read(R/'analysis/p5-review/current.json') or {}
 return {'stage':'P5','gate':'GATE-3','approved':bool(read(R/'docs/stage-state.json')['gates']['GATE-3']['approved']),'movie':read(R/'render/p5-r1/current.json'),'story':read(R/'story/p5-r1/shots.json'),'quality':read(R/'analysis/p5-review/validation.json'),'media':read(R/index['media']) if index.get('media') else None,'motion':read(R/'analysis/p5-review/motion.json'),'review':read(R/'analysis/p5-review/review-manifest.json')}
class Handler(BaseHTTPRequestHandler):
 def do_POST(self):self.send_error(405,'Read-only review')
 def do_GET(self):
  path=unquote(urlsplit(self.path).path)
  if path=='/data':
   body=json.dumps(data(),ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
  if path=='/':target=R/'art/p5-r1/review/index.html'
  else:
   roots={'/render/':R/'render/p5-r1','/review/':R/'analysis/p5-review','/story/':R/'story/p5-r1'};pair=next(((k,v) for k,v in roots.items() if path.startswith(k)),None)
   if pair is None:self.send_error(404);return
   prefix,root=pair;target=(root/path[len(prefix):]).resolve()
   if not target.is_relative_to(root.resolve()) or target.suffix.lower() not in {'.mp4','.png','.json','.md','.srt'}:self.send_error(404);return
  if not target.is_file():self.send_error(404);return
  length=target.stat().st_size;start=0;end=length-1;status=200
  if value:=self.headers.get('Range'):
   m=re.fullmatch(r'bytes=(\d+)-(\d*)',value)
   if not m:self.send_error(416);return
   start=int(m[1]);end=min(end,int(m[2]) if m[2] else end)
   if start>end:self.send_response(416);self.send_header('Content-Range',f'bytes */{length}');self.end_headers();return
   status=206
  mime=mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
  if target.suffix=='.md':mime='text/plain; charset=utf-8'
  if target.suffix=='.srt':mime='application/x-subrip; charset=utf-8'
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Accept-Ranges','bytes');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(end-start+1))
  if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{length}')
  self.end_headers()
  try:
   with target.open('rb') as f:
    f.seek(start);remaining=end-start+1
    while remaining:
     chunk=f.read(min(262144,remaining))
     if not chunk:break
     self.wfile.write(chunk);remaining-=len(chunk)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
 def log_message(self,fmt,*args):print(fmt%args,flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--port',type=int,default=8778);p=a.parse_args();ThreadingHTTPServer(('127.0.0.1',p.port),Handler).serve_forever()
