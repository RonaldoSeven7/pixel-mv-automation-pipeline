"""Loopback P4 review, bounded media mounts, read-only, no gate mutations."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import unquote,urlsplit
import json,re,mimetypes,argparse
R=Path(__file__).resolve().parents[1]
def data():
 def read(p):return json.loads(p.read_text('utf-8')) if p.exists() else None
 return {'stage':'P4','gate':'GATE-2','approved':bool(read(R/'docs/stage-state.json')['gates']['GATE-2']['approved']),'storyboard':read(R/'art/p4-r1/storyboard-current.json'),'shots':read(R/'story/p4-r1/shots.json'),'sample':read(R/'render/p4-r1/sample-current.json'),'opening':read(R/'render/p4-r1/opening-current.json'),'actions':read(R/'analysis/p4-character/manifest.json'),'quality':read(R/'analysis/p4-final/validation.json')}
class Handler(BaseHTTPRequestHandler):
 def do_POST(self):self.send_error(405,'Read-only review')
 def do_GET(self):
  route=unquote(urlsplit(self.path).path)
  if route=='/data':
   b=json.dumps(data(),ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b);return
  if route=='/':p=R/'art/p4-r1/review/index.html'
  else:
   roots={'/art/':R/'art/p4-r1','/render/':R/'render/p4-r1','/actions/':R/'assets/animation','/story/':R/'story/p4-r1','/p3/':R/'art/p3-r1'}
   pair=next(((k,v) for k,v in roots.items() if route.startswith(k)),None)
   if pair is None:self.send_error(404);return
   prefix,root=pair;p=(root/route[len(prefix):]).resolve()
   if not p.is_relative_to(root.resolve()) or p.suffix.lower() not in {'.png','.mp4','.json','.md'}:self.send_error(404);return
  if not p.is_file():self.send_error(404);return
  size=p.stat().st_size;start=0;end=size-1;status=200
  if value:=self.headers.get('Range'):
   m=re.fullmatch(r'bytes=(\d+)-(\d*)',value)
   if not m:self.send_error(416);return
   start=int(m[1]);end=min(int(m[2]) if m[2] else end,end)
   if start>end:self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
   status=206
  mime=mimetypes.guess_type(str(p))[0] or 'application/octet-stream'
  if p.suffix=='.md':mime='text/plain; charset=utf-8'
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(end-start+1));self.send_header('X-Content-Type-Options','nosniff')
  if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  self.end_headers()
  try:
   with p.open('rb') as f:
    f.seek(start);remaining=end-start+1
    while remaining:
     b=f.read(min(remaining,262144))
     if not b:break
     self.wfile.write(b);remaining-=len(b)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
 def log_message(self,fmt,*args):print(fmt%args,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8777);a=ap.parse_args();ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
