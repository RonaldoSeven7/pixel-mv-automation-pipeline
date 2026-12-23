"""Read-only loopback P3 review. Only explicit project mounts and source song."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,unquote
import argparse,json,mimetypes,re
R=Path(__file__).resolve().parents[1];P=R/'art/p3-r1'
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  route=unquote(urlsplit(self.path).path)
  if route=='/':p=P/'review/index.html'
  elif route=='/data':p=R/'story/story-data.json'
  elif route=='/song':p=R.parent/'song.mp3'
  else:
   roots={'/art/':P,'/story/':R/'story','/assets/':R/'assets','/old/':R/'analysis/p0-old-audit/frames'}
   match=next(((prefix,root) for prefix,root in roots.items() if route.startswith(prefix)),None)
   if not match:self.send_error(404);return
   prefix,root=match;p=(root/route[len(prefix):]).resolve()
   if not p.is_relative_to(root.resolve()) or p.suffix.lower() not in {'.png','.jpg','.json','.md','.ttf','.txt'}:self.send_error(404);return
  if not p.is_file():self.send_error(404);return
  size=p.stat().st_size;start=0;end=size-1;status=200;value=self.headers.get('Range')
  if value:
   m=re.fullmatch(r'bytes=(\d+)-(\d*)',value)
   if not m:self.send_error(416);return
   start=int(m[1]);end=min(int(m[2]) if m[2] else end,end)
   if start>end:self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
   status=206
  mime=mimetypes.guess_type(str(p))[0] or 'application/octet-stream'
  if p.suffix=='.md':mime='text/plain'
  if mime.startswith('text/') or p.suffix=='.json':mime+='; charset=utf-8'
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(end-start+1));self.send_header('Accept-Ranges','bytes');self.send_header('X-Content-Type-Options','nosniff')
  if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  self.end_headers()
  try:
   with p.open('rb') as f:
    f.seek(start);remaining=end-start+1
    while remaining:
     b=f.read(min(262144,remaining))
     if not b:break
     self.wfile.write(b);remaining-=len(b)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
 def do_POST(self):self.send_error(405,'Read-only review')
 def log_message(self,fmt,*args):print(fmt%args,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8776);args=ap.parse_args();print(f'P3 GATE-1 http://127.0.0.1:{args.port}/',flush=True);ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
