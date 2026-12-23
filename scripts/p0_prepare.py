"""P0 evidence preparation. Source project and user inputs are read-only."""
from pathlib import Path
import hashlib, json, difflib, shutil
from datetime import datetime, timezone

NEW = Path(__file__).resolve().parents[1]
OLD = NEW.with_name('泪桥_像素MV')
BASE = NEW.parent
OUT = NEW/'analysis'/'p0-old-audit'
def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def fresh(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(value)
def js(p, value): fresh(p,json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def inventory(root):
    return [{'path':p.relative_to(root).as_posix(),'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(root.rglob('*')) if p.is_file()]

if __name__ == '__main__':
    for rel in ['analysis/p0-old-audit','art','final','render','scripts','story','temp','docs']:
        (NEW/rel).mkdir(parents=True,exist_ok=True)
    baseline=inventory(OLD)
    js(OUT/'old-before.json',{'root':str(OLD),'created_utc':datetime.now(timezone.utc).isoformat(),'files':baseline,'count':len(baseline),'bytes':sum(x['size'] for x in baseline)})
    src=Path(r'C:\Users\Seven\Downloads\leiqiao-master-prompt-v3.md')
    alias=src.with_name('leiqiao-master-prompt-v3_1.md')
    with (NEW/'docs'/'leiqiao-master-prompt-v3.md').open('xb') as f:f.write(src.read_bytes())
    js(NEW/'docs'/'authority.json',{'source':str(src),'attachment_alias':str(alias),'sha256':sha(src),'alias_sha256':sha(alias),'identical':src.read_bytes()==alias.read_bytes(),'scope':'v3 supersedes all older creative requirements and approvals; no gates granted for remake.'})
    js(OUT/'inputs-before.json',{'files':[{'path':str(BASE/n),'size':(BASE/n).stat().st_size,'sha256':sha(BASE/n)} for n in ['song.mp3','cankao.mp4','lyrics_sheet.png']]})
    js(OUT/'preexisting-temp.json',{'note':'Preexisting files, provenance unverified. Preserved; not accepted as P1 evidence.','files':[{'path':p.relative_to(NEW).as_posix(),'size':p.stat().st_size} for p in sorted((NEW/'temp').rglob('*')) if p.is_file()]})
    patches=[]
    render=(OLD/'scripts/render_full_film.mjs').read_text('utf-8')
    adapted=render.replace("const root=path.dirname(path.dirname(fileURLToPath(import.meta.url)))",'const root='+json.dumps(str(OLD).replace('\\','/'),ensure_ascii=False)).replace("const folder=path.join(root,smoke?'review/full-'+revision:'renders/full-'+revision)","const folder=path.join("+json.dumps(str(OUT/'rerender').replace('\\','/'),ensure_ascii=False)+",(smoke?'smoke-':'render-')+revision)")
    assert adapted!=render and 'const root=path.dirname' not in adapted
    fresh(NEW/'scripts/p0_old_render.mjs',adapted)
    patches.extend(difflib.unified_diff(render.splitlines(True),adapted.splitlines(True),fromfile='old/render_full_film.mjs',tofile='new/p0_old_render.mjs'))
    qa=(OLD/'scripts/qa_full_film.py').read_text('utf-8')
    adapted=qa.replace('root=Path(__file__).resolve().parents[1];','root=Path('+repr(str(OLD))+');').replace("folder=root/'review'/('full-'+v)",'folder=Path('+repr(str(OUT/'fresh-qa'))+')')
    assert adapted!=qa and 'root=Path(__file__)' not in adapted
    fresh(NEW/'scripts/p0_old_qa.py',adapted)
    patches.extend(difflib.unified_diff(qa.splitlines(True),adapted.splitlines(True),fromfile='old/qa_full_film.py',tofile='new/p0_old_qa.py'))
    fresh(NEW/'scripts/prepare_complex_preview.py',(OLD/'scripts/prepare_complex_preview.py').read_text('utf-8'))
    fresh(OUT/'output-redirection.patch',''.join(patches))
    js(OUT/'adapter-provenance.json',{'purpose':'Run actual old renderer/checks with only input root and output folder redirected; no animation/QA logic edits.','sources':[{'path':str(OLD/'scripts'/n),'sha256':sha(OLD/'scripts'/n)} for n in ['render_full_film.mjs','qa_full_film.py','prepare_complex_preview.py']],'bytecode':'Runner sets PYTHONDONTWRITEBYTECODE=1; no source __pycache__ writes.'})
    print(json.dumps({'old_files':len(baseline),'old_bytes':sum(x['size'] for x in baseline),'output':str(OUT),'authority_match':sha(src)==sha(alias)},ensure_ascii=False))
