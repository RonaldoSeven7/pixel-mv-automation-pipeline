// Resumable per-shot renderer. Only approved full-film scope, always a new revision.
import fs from 'node:fs/promises';import path from 'node:path';import crypto from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';import {createRequire} from 'node:module';import {spawn} from 'node:child_process';import {once} from 'node:events';
const root="D:/桌面文件/新建文件夹 (2)/泪桥_像素MV",require=createRequire(import.meta.url);
const {chromium}=require('D:/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.js');
const args=Object.fromEntries(process.argv.slice(2).reduce((a,x,i,v)=>{if(x.startsWith('--'))a.push([x.slice(2),v[i+1]]);return a;},[]));
const revision=args.revision;if(!/^r\d+$/.test(revision||''))throw Error('Require --revision rN');
const smoke=args.mode==='smoke',fps=24,story=JSON.parse(await fs.readFile(path.join(root,'storyboard/shots-approved-v1.json'),'utf8'));
await fs.access(path.join(root,'reports/complex-preview-approval-v1.json'));
const folder=path.join("D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版/analysis/p0-old-audit/rerender",(smoke?'smoke-':'render-')+revision);await fs.mkdir(folder,{recursive:true});
const sources=['characters/full-v1/character.js','characters/preview-v1/character.js','scenes/full-v1/master.js','scenes/full-v1/staging.js','scenes/full-v1/bus-approved.js','scenes/full-v1/shots-act1.js','scenes/full-v1/shots-act2.js','scenes/full-v1/shots-act3.js','scenes/full-v1/data.js','scenes/storyboard-v1/outdoors.js','scenes/storyboard-v1/interiors.js'];
const sourceHash=crypto.createHash('sha256');for(const src of sources)sourceHash.update(await fs.readFile(path.join(root,src)));const hash=sourceHash.digest('hex');
const ffmpeg='D:/codex/runtimes/media-tools/gyan-essentials-60f467265b1e/ffmpeg-9.0.2-essentials_build/bin/ffmpeg.exe';
const browser=await chromium.launch({headless:true,executablePath:'C:/Users/Seven/AppData/Local/Google/Chrome/Application/chrome.exe'});
try{
const p=await browser.newPage({viewport:{width:1920,height:1080}}),errors=[];p.on('pageerror',e=>errors.push(String(e)));
await p.goto(pathToFileURL(path.join(root,'scenes/full-v1/scene.html')).href);await p.waitForFunction(()=>window.sceneReady===true,{timeout:30000});
const audit=[];
for(const shot of story.shots){
 if(args.skip&&args.skip.split(',').map(Number).includes(Number(shot.id.slice(1))))continue;
 if(args.from&&Number(shot.id.slice(1))<Number(args.from)||args.to&&Number(shot.id.slice(1))>Number(args.to))continue;
 const first=Math.ceil(shot.start*fps-1e-7),end=Math.ceil(shot.end*fps-1e-7),file=path.join(folder,shot.id+'.mp4');
 if(smoke){for(const [j,u]of[.12,.5,.88].entries()){const t=shot.start+(shot.end-shot.start)*u;const r=await p.evaluate(t=>({image:renderAt(t),audit:frameAudit}),t);const same=r.image===await p.evaluate(t=>renderAt(t),t);if(!same)throw Error('Nondeterministic '+shot.id);const dest=path.join(folder,shot.id+'-'+j+'.png');await fs.writeFile(dest,Buffer.from(r.image.split(',')[1],'base64'),{flag:'wx'});audit.push({...r.audit,deterministic:same,file:dest});}console.log(JSON.stringify({smoke:shot.id}));continue;}
 let previous=null;try{previous=JSON.parse(await fs.readFile(file+'.json','utf8'));}catch(e){if(e.code!=='ENOENT')throw e;}
 if(previous){if(previous.sourceHash!==hash||previous.frames!==end-first)throw Error('Source changed: choose new revision');console.log(JSON.stringify({cached:shot.id}));continue;}
 const partial=file.replace('.mp4','.partial.mp4');for(const f of[file,partial]){try{await fs.access(f);throw Error('Unverified output exists '+f);}catch(e){if(e.code!=='ENOENT')throw e;}}
 const proc=spawn(ffmpeg,['-v','error','-n','-f','image2pipe','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',partial],{windowsHide:true,stdio:['pipe','ignore','pipe']});
 let stderr='';proc.stderr.on('data',d=>stderr+=d);const finished=new Promise((yes,no)=>{proc.once('error',no);proc.once('close',code=>code===0?yes():no(Error(stderr)));});
 let frameAudit=[];
 for(let i=first;i<end;i++){const t=i/fps,r=await p.evaluate(t=>({image:renderAt(t),audit:frameAudit}),t);frameAudit.push(r.audit);if(!proc.stdin.write(Buffer.from(r.image.split(',')[1],'base64')))await once(proc.stdin,'drain');}
 proc.stdin.end();await finished;if(errors.length)throw Error(errors.join('\n'));await fs.rename(partial,file);
 const report={shotId:shot.id,sourceHash:hash,firstFrame:first,endFrameExclusive:end,frames:end-first,fps,audio:false,frameAudit};await fs.writeFile(file+'.json',JSON.stringify(report)+'\n',{flag:'wx'});
 console.log(JSON.stringify({rendered:shot.id,frames:end-first,endTime:end/fps}));
}
if(smoke)await fs.writeFile(path.join(folder,'sample-audit.json'),JSON.stringify({sourceHash:hash,errors,frames:audit},null,2)+'\n',{flag:'wx'});
if(errors.length)throw Error(errors.join('\n'));console.log(JSON.stringify({finished:true,smoke,folder,sourceHash:hash}));
}finally{await browser.close();}
