"""P3 handoff and GATE-1 submission. No gate approval or media mutations."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];D=R/'docs';H=D/'history/p2-q03-r2';H.mkdir(parents=True,exist_ok=True)
if json.loads((D/'stage-state.json').read_text('utf-8'))['gates']['GATE-1']['approved']:raise RuntimeError('GATE-1 already approved; do not reset it with P3 submission documentation')
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['PROJECT_STATUS.md','HANDOFF.md','ART_DIRECTION.md','QUALITY_REPORT.md','README.md','CHANGELOG.md']
for name in names:
 p=H/name
 if not p.exists():shutil.copyfile(R/name,p)
oldchangelog=(H/'CHANGELOG.md').read_text('utf-8')
docs={
'PROJECT_STATUS.md':'''# 《泪桥》重制版：项目状态

更新：2026-11-04，北京时间。**P3创意与静态设计已提交，当前停在GATE-1等待用户验收。** P0／P1完成，GATE-L已由用户明确确认。P4尚未开始。

唯一权威为[总提示词v3](docs/leiqiao-master-prompt-v3.md)，旧版角色、机场、双向暗恋及固定两地结尾要求均不约束本版。当前推荐案是新的创作提案，不是已批准故事。

## 当前交付

- 审核页：http://127.0.0.1:8776/ 。已确认的歌词历史页8775转为只读。
- 四个不同故事方向，每个八项评分与理由，推荐新增方向D《最后一张合照》；其他三个保存在story/archive/。评分为导演判断。
- 完整故事、12个动作因果节点、28镜概览与逐镜连续性，覆盖0–205.662041秒。两遍重复段改变视角与行动；桥上第一次独自、第二次共同入镜。
- 两名原创主角三向与每人八种静态表情／姿态，另有独立近景。苔绿工作夹克／赭金外套、青灰裙及发带为辨识锚点。
- 原生384×216与480×270同场景A/B；推荐384×216 ×5，待本关确认后锁定。
- 八个场景研究、高潮／结尾状态、独立水痕旧合照、按十个音乐段落排列的色彩剧本。
- 两套手绘片头与署名，在明／暗／暖／冷四背景共八种测试；三种字幕变体×四背景共十二种。
- 字体四候选官方许可已逐一核查；采用Cubic11原始TTF、12／24逻辑像素，保留OFL副本。没有安装系统字体或新依赖。

静态图清单共80项，包含原生图和整数放大配对；这不等于80个镜头，也不代表已经动画化。源码、资产来源、校验与局限见HANDOFF、ART_DIRECTION及QUALITY_REPORT。

## 确认状态

- GATE-L：**已通过**。用户原话及源摘要在docs/gate-l-approval-20261103.json。25行／239字全部已核对，文字与时间数值未改；算法短间隔历史标记保留，用户已明确确认全部无问题。
- GATE-1：**已提交、未批准**。待验收故事D、两主角／384网格美术、标题A、三变体字幕样式板。
- GATE-2／GATE-3：未提交、未批准。

## 后续

只有用户确认GATE-1后，才进入P4正式逐镜关键帧与接触表、角色动作测试条、15–30秒代表性动画、独立片头预览。动作自然度、步滑、摄影节奏、照片内外时间识别仍须实际动画验证。全片暖／冷／偏亮占比留待真实全片帧测量；当前不以静态样图宣告达成。

原始媒体与旧工程保持只读；当前只保留8775／8776本机服务，没有分析或渲染后台任务。P2根文档快照保留在docs/history/p2-q03-r2/。
''',
'HANDOFF.md':'''# 重制版接力说明 · P3 GATE-1

2026-11-04，北京时间。读取顺序：docs/leiqiao-master-prompt-v3.md → PROJECT_STATUS.md → 本文 → ART_DIRECTION.md → story/story-data.json → QUALITY_REPORT.md。

## 实际状态

GATE-L已由用户明确通过，凭据docs/gate-l-approval-20261103.json。P3已经做成可审核的故事／静态美术包，停在GATE-1；**不要自动继续P4或把旧版批准当新版批准**。审核页http://127.0.0.1:8776/，只读；8775保留歌词校对历史并拒绝写入。

新工程：D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版。旧工程及同级song.mp3／cankao.mp4／lyrics_sheet.png只读。唯一视觉参考是cankao；没有取其中人物／场景作为生产素材。

## 创意决策（待用户验收）

推荐D《最后一张合照》：两人曾经营照相馆，长期忽视留下空位和水痕；男主从试图修好照片走向承认缺席，女主从等待走向主动发出共同入镜的邀请。两人先共同做完一件事，结尾在屋顶晾出新照，保留旧水痕。此结局按v3自由设计，尚未获用户故事批准。

S01现在；S02–S13男主回忆；S14水滴匹配回现在；S16–S17女主补充不同过去动作；S18后连续现在；S26为明确稍后。回忆用乳白纸边＋克制琥珀偏色，禁止靠解释字卡交代。无字幕可读点目前是设计说明，不是已经完成真人理解测试。

三个照片ID：旧合照左侧水痕始终固定，后来装在修好的旧框中；最后一卷湿印件为镜中共同工作的另一张照片；桥上新合照没有水痕。S20后旧框／旧照留店，高潮桥上只有相机与三脚架；屋顶旧框在桌上，新照上晾绳。P3审核发现并修正了沿用generic hold姿态造成的道具冲突，见analysis/p3-gate-audit/。

## 代码与资产

- scripts/p3_art.py：原生整数像素绘制、固定种子、共享角色绘制接口person(q,x,foot,who,view,pose)、独立近景、场景／标题／字幕板／色彩剧本。静态方案，不是生产动画引擎。左右侧向在透明层镜像，不用亚像素旋转。特写另行绘制。
- assets/characters/：三向与八姿态透明PNG；assets/props/：相机、独立旧照近景；assets/titles/：手绘标题A/B；assets/palettes/master-96.json：96色主色板。来源见assets/LICENSES.md及assets/p3-source-manifest.json。
- art/p3-r1/：80张静态产物（含配对输出），manifest.json记录图像尺寸／色数／摘要。keyframes/含第一次桥、高潮桥、屋顶结尾；props/含叙事关键旧照；colour-script-timed.png与JSON绑定十个真实音乐段落。
- story/story-data.json为P3故事单一结构数据，28镜已连续覆盖全歌。六份人读文档与archive保留方向比较和连续性。P4正式细化前按用户反馈修改，不能直接以这28镜概览声称正式分镜已全部验收。
- 字幕依P2已批准文字／时间读取；正文仍只在analysis/lyrics.txt／lyrics.srt。当前源文件摘要在GATE-L凭据中。不要重跑旧P2初稿生成器／保存往返测试覆盖真实用户内容。

## 本机运行

Python：D:/codex/runtimes/python-envs/music-mv/Scripts/python.exe，使用-B -X utf8。
Node：D:/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node.exe。
Playwright模块：D:/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright。
Chrome：C:/Users/Seven/AppData/Local/Google/Chrome/Application/chrome.exe。
FFmpeg：D:/codex/runtimes/media-tools/gyan-essentials-60f467265b1e/ffmpeg-9.0.2-essentials_build/bin/。

审核服务：scripts/serve_gate1.py --port 8776；歌词历史服务scripts/serve_gate_l.py --port 8775。启动前检查端口，已有服务则复用；Windows后台启动必须WindowStyle Hidden。服务只监听127.0.0.1；审核页无提交／批准写接口。原曲只经固定/song路由提供Range，禁止任意目录访问。

修订静态图可运行p3_art.py，但先建新批次或保留已提交版本，避免覆盖当前GATE-1证据；脚本会更新本批次manifest，**不要在审核截图／验证之后原样重跑**。P3-browser检查脚本p3_browser_qa.mjs输出创建式证据，不应无理由重复。最终当前复核analysis/p3-gate-audit/final-validation.json。字体附加覆盖见art/p3-r1/review/font-additional-check.json。

依赖仍在D盘；本轮只下载2.77MB官方Cubic字体并保存原许可，没有新增软件／系统修改。CUDA／NVENC未实测；当前P3不依赖GPU。历史工具链审计在analysis/p0-toolchain；P0/P1/P2原文档快照在docs/history/p2-q03-r2，不能把其中等待GATE-L当当前状态。

## 尚未验证的实现

角色8帧走路、4–6帧待机、3–4帧转身、6帧坐起与30fps动作预览在P4；同理脚底滑动、头发滞后、剪辑逐帧连贯性、相机规则步进尚未实现。场景三层／三种动态目前是设计计划，未拆成全部可动生产层。音频尚未导出正式增益版；+19dB只在浏览器试听，不变原曲。P5再做全片与响度复测。
''',
'ART_DIRECTION.md':'''# 美术方向 · P3推荐方案，待GATE-1

更新：2026-11-04。权威v3；GATE-L已通过。本文件记录可供审核的原创静态系统，不把尚未动画化的设计当成成片成果。

## 核心视觉

主题是“为彼此留出真实的位置”。纸边、水痕、取景的空位和真实的手部接触形成共同母题。空间来自有生活痕迹的照相馆及其周边；主调在湿冷、铜光、暖室、烈日和金色夕照之间变化。没有月亮、深蓝满天星、聊天首尾、共用耳机或参考片角色。

## 网格与绘制

同场景A/B分别原生绘制384×216／480×270，再5×／4×最近邻放大。推荐384×216，当前只作为送审制作基准；GATE-1采用后锁定。总输出1920×1080、30fps；人物／场景／道具／字体／标题落在同一逻辑网格，无亚像素旋转、连续分数缩放或模糊渐变。原生角色约49逻辑像素；独立特写重新绘制，非小精灵放大。

## 角色

男主：短棕发、苔绿工作夹克、米色内衫、墨色长裤。女主：深棕短发、赭金外套、青灰裙、青绿发带。三向与各八静态姿态已绘：平静、微笑、倾听、低落、惊讶、伸手、持物、拭泪。侧面与背面保留轮廓锚点；姿态只证明静态表达方向，不代表动作过渡自然度已经通过。

## 调色板与光线

assets/palettes/master-96.json包含16个共享材料／角色色和八组各10色的场景光色，共96色。多数当前场景实际26色，暗房23色；比建议16–24略多，原因是需要共享肤色、服装、纸张及黄铜相机，再给空间独立明暗阶。所有静态图色值属于该主色板；不引入alpha过渡色。P4动态中仍需逐帧检查。

十段色彩剧本绑定当前歌曲0–205.662秒，见art/p3-r1/colour-script-timed.png与JSON。回忆使用乳白纸边与克制琥珀锚点；现在不加纸边。第一副歌为独自烈日、第二副歌为共同入画；结尾金色屋顶标记明确稍后。暖≥30%、冷≤55%、V>0.45偏亮≥30%是全片待测目标，不能从色卡／静态样图推算为已达标。

## 空间

八场景：照相馆店外、店内、暗房、雨后候车廊、楼梯、河堤台阶、烈日桥、屋顶。各场景设计至少三层和三种合理动态，详见story-data.json；当前图为合成的静态研究，生产分层与动作在P4展开。窗框／前景植物／纸张、人物活动区、远景街屋／河岸用遮挡与明度组织，不靠换背景色算新场景。

## 关键道具与连续性

旧合照为独立近景，两名人物服装锚点明确，左侧固定水痕。修框／装裱不洗掉水痕。最后一卷的湿印件与旧照是不同物件；第二副歌的新合照没有水痕。高潮桥上旧照已经留店；尾奏旧框单独放屋顶桌上，新照片夹上晾绳。晾绳已按人物可触及高度设计。

## 字体与字幕

采用官方Cubic11原始TTF（内部版本1.451），不改字形。正常／回忆12逻辑像素、副歌24；两者原生二值mask，不用11／16字号的抗锯齿字形。常见12px汉字advance13px。字色为暖纸白／浅金／灰青，1逻辑像素深描边＋1像素偏移阴影，不用纯白纯黑。

三变体：主歌在下方安全区，纸角小装饰与逐字金色；副歌24px分两行（每行最多7字）在上方，避开桥上脸与手；回忆12px左下有纸角标。最多三种版位、单行≤14字、最多两行。已在明／暗／暖／冷四背景画12组合；标题A/B与署名另在同四背景画8组合。字色按当前场景材料色共享，正式镜头仍要做遮挡／对比逐帧验证。

文字从已批准TXT读取，候选样式图不把完整文本复制进JSON／文档。逐字高亮按P2确认时间；进出场计划用逻辑像素步进／抖色，无词段不铺正常歌词。当前字幕图是静态样式，不是动画验收。

## 片头、片尾

推荐标题A“显影中的桥”，手写泪／桥字骨架与桥栏、水痕母题；B“相框的空位”用取景角标构图。只署泪桥、深情版、演唱杜宣达。A左标题、右水盘与右上铜／琥珀光。1.4秒附近声音进入、5.30秒标题主体成形、8.936秒前转第一段；不延长原曲。P4另做片头动画预览。

片尾187.12秒后在稍后屋顶晾片，201.666秒后留出余韵。人物共同收好物件；末帧应保留结束感，P4/P5以调色板内色阶／抖色随原声结束，不突然切黑。

## 下一关验证

GATE-1确认的是本套静态故事／人物／标题／字幕方向。P4须检验真实动作、表情过渡、低速规则步进、手与道具锚点、照片内外时间识别、完整正式分镜。若真人无字幕看不懂回忆与现在，优先简化时间结构，不补解释字卡。
''',
'QUALITY_REPORT.md':'''# 质量与完整性报告 · P3

2026-11-04，北京时间。范围：GATE-L批准登记、P3故事与静态美术提交、审核页与源保护。GATE-1尚未获用户确认。

## 已完成的实际检查

- 读取用户最后保存内容，25行全勾选、无额外待合入改字；GATE-L确认凭据记录TXT／SRT与时间数值摘要。批准状态转为true，但文字和时间数值未改。
- 四方向各八项评分／理由、12动作节点、8场景、28镜连续覆盖205.662041秒，五类景别、不逐句机械切镜；每镜有可读行动、连续性、段落／Lid／转场／风险。
- 当前P3产物80张静态图，含原生／整数放大配对，不作为80个独立镜头统计。全图在96色主色板内；普通输出5×、480备选4×最近邻块。角色三向和八姿态、标题2×4、字幕3×4均有实际图。
- 浏览器19项检查通过：四方向、32评分、12节点、28镜、8场景、所有图片、12字幕切换、8标题切换、大图打开关闭、原曲片段播放及Range206、手机不溢出、无脚本错误、目录越界拒绝、审核页拒绝写入。8775已确认内容只读，保存返回409；测试未写用户记录。
- 字体原文件Git blob和SHA可核对；当前239歌词字加署名109独特字符缺字0，12px二值mask。四候选官方许可记录于assets/LICENSES.md；附加设计标签覆盖另存font-additional-check.json。
- 独立视觉审阅查看实际图并发现两处物件冲突：高潮误持留店旧照、屋顶把旧照误当新印件。已改高潮空手／仅相机脚架，屋顶新照无水痕、旧框单独留桌，并重生成色彩剧本。独立水痕合照近景已补强关系识别。

最终结构、像素、批准源保护与旧883文件摘要复核见analysis/p3-gate-audit/final-validation.json；网页证据art/p3-r1/review/browser-qa.json；初稿独立审阅与主流程修正后复查记录analysis/p3-gate-audit/final-visual-review.md。子任务较早结构快照的摘要可能早于水痕方位统一，当前以最终汇总摘要为准。

## 本阶段的实际边界

动画、动作循环、步滑、运镜／环境连续性、全片音画／歌词同步、编码／响度正式复测均未在P3完成。无字幕可读点与环境三种动态是设计与计划，不声称已经做过真人盲看或动态验收。图像技术合格也不等于用户艺术验收。

全片暖／冷／偏亮比例是未来实测目标；静态场景有实际26色／暗房23色，与16–24建议范围的差异已在ART_DIRECTION说明。三类照片必须在P4镜头里继续验证，避免只靠文档区分；当前专用关键图已按账本绘制。

音频未制作正式新轨，+19dB仅浏览器试听。只新增约2.77MB官方字体原文件与许可副本，没有系统字体安装或新依赖。原始媒体和旧工程均不改。P0/P1/P2完整检查证据仍保留，根文档历史在docs/history/p2-q03-r2/。
''',
'README.md':'''# 《泪桥（深情版）》原创像素MV重制版

**当前：P3创意与静态设计完成，停在GATE-1等待验收。** GATE-L已由用户确认。项目以docs/leiqiao-master-prompt-v3.md为唯一权威；旧版角色与故事审批不沿用。

打开[本机GATE-1审核页](http://127.0.0.1:8776/)，查看四个故事方向、推荐《最后一张合照》、两名主角、网格A/B、八场景、色彩剧本、两套片头、十二字幕样式组合及28镜全片概览。图片可点开大图；歌曲分段可试听。页面只读，最终确认请回当前对话。

## 本关推荐组合

故事D《最后一张合照》／苔绿与赭金两名原创主角／384×216 ×5网格／标题A“显影中的桥”／主歌、副歌、回忆三变体字幕。所有创意仍待GATE-1，不把评分或生成成功当作用户批准。

## 文件入口

- story/story.md：故事与四方向比较；story-data.json：28镜结构数据。
- story/causal-chain.md、continuity.md、storyboard.md、shot-list.md、transition-plan.md：因果、连续性与完整概览。
- art/p3-r1/：静态美术、场景、三张叙事关键图、标题／字幕板与音乐段落色彩剧本。
- assets/：角色PNG、道具、手绘标题、96色主色板及官方Cubic11字体；LICENSES.md记录来源。
- PROJECT_STATUS、HANDOFF、ART_DIRECTION、QUALITY_REPORT：当前状态、恢复方法和验证边界。
- analysis/p3-gate-audit/final-validation.json：当前汇总验证；docs/gate-l-approval-20261103.json：用户P2批准。

## 后续阶段

GATE-1通过后才进入P4正式分镜与接触表、动作测试条、15–30秒动画、片头动画预览。GATE-2通过后再渲全片，GATE-3验收初版后才正式交付。当前没有新版全片或P4样片。

原始媒体与旧工程只读。当前歌词历史页8775已冻结；完整歌词只在analysis/lyrics.txt及lyrics.srt，其他文档用L编号。依赖保留D盘，未修改系统环境。
''',
'CHANGELOG.md':'''# 版本记录

## 2026-11-04 · P3提交GATE-1

- 登记用户明确GATE-L确认，核对最新25行全勾选保存；冻结歌词历史服务，未改文字／时间数值。
- 开发四方向与八项创意评分，推荐新增《最后一张合照》，其余归档；形成12动作节点、28镜、8场景的完整故事与连续性概览。
- 从零绘制原创主角三向／八静态姿态、独立近景、场景与关键道具；384／480原生网格A/B、96色主色板、音乐段落色彩剧本。
- 两套手绘标题在四类背景共8图，三变体字幕在四类背景共12图；官方Cubic11原文件与四字体许可核查保存，不改系统字体。
- 审核中补独立合照近景；统一旧照左水痕；修正高潮旧照应留店、结尾新照无水痕并将旧框放桌，降低晾绳到可触高度。
- GATE-1审核页8776只读，19项网页检查通过；P3/P4范围明确，未做动画／全片渲染。等待用户验收。

---

以下保留P2及更早版本记录；其中等待GATE-L为历史状态。

'''+oldchangelog.replace('# 版本记录\n','',1)
}
for name,text in docs.items():(R/name).write_text(text,'utf-8')
lic=R/'assets/LICENSES.md';text=lic.read_text('utf-8');text=text.replace('P3原创角色、场景、标题及道具的实际资产清单由主流程随生成结果登记；本节不把尚未生成的资产声称为已经完成，也不将参考片素材登记为本片原创。','''P3已实际生成原创像素人物、三向与八姿态、近景、相机和照片、场景、标题及字幕样式板。由本工程scripts/p3_art.py的手写像素几何、成簇纹理与固定种子绘制；没有引入外部角色／场景素材，没有使用图像或视频生成模型，也未从参考视频截取生产画面。手绘标题字骨架为该脚本独立绘制，普通字体另按上述OFL登记。

实际文件路径与摘要见assets/p3-source-manifest.json，静态图见art/p3-r1/manifest.json。角色姿态只是静态资产，不宣称已完成动作循环验收。源媒体只读；P0旧片抽帧仅用于审核页对照，不进入生产资产库。''');lic.write_text(text,'utf-8')
asset_files=[p for directory in ['characters','props','titles','palettes'] for p in (R/'assets'/directory).rglob('*') if p.is_file()]
save(R/'assets/p3-source-manifest.json',{'stage':'P3 proposal awaiting GATE-1','source':'Original hand-authored pixel drawing in scripts/p3_art.py; no reference image copying','font_is_separately_licensed':'assets/LICENSES.md','animation_verified':False,'files':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(asset_files)]})
state=json.loads((D/'stage-state.json').read_text('utf-8'));state.update(current_stage='P3',p3_status='submitted_waiting_GATE-1',last_client_date='2026-11-04',next_stage='Wait for explicit GATE-1 acceptance of story, protagonists/art, title and subtitle boards; then P4 only');state['gates']['GATE-1'].update(status='submitted_waiting_user',approved=False,review_url='http://127.0.0.1:8776/',revision='p3-r1');state['production_defaults'].update(grid_recommendation=[384,216,5],grid_locked=False,story_recommendation='D:last_photo',story_locked=False);save(D/'stage-state.json',state)
save(D/'p3-gate1-submission.json',{'client_date':'2026-11-04','revision':'p3-r1','status':'submitted_waiting_user','approved':False,'previous_gate':'GATE-L approved by explicit user statement','review_url':'http://127.0.0.1:8776/','recommendation':{'story':'D:最后一张合照','grid':[384,216,5],'title':'A:显影中的桥','characters':'苔绿夹克男性、赭金外套女性','subtitles':['verse','chorus','memory']},'deliverables':{'directions':4,'criteria_per_direction':8,'action_nodes':12,'shots':28,'scenes':8,'title_background_combinations':8,'subtitle_background_combinations':12,'static_pngs_including_native_upscaled_pairs':80},'scope':'Story and static visual design, not P4 animation or full-film acceptance'})
print(json.dumps({'documents':len(docs),'source_assets':len(asset_files),'gate1':'submitted_unapproved','archive':str(H)},ensure_ascii=False))
