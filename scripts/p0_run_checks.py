"""Repeatable bounded old-project checks; no source modifications."""
from pathlib import Path
import subprocess, os, sys, json, time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis/p0-old-audit'
NODE=r'D:\codex\runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
jobs={
 'render':[NODE,str(ROOT/'scripts/p0_old_render.mjs'),'--revision','r900','--from','35','--to','35'],
 'cache':[NODE,str(ROOT/'scripts/p0_old_render.mjs'),'--revision','r900','--from','35','--to','35'],
 'cache-missing-video':[NODE,str(ROOT/'scripts/p0_old_render.mjs'),'--revision','r902','--from','35','--to','35'],
 'smoke':[NODE,str(ROOT/'scripts/p0_old_render.mjs'),'--revision','r901','--mode','smoke','--from','9','--to','9'],
 'qa':[sys.executable,'-B','-X','utf8',str(ROOT/'scripts/p0_old_qa.py'),'--revision','r2'],
}
name=sys.argv[1];cmd=jobs[name]
env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONIOENCODING']='utf-8'
env['TEMP']=env['TMP']=r'D:\codex\cache\music-mv\temp'
t=time.monotonic()
r=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,encoding='utf-8',errors='replace')
data={'task':name,'command':cmd,'cwd':str(ROOT),'exit_code':r.returncode,'seconds':round(time.monotonic()-t,3),'stdout':r.stdout,'stderr':r.stderr}
with (OUT/(name+'-run.json')).open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
print(json.dumps(data,ensure_ascii=False))
sys.exit(r.returncode)
