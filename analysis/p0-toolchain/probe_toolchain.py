"""P0 bounded local toolchain checks. All output stays beside this script."""
from pathlib import Path
import subprocess, json, os, sys, time, shutil, hashlib
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
NODE=Path(r'D:\codex\runtimes\codex-primary-runtime\dependencies\node\bin\node.exe')
FFBIN=Path(r'D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin')
ENV=os.environ.copy()
ENV['PYTHONDONTWRITEBYTECODE']='1'
ENV['TEMP']=ENV['TMP']=str(ROOT/'temp')
(ROOT/'temp').mkdir(exist_ok=True)
results={"started_at":datetime.now(timezone.utc).isoformat(),"scope":"P0 local toolchain only; no installs, no reference/story production", "checks":{}}

def run(name,args,timeout=90):
    started=time.monotonic()
    try:
        r=subprocess.run([str(x) for x in args],cwd=ROOT,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        stdout=r.stdout.decode('utf-8',errors='replace');stderr=r.stderr.decode('utf-8',errors='replace')
        result={"command":[str(x) for x in args],"returncode":r.returncode,"elapsed_seconds":round(time.monotonic()-started,3)}
    except Exception as e:
        result={"command":[str(x) for x in args],"returncode":None,"error":repr(e),"elapsed_seconds":round(time.monotonic()-started,3)};stdout='';stderr=repr(e)
    log=ROOT/(name+'.log')
    log.write_text('COMMAND JSON: '+json.dumps(result['command'],ensure_ascii=False)+'\nSTDOUT\n'+stdout+'\nSTDERR\n'+stderr,encoding='utf-8')
    result['log']=str(log);results['checks'][name]=result
    print(name,result['returncode'],flush=True)
    return stdout,stderr,result

run('node-version',[NODE,'--version'])
run('npm-version',[NODE,NODE.parent/'node_modules/npm/bin/npm-cli.js','--version'])
run('python-version',[sys.executable,'--version'])
run('python-packages',[sys.executable,'-B','-c',"import sys,json,importlib.metadata as m;from PIL import Image;import numpy,soundfile,librosa; im=Image.new('RGB',(4,4),(9,20,31));im.save('pillow-smoke.png');print(json.dumps({'executable':sys.executable,'packages':{n:m.version(n) for n in ['Pillow','numpy','soundfile','librosa','faster-whisper']},'pillow_roundtrip':Image.open('pillow-smoke.png').getpixel((0,0))== (9,20,31)},ensure_ascii=False))"])
run('ffmpeg-version',[FFBIN/'ffmpeg.exe','-version'])
run('ffprobe-version',[FFBIN/'ffprobe.exe','-version'])
run('ffmpeg-encoders',[FFBIN/'ffmpeg.exe','-hide_banner','-encoders'])
run('ffmpeg-hwaccels',[FFBIN/'ffmpeg.exe','-hide_banner','-hwaccels'])
run('browser-probe',[NODE,ROOT/'browser_probe.cjs'])
ps="[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); $r=[ordered]@{gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,AdapterRAM,VideoProcessor);disks=@(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID,Size,FreeSpace);commands=@(Get-Command node,python,ffmpeg,ffprobe,aseprite,aseprite.exe,npm,npx -ErrorAction SilentlyContinue | Select-Object Name,Source)}; $r | ConvertTo-Json -Depth 5"
stdout,_,_=run('system-inventory',['powershell.exe','-NoProfile','-Command',ps])
try:results['system']=json.loads(stdout.lstrip('\ufeff'))
except Exception as e:results['system_parse_error']=repr(e)
aseprite_ps="[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); $candidates=@('C:\\Program Files\\Aseprite\\Aseprite.exe','C:\\Program Files (x86)\\Aseprite\\Aseprite.exe','D:\\Aseprite\\Aseprite.exe','D:\\Program Files\\Aseprite\\Aseprite.exe','C:\\Program Files (x86)\\Steam\\steamapps\\common\\Aseprite\\Aseprite.exe','D:\\SteamLibrary\\steamapps\\common\\Aseprite\\Aseprite.exe');$keys=@('HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*','HKLM:\\Software\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*','HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*');[ordered]@{candidate_paths=@($candidates | ForEach-Object {[ordered]@{path=$_;exists=Test-Path -LiteralPath $_}});installed_matches=@(Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object {$_.DisplayName -match 'Aseprite|LibreSprite'} | Select-Object DisplayName,DisplayVersion,InstallLocation)} | ConvertTo-Json -Depth 5"
stdout,_,_=run('aseprite-discovery',['powershell.exe','-NoProfile','-Command',aseprite_ps])
try:results['aseprite']=json.loads(stdout.lstrip('\ufeff'))
except Exception as e:results['aseprite_parse_error']=repr(e)
video=ROOT/'synthetic-30fps-h264-aac.mp4'
if video.exists():raise SystemExit('Refusing to overwrite existing synthetic video')
run('encode-smoke',[FFBIN/'ffmpeg.exe','-hide_banner','-n','-f','lavfi','-i','testsrc2=size=640x360:rate=30:duration=2','-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=2','-c:v','libx264','-profile:v','high','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','44100','-ac','2','-movflags','+faststart',video])
stdout,_,_=run('probe-smoke',[FFBIN/'ffprobe.exe','-v','error','-show_streams','-show_format','-of','json',video])
try:results['synthetic_media']=json.loads(stdout)
except Exception as e:results['media_parse_error']=repr(e)
run('decode-smoke',[FFBIN/'ffmpeg.exe','-hide_banner','-v','error','-i',video,'-f','null','-'])
if video.exists():results['synthetic_sha256']=hashlib.sha256(video.read_bytes()).hexdigest()
if (ROOT/'browser-result.json').exists():results['browser']=json.loads((ROOT/'browser-result.json').read_text())
results['finished_at']=datetime.now(timezone.utc).isoformat()
(ROOT/'toolchain-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('saved',ROOT/'toolchain-results.json',flush=True)
