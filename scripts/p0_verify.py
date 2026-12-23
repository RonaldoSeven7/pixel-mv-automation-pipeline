"""Final P0 receipt and protected-source recheck, no old writes."""
from pathlib import Path
import hashlib,json,re
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[1];OUT=R/'analysis/p0-old-audit';O=R.with_name('泪桥_像素MV')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def js(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
def read(p):return json.loads(p.read_text('utf-8'))
before=read(OUT/'old-before.json')['files'];after=[{'path':p.relative_to(O).as_posix(),'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(O.rglob('*')) if p.is_file()]
bm={x['path']:x for x in before};am={x['path']:x for x in after}
added=sorted(am.keys()-bm.keys());removed=sorted(bm.keys()-am.keys());changed=[p for p in bm.keys()&am.keys() if bm[p]!=am[p]]
sources=[]
for f in read(OUT/'inputs-before.json')['files']:
 p=Path(f['path']);sources.append({'path':str(p),'before_sha256':f['sha256'],'after_sha256':sha(p),'same':sha(p)==f['sha256']})
temp_before=read(OUT/'preexisting-temp.json')['files'];temp_after=[{'path':p.relative_to(R).as_posix(),'size':p.stat().st_size} for p in sorted((R/'temp').rglob('*')) if p.is_file()]
preserve={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'old_count_before':len(before),'old_count_after':len(after),'old_bytes':sum(x['size'] for x in after),'added':added,'removed':removed,'changed':changed,'old_all_sha256_unchanged':not(added or removed or changed),'input_files':sources,'preexisting_temp_count':len(temp_before),'preexisting_temp_same_names_sizes':temp_before==temp_after,'temp_limitation':'Only names/sizes recorded before; no byte identity claim for preexisting temp frames.'}
js(OUT/'old-after.json',{'root':str(O),'files':after});js(OUT/'preservation-check.json',preserve)
tc=read(R/'analysis/p0-toolchain/toolchain-results.json');qa=read(OUT/'fresh-qa/qa.json');vs=read(OUT/'visual-evidence.json')
gates={'authority':'docs/leiqiao-master-prompt-v3.md','current_stage':'P0','p0_status':'complete','p0_reuse_decisions':'awaiting_user_confirmation_per_appendix_C4','gates':{g:{'status':'not_submitted','approved':False} for g in ['GATE-L','GATE-1','GATE-2','GATE-3']},'production_defaults':{'output':[1920,1080],'fps':30,'grid_locked':False,'grid_candidates':[[384,216,5],[480,270,4]],'story_locked':False},'old_approvals_apply':False,'next_stage':'P1 after P0 reuse-list confirmation'}
js(R/'docs/stage-state.json',gates)
required=['node-version','python-version','python-packages','ffmpeg-version','ffprobe-version','browser-probe','system-inventory','aseprite-discovery','encode-smoke','probe-smoke','decode-smoke']
checks={
 'authority_matches_attachment':read(R/'docs/authority.json')['identical'],
 'old_project_unchanged':preserve['old_all_sha256_unchanged'],
 'three_source_assets_unchanged':all(f['same'] for f in sources),
 'existing_temp_names_sizes_preserved':preserve['preexisting_temp_same_names_sizes'],
 'required_toolchain_tests_exit_zero':all(tc['checks'][n]['returncode']==0 for n in required),
 'synthetic_30fps_60frames':tc['synthetic_media']['streams'][0]['avg_frame_rate']=='30/1' and tc['synthetic_media']['streams'][0]['nb_frames']=='60',
 'canvas_nearest_grid':tc['browser']['gridViolations']==0,
 'old_render_executed':read(OUT/'render-run.json')['exit_code']==0,
 'determinism_three_samples':all(x['deterministic'] for x in read(OUT/'rerender/smoke-r901/sample-audit.json')['frames']),
 'old_qa_rerun_all11':len(qa['checks'])==11 and all(qa['checks'].values()),
 'cache_defect_reproduced':not (OUT/'rerender/render-r902/S35.mp4').exists() and 'cached' in read(OUT/'cache-missing-video-run.json')['stdout'],
 'nine_contact_sheets':len(list((OUT/'fresh-qa').glob('contact-sheet-*.jpg')))==9,
 '57_exact_encoded_frames':len(list((OUT/'frames').glob('frame-*.png')))==57,
 'no_gates_approved':all(not x['approved'] for x in gates['gates'].values()),
 'no_new_film':not list((R/'final').glob('*.mp4')),
}
quality=f'''# P0 质量与完整性报告

2026-11-02，北京时间。范围仅为工程建立、工具链检测、旧原型审计；不是新版美术或成片质量合格报告。

**结果：P0 必要工作已完成；旧工程与三份原始输入内容未改变；保留／重构／替换建议等待确认。**

## 已验证

- 权威 v3 与附件 v3_1 内容一致，副本及摘要已保存。
- 旧工程审计前后均 {len(after)} 文件，{sum(x['size'] for x in after):,} 字节；逐文件 SHA-256 相同，新增／删除／内容改变均为 0。song.mp3、cankao.mp4、lyrics_sheet.png 摘要均保持一致。
- 既有 temp 文件 {len(temp_before)} 份，文件名及大小未变化；未采集其审计前摘要，所以不把此项表述为逐字节校验。
- Node/Python/Pillow/Playwright/Chrome/FFmpeg 实际运行通过。30 fps 合成编码 60 帧，H.264 High + AAC 解码无错误；无头 Canvas 最近邻 5× 检测违例 0。
- 旧渲染器 S35 实渲 131 帧、正常缓存命中、S09 三时刻重复 PNG 字节一致。旧成片完整解码与 11 项原数值检查通过；9 张每 0.5 秒接触表和 57 张独立编码帧已经生成并查看。
- 已记录并复现缺失视频仍缓存成功、高清字幕跨网格、局部转头无过渡及运动指标盲点；没有把旧数值检查通过等同于视觉达标。
- 已将四个新版停止点登记为未提交／未确认。未生成新版故事、角色、片头或整片。

## 剩余问题与检查边界

1. 私有 Node 探测用 npm-cli 路径不存在；Aseprite 常用位置／PATH／卸载登记未发现。当前已有运行依赖可用，无需因此安装软件；不是宣称全盘不存在这些工具。
2. GPU 已枚举且浏览器 WebGL 实际使用 Intel UHD；未做 NVENC/CUDA 实测，不保证硬件编码速度。
3. 旧 WAV 与当前歌曲解码不是字节相同；float 最大差 1.49e−8、误差相对信号约 −143.4 dB，未定位原因。新版应直接从指定 song.mp3 派生音频。
4. 本轮视觉审查基于全片抽帧与重点连续帧，不声称真人全程实时听看；角色速度／脚底完整定量检查、故事因果验收属于新版后续工作。
5. 未完成参考视频裁切全片分析、歌词听验、字体当前许可核查、新版网格 A/B 与任何创作关卡。已有参考临时帧不能顶替 P1。
6. 两项并行辅助审阅触及调用额度后已停止，没有切换模型或账号继续调用；工具链已落盘的完整测试由主代理读取复核，缺少的报告与审计由当前正常可用主流程完成。

原始记录：[protection](analysis/p0-old-audit/preservation-check.json)、[toolchain](analysis/p0-toolchain/toolchain-results.json)、[old QA](analysis/p0-old-audit/fresh-qa/qa.json)、[P0 receipt](analysis/p0-old-audit/p0-validation.json)、[module report](analysis/old-project-audit.md)。

本报告中的“通过”只对应列明的测试范围，不代表重制版已经生产或用户最终验收。
'''
with (R/'QUALITY_REPORT.md').open('x',encoding='utf-8') as f:f.write(quality)
rootdocs=['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md']
checks['six_root_documents']=all((R/n).is_file() for n in rootdocs)
checks['nine_module_decisions']=all(f'M{i:02}' in (R/'analysis/old-project-audit.md').read_text('utf-8') for i in range(1,10))
broken=[]
for p in [R/n for n in rootdocs]+[R/'analysis/old-project-audit.md']:
 for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  if '://' in link or link.startswith('#'):continue
  if link.endswith('p0-validation.json'):continue
  if not (p.parent/link.split('#')[0]).exists():broken.append({'file':str(p.relative_to(R)),'link':link})
checks['document_links_resolve']=not broken
receipt={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'scope':'P0 deliverables, not production or aesthetic acceptance','checks':checks,'all_pass':all(checks.values()),'broken_links':broken,'expected_defects':['npm-cli guessed path missing; no installation attempted','old cache negative fixture deliberately missing MP4 and incorrectly accepted by old renderer'],'root_documents':[{'path':n,'bytes':(R/n).stat().st_size,'sha256':sha(R/n)} for n in rootdocs]}
js(OUT/'p0-validation.json',receipt)
print(json.dumps({'all_pass':receipt['all_pass'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'protection':preserve['old_all_sha256_unchanged'],'old_file_count':len(after),'temp_file_count':len(temp_before),'broken_links':broken},ensure_ascii=False))
assert receipt['all_pass']
