"""Prepare current P4 documentation and source index; never approve a gate."""
from pathlib import Path
from datetime import datetime, timezone
import json, shutil
from p4_render import sha
R=Path(__file__).resolve().parents[1]
names=['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md']
history=R/'docs/history/p4-before-final-submission';history.mkdir(parents=True,exist_ok=True)
for n in names:
 if not (history/n).exists():shutil.copyfile(R/n,history/n)
def read(p):return json.loads(p.read_text('utf-8'))
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
sample=read(R/'render/p4-r1/sample-current.json');opening=read(R/'render/p4-r1/opening-current.json');board=read(R/'art/p4-r1/storyboard-current.json');units=read(R/'analysis/p4-character/manifest.json')
status='''# 《泪桥》重制版：项目状态

2026-11-05，北京时间。**P4正式分镜与动画预览已完成，当前停在GATE-2，等待用户验收。** GATE-L、GATE-1已通过；GATE-2、GATE-3未批准。没有开始P5全片渲染。

唯一权威：[总提示词v3](docs/leiqiao-master-prompt-v3.md)。本版已批准D《最后一张合照》、两名原创主角、384×216×5、标题A和三变体字幕；不恢复旧工程的人物、机场或两地结局限制。

## 本轮可查看成果

- [GATE-2审核页](http://127.0.0.1:8777/)：本机只读，按音乐样片→片头→动作测试→全片分镜查看。
- 28镜正式分镜、28张原生关键帧及1080P配对图、完整接触表，覆盖0–205.662041秒；关键帧完成不等于28镜已动画化。
- 两名主角各14种独立动作，共28组索引色PNG条带、30fps MP4与逐帧记录。行走8个独立姿态，待机5个，停步6个、转身5个、坐下和起身各8个；保留／回程重复帧不计作新姿态。
- S19–S21约23.633秒音乐样片：接受三脚架邀请→锁门共同出发→河堤上行互助。709帧、1920×1080、30fps；原曲起点134.39220秒。源区间末点158.02880秒，按整帧结束于158.025533秒，相差3.27毫秒。
- 独立片头8.933秒／268帧，从原曲0秒开始；标题A、版本与演唱署名分时出现，末尾纸边转入带乳白回忆边框的S02，首句前不画歌词。
- 两段均附纯线性+19dB与原电平版本，使用相同编码视频流；没有改变速度、音高或歌曲结构。

当前文件通过current指针定位：art/p4-r1/storyboard-current.json、analysis/p4-character/manifest.json、render/p4-r1/sample-current.json、opening-current.json。实际文件摘要与检查见analysis/p4-final/validation.json及docs/p4-gate2-submission.json。

## 验证与边界

媒体18项、网页18项检查记录已生成；样片脚底世界坐标植足位移0逻辑像素，手部目标误差0。当前源码复算全部977张原生预览帧，并核对28张正式关键帧。完整歌词TXT／SRT、239个时间事件、P3批准资产和旧883文件逐项保护检查见质量报告。

真实观看的动作自然度、情绪、转场与叙事清晰度由本关用户验收。没有做真人无字幕盲看，也没有以机器通过代替艺术确认；全片暖冷亮度占比、所有镜头动画、成片响度／完整同步留待P5。独立辅助终审因其调用额度限制未完成，未切换模型或账号。

## 下一步

等待用户在当前对话通过GATE-2或给出修改。通过后才开始P5逐镜动画与全片初版，再停在GATE-3。不得依据“继续”越过尚未通过的明确停止点；P4中的普通修正可继续完成。

最近成功流程：p4_render.py --opening；p4_media_qa.py --out-dir analysis/p4-final/current-r3；p4_browser_qa.mjs analysis/p4-final/current-r3；p4_verify_submission.py。命令、依赖与恢复顺序见HANDOFF。P3历史审核8776与歌词历史8775均保留只读。
'''
readme='''# 《泪桥（深情版）》原创像素MV重制版

**当前：P4正式分镜、角色动作测试、约23.6秒音乐动画与独立片头已完成，停在GATE-2。** GATE-L／GATE-1已通过，完整初版尚未开始制作。

打开[本机GATE-2审核页](http://127.0.0.1:8777/)。建议先完整播放23.633秒样片，再看8.933秒片头；随后切换两位主角的14种动作，最后检查28镜正式分镜与接触表。页面只读，批准或反馈请在当前对话回复。

采用已确认的D《最后一张合照》：曾共同经营照相馆的两人，从修复旧物转向一起完成一次新的合照。原创苔绿夹克男主、赭金外套女主，384×216逻辑网格×5，1920×1080／30fps，标题A与三变体字幕。唯一权威为docs/leiqiao-master-prompt-v3.md。

## 文件入口

- PROJECT_STATUS.md：完成状态、批准边界、下一步。
- HANDOFF.md：当前路径、运行命令、缓存与恢复方法。
- story/p4-r1/：28镜正式分镜、镜头清单、动作阶段、连续性与转场计划。
- art/p4-r1/storyboard-current.json：当前关键帧和接触表路径。
- assets/animation/p4-r2/：28组角色动作PNG、MP4与逐帧元数据。
- render/p4-r1/sample-current.json、opening-current.json：当前音乐样片／片头，两种音量及校验摘要。
- QUALITY_REPORT.md、analysis/p4-final/validation.json：本轮实际检查及限制。
- assets/LICENSES.md、assets/p4-source-manifest.json：来源与许可记录。

审核片为H.264／AAC，+19dB为纯线性增益，另附原电平；两者画面相同。完整歌词只存analysis/lyrics.txt、lyrics.srt，其余元数据用L编号与字符索引。

GATE-2通过后进入P5全片制作与检查，再交GATE-3；当前P4检查不代表全片合格或最终交付。旧工程、原始歌曲、参考视频与简谱保持只读。依赖均复用D盘环境，没有新增软件或系统设置变更。启动审核服务的命令见HANDOFF；已运行时直接复用8777端口。
'''
handoff='''# P4接力说明 · 停在GATE-2

2026-11-05，北京时间。**当前P4提交审核，GATE-2未批准。不要开始P5或重做已批准P2／P3。** 阅读顺序：docs/leiqiao-master-prompt-v3.md → PROJECT_STATUS.md → 本文 → QUALITY_REPORT.md → story/p4-r1/shots.json。

## 当前授权与路径

新工程D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版。旧工程同级泪桥_像素MV及song.mp3／cankao.mp4／lyrics_sheet.png只读。GATE-L凭据docs/gate-l-approval-20261103.json；GATE-1凭据docs/gate1-approval-20261104.json。用户明确采用D故事、当前两主角、384×216×5、片头A、三变体字幕并允许P4。只有用户再明确通过GATE-2才开始全片渲染。

P3批准图与原始素材均保留；P3根文档快照docs/history/p3-gate1/，本轮收尾前快照docs/history/p4-before-final-submission/。历史文件里的等待GATE-1是历史状态。P3生成器及P4正式分镜初稿生成器有防覆盖保护，不要为“更新状态”重跑它们。

## 创意与连续性

D《最后一张合照》：照相馆共同生活的忽视→失去→最后一卷显影看见缺席→修旧框但留下水痕→女主递出三脚架邀请→男主锁门→共同上河堤、桥上新合照→稍后屋顶。新故事结尾依v3批准，不沿用旧版两地未相聚限制。

S01现在；S02–S13过去；S14回现在；S16–S17为女主补充的过去；S18后现在，S26后稍后。过去使用乳白纸边；开场末尾转入S02时也有相同纸边。不要加解释字卡。

三照片ID：old为左水痕旧合照，修框后S20起留店；mirror为最后一卷的已处理湿印件，画面是镜中共同工作，无水痕；new为桥上新姿态、无水痕，结尾上晾绳。旧框另放屋顶桌上。S22只有一台安装在脚架上的相机；S25只有一副双人合持的折叠脚架；S26男主站小木凳触绳。

## 已实现代码与输出

- scripts/p4_character.py：draw_actor(q,x,foot,who,view,action,frame=0,prop=None,progress=None,hand_targets=None)。原生铰接肢体，左右侧向镜像保持解剖脚身份；两段9+9px手臂可达性与目标误差报告；步根walk_root为每两输出帧1px，8相周期16输出帧。stop承接最后行走相；step_up为上台阶的固定植足。眨眼间隔3.4–4.9秒，发梢／衣摆±1px滞后。
- assets/animation/p4-r2/：每人14动作条带、视频与逐帧记录。28条均可完整解码30fps。条带总相数包含保持和回程，distinct_strip_cells才是不同图像数；all_strips_distinct_pose_count=false是诚实记录，不是所有动作最低帧数失败。最低帧数检查与植足检查为true。初版r1不删除、不再使用。
- scripts/p4_engine.py：384×216同一整数网格，确定性背景动态；主角、手、道具与字幕都在原生画布绘制。93px中景人物、手／面部／照片插镜独立绘制，非小人物放大。照片三类与配角独立设计。font缓存与P3二值mask保持一致。
- scripts/p4_render.py：仅支持--keyframes、--sample、--opening，不能渲全片。检查GATE-1和网格锁定。正文从批准TXT和word-timing读取，元数据只存Lid／索引。current指针定位实际缓存文件，不猜最新文件夹名。
- story/p4-r1/shots.json：28镜正式构图、接触目标、动作阶段、道具入出、相机整数参数。formal分镜待GATE-2，原story/story-data.json为已批准P3概览，二者职责不同。

样片S19–S21，源134.39220–158.02880秒；709帧＝23.633333秒，比源区间末尾短3.27ms，不拉伸音频。S19中景手递脚架及换手；S20钥匙接触锁、收回口袋、回望并出发；S21平路步行、停步回头、伸手登阶，女主脚方向保持向右，左手回伸。手持物绑定真实手坐标，旧框一直留后桌。样片两次前景方向匹配转场，无alpha溶解。

独立片头268帧＝8.933333秒，音源从0开始；标题2.4–5.3秒抖色显露，版本和演唱署名错开；8.6–8.9秒纸边擦入S02，未提前放歌词。第一句批准起点8.9364秒。S01关键帧为片头中的实际帧。

## 实际运行环境与恢复

Python：D:/codex/runtimes/python-envs/music-mv/Scripts/python.exe，运行时加-B -X utf8。
Node：D:/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node.exe。
Playwright模块：D:/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright；Chrome：C:/Users/Seven/AppData/Local/Google/Chrome/Application/chrome.exe。
FFmpeg／ffprobe：D:/codex/runtimes/media-tools/gyan-essentials-60f467265b1e/ffmpeg-9.0.2-essentials_build/bin/。

从工程根目录启动本机审核：Python -B -X utf8 scripts/serve_gate2.py --port 8777。先检查端口；已运行则复用。后台Start-Process需WindowStyle Hidden。服务只监听127.0.0.1，路径限定，POST405，支持Range；不写批准。8775／8776作为只读历史审核页保留。

当前封版验证：Python -B -X utf8 scripts/p4_media_qa.py --out-dir analysis/p4-final/current-r3；Node scripts/p4_browser_qa.mjs analysis/p4-final/current-r3；Python -B -X utf8 scripts/p4_verify_submission.py。这些检查使用创建式输出，不应原样重复覆盖证据；确有修订时新建current-r4等目录并更新当前索引。

只修订片头可运行p4_render.py --opening。渲染器以输入摘要创建新缓存；只有MP4存在、摘要匹配、完整解码通过才命中，元数据目录不代表成功。当前样片的输入摘要早于后续静态分镜／片头修订；已用当前源码重算样片709帧并逐字节比对全部原生帧，故保留已完成样片。该等价性证明在analysis/p4-final/current-r3/current-engine-equivalence.json；不伪称旧输入摘要等于当前输入。预览更改后必须重新验证对应片段。

## 检查边界与下一步

技术检查详见QUALITY_REPORT。主流程实际查看28镜接触表、重点关键帧、动作条与片头，早期辅助建议已用于修脚底滑动和接触目标。最终独立辅助审阅调用额度不足未完成，未切换模型／账号；最终资料由主流程复核，不声称独立艺术验收。没有真人无字幕盲看；全片色彩比例、全片连续动作、结尾动画与完整音画同步尚未验证。

当前只等待GATE-2意见；如需修订，只改相关镜头／片段并保留旧版。通过后P5将扩展全片逐镜动画、缓存和全套实际视频检查，再停GATE-3。不可将本关样片合格等同成片完成。
'''
art='''# 美术与动画规范 · P4／GATE-2

更新2026-11-05。GATE-1已批准故事D、原创主角、384×216×5网格、片头A与三变体字幕；本关提交正式关键帧及动作预览。唯一权威docs/leiqiao-master-prompt-v3.md。

## 统一像素系统

1920×1080／30fps，原生384×216，输出5倍最近邻。人物、道具、环境、字体和手绘片名共用96色主色板和整数坐标；不使用亚像素旋转、连续分数缩放或抗锯齿alpha过渡。原生角色约49px；中景约93px，面部、手、照片插镜按更高细节重新绘制，不放大小人物冒充特写。

男主短棕发、苔绿夹克、米色内衫、墨色长裤；女主深棕短发、赭金外套、青灰裙、青绿发带。男女三向／八静态姿态已由上关确认，当前动作保持其轮廓与配色。背景路人改为灰蓝服装、帽子／短发的低对比独立配角，不能复制主角当路人。

## 动作与镜头

动作逐个输出条带和30fps测试视频，常用角色动作以两输出帧一相保持像素动画节奏。8相行走16输出帧一循环、每两帧1px；脚底支撑阶段固定世界坐标。停步承接步态末相，不能换成无过渡站姿。回头尽量先视线再身体；样片河堤回望时脚仍朝行进方向，左手向后伸出。

手部以目标点和可达性约束，握物、钥匙／锁、脚架交接不能只移动道具掩盖手未接触。头发／衣摆延迟±1px，眨眼间隔3.4–4.9秒。待机、保留姿态和返回原位可以重复图，但不能作为新增独立动作帧计数。当前每人行走8、待机5、停步6、转身5、坐下／起身各8独立图；实际自然度待GATE-2看片。

样片相机只作整数平移，河堤每9输出帧走1逻辑像素，最大16px，角色世界锚点抵消相机偏移。室内门框、店外／河堤前景植物用方向匹配遮挡衔接；没有全屏黑闪或透明溶解。

## 场景、光线与连续性

八场景和十段色彩剧本延续P3。照相馆的窗、工作区、前景物；河堤草、人物与远岸构成层次。当前样片实际有窗帘／叶簇摆动、灯窗离散光级、篷边／积水变化、河面反光与草簇风动。其余场景的三层／三动态仍是全片生产计划，不声称28镜已经全动画化。

主色板16共享材料色＋八组10场景光色共96。当前静态多数场景约26色、暗房23色；略高于16–24建议，保留共享肤色／服装／纸／铜色所需色阶。逐帧无主色板外颜色。暖≥30%、冷≤55%、偏亮≥30%只在P5全片实测，不能由样片推算。

过去S02–S13及S16–S17用乳白纸边与克制琥珀锚点；现在无纸边。片头末尾显现S02也加该纸边。照片内容必须区分：old左水痕旧合照；mirror镜中共同工作的湿印件无水痕；new桥上新姿态无水痕。旧框S20后留店，屋顶另放桌；新照上晾绳，人物借小木凳触及。

## 字体、字幕与标题

采用Cubic11原始TTF内部版本1.451、OFL副本，SHA与上关相同。12／24逻辑px原生二值mask，1px描边＋1px偏移阴影；用暖纸白、浅金、灰青，不用纯白纯黑。主歌12px下方、回忆12px左下纸角、副歌24px上方分两行每行≤7字；重要手部插镜和S19允许移到已设计上方版位，避免遮手／脚架，不增加第四种版位。

文字只读取已批准TXT／SRT与逐字时间，元数据仅L编号、字符索引、盒子。样片高亮跟随原曲真实位置；当前动作与编码检查不代替人工歌词听验。标题A为独立手绘字骨架，2.4秒起16级有序抖色显露，5.3秒完整；版本与演唱署名依次出现、8秒后退去，8.6–8.9秒纸边擦入首个回忆场景。原曲从0秒开始，保留低电平开头，不加音乐或额外时长。

## 审核边界

P3已批准80项静态图与来源索引保持原样；新增P4动作、关键帧与原创代码单列assets/p4-source-manifest.json。GATE-2确认角色／场景／动作、片头和预览，完整故事节奏与全片结尾动画还需P5、GATE-3实看片。没有以源码成功或机器检查通过宣布艺术完成。
'''
quality='''# 质量与完整性报告 · P4／GATE-2

2026-11-05，北京时间。范围：28镜正式关键帧、28组独立动作、23.633秒代表性音乐动画、8.933秒片头、审核页与源保护。**材料完成并提交GATE-2；用户尚未通过本关。没有制作新版全片。**

## 实际媒体与动作检查

当前媒体证据analysis/p4-final/current-r3/media-motion-validation.json，共18项。样片709帧、片头268帧，均1920×1080／30fps／H.264 High／yuv420p／AAC 44.1kHz；+19dB与原电平四个文件均完整解码，音画时长差0。两音量版本的编码视频流哈希相同。音频滤镜仅原曲截取、时间起点归零和线性音量；无压缩、限幅、EQ、变速或变调。

样片+19dB实测−15.1 LUFS、−2.7 dBTP，原电平−34.1 LUFS、−21.7 dBTP；片头+19dB为−23.3 LUFS、−10.7 dBTP，原电平−42.3 LUFS、−29.7 dBTP。数值只针对这两个区间，不能当作全歌响度。前4秒源相关检测：样片0.99964、片头0.99999，16kHz检测延迟均0样本；实测增益分别+18.9789／+18.9948dB。AAC重建会有小偏差。

样片同一只支撑脚在相邻帧的世界坐标最大位移0px，手部目标误差0px；独立walk／stop／step_up植足最大位移0px。28个动作视频均完整解码、30fps且帧数符合记录。每人待机5个不同图、行走8、停步6、转身5、坐下／起身8；其余动作按实际最低数逐项核对。all_strips_distinct_pose_count=false明确表示部分相位为保持或回程重复，all_action_minimums_met=true；不拿重复图充数。

原生预览最大连续完全相同帧：样片18帧（0.6秒的主动停顿）、片头3帧；半秒采样图像变化记录随报告保存。当前源码复算全部977帧并与保存的RGB逐字节核对，不仅抽检。样片未受后续静态／片头分支修订影响，因此保留已完成编码；输入指纹不同不伪称缓存同一，等价性见current-engine-equivalence.json。

## 静态、页面与保护检查

28张正式原生关键帧、1080P最近邻5倍图、接触表实际生成；每镜有动作阶段、独立构图、道具／接触点、音乐与连续性。28条索引色透明PNG和逐帧记录对应28个视频，像素检查采用批准96色主色板。相机与字幕均在同一原生网格，不以有损编码后的色度采样反推逻辑网格错误。

网页证据analysis/p4-final/current-r3/browser-qa.json，18项：两段实际播放、709／268帧时长、28镜／14动作选项、全部28动作视频Range与条带可读、所有图片、大图打开关闭、音量切换保位置、手机不横溢出、目录越界拒绝、POST405、明确GATE-2边界、无脚本错误和异常HTTP失败。播放与页面选择不写用户批准。

汇总保护见analysis/p4-final/validation.json：已批准歌词TXT／SRT字节和239个时间事件未变；P3的80项图、批准源素材及清单摘要不变；song.mp3／cankao.mp4／lyrics_sheet.png与P0摘要一致；旧工程883文件逐文件SHA、名称和数量一致。P4文档／代码／JSON不复制整行歌词；仅批准TXT／SRT保留正文。

## 实际画面审阅与修订

主流程查看28镜接触表、重点独立近景、动作条、样片关键帧与片头接触表。修正了握物姿态覆盖伸手、步态到停步植足跳动、登阶支撑脚漂移、河堤左右脚标签切换；补可达手目标、S19手间移交、S20钥匙收回、女主颈挂相机的衣领锚点。修正S08路人复制主角、S22重复相机／脚架、S25重复脚架，S26用木凳达到晾绳。三类照片内容／水痕／位置与旧框留店规则分别检查。片头末尾加实际纸边入场与过去乳白边框。

视觉记录见analysis/p4-final/visual-review.md。早期辅助建议已用于初版动作修订；最终独立辅助终审因其调用额度限制未完成，未改用其他模型／账号。上述最终复核由主流程完成，不声称独立艺术合格证。

## 仍须验收或后续验证

GATE-2需用户实际播放确认动作自然度、情绪、摄影衔接、字幕／标题与故事读取。没有真人无字幕盲看；技术脚底0px也不能证明动作必然自然。28镜仅关键帧及正式计划齐备，其中实际连续制作范围为S19–S21与片头，其他镜头的完整动画留待P5。全片暖冷亮度占比、节奏曲线、所有转场、完整同步、尾奏收束与全歌响度均未完成；不以本轮预览替代最终成片检查。

本轮复用现有D盘工具，没有新模型、字体、软件或系统配置变更；字体许可与源文件仍按assets/LICENSES.md登记。原始媒体与旧工程保持只读；内部旧预览版本和历史报告保留，current索引确定本关实际审核对象。
'''
change='''# 版本记录

## 2026-11-05 · P4提交GATE-2

- 登记用户明确GATE-1批准；锁定D故事、两主角、384×216×5、标题A、三变体字幕，未改变GATE-L文字／时间。
- 正式细化28镜：动作阶段、手部接触目标、道具账本、整数相机、构图、音乐与转场；生成28原生关键帧／1080P图及全片接触表。
- 两名主角各14动作，新增铰接步态、停步／登阶固定植足、可达手目标、眨眼及发衣滞后；r2为当前28组PNG／MP4／元数据，初版保留。
- 完成S19–S21音乐样片709帧／23.633333秒与独立片头268帧／8.933333秒，均1080P30fps；纯线性+19dB与原电平各一版。
- 修复动作手脚接触与步滑、角色代替路人、相机／脚架重复、湿印件与旧合照混淆、旧框后续位置和晾绳可达；片头实际转入带回忆纸边的首场。
- 媒体18项、网页18项与当前源码全部977原生帧等价性复核；汇总检查保留批准资产、原始输入和旧883文件。最终独立辅助审阅受其调用额度限制，主流程完成其余复核，不宣称独立艺术验收。
- 更新六根文档和来源索引，审核页8777只读。GATE-2未批准，未进入P5全片；下一步等待用户反馈。

---

以下为历史记录，历史等待状态不代表当前批准状态。

'''
oldchange=(history/'CHANGELOG.md').read_text('utf-8')
for n,content in {'PROJECT_STATUS.md':status,'README.md':readme,'HANDOFF.md':handoff,'ART_DIRECTION.md':art,'QUALITY_REPORT.md':quality,'CHANGELOG.md':change+oldchange}.items():(R/n).write_text(content,'utf-8')
visual='''# P4实际画面复查记录

2026-11-05。由主流程查看保存的实际原生／编码帧与浏览器图片，不是独立艺术终审或真人无字幕测试。

查看范围：28镜正式接触表；walk／sit等动作条；S19接纳脚架、S20钥匙／出发、S21回望／伸手登阶的重点帧；片头标题、署名及末尾纸边；审核页桌面／手机截图。媒体播放与解码证据另列QA。

已修正：手部可达和握物逻辑，脚底支撑阶段0px；女主河堤回望保留行进脚向，伸左手与男主右手接触；相机在胸前、脚架随真实手；店内只留一个叙事旧框；S08独立路人；S22单相机单展开脚架；S25单折叠脚架；S26木凳。开场照片为mirror共同工作内容、old固定左水痕、new桥上不同姿态；片头退出进入带同一回忆纸边的S02。

当前图像同属384×216网格和96色体系；中景／插镜有独立细节。静帧可识别动作意图和空间层次，但其效果是否有感染力、叙事是否无说明可读，必须由用户在GATE-2实际观看。长镜自然度、全片起伏与结尾动画尚不能从本轮局部样片推定。

早期辅助审查发现的问题已由主流程修正；最后一次独立辅助审阅因调用额度限制失败，因此不存在该次独立完成报告。没有切换模型、账号或绕过限制。
'''
(R/'analysis/p4-final/visual-review.md').write_text(visual,'utf-8')
files={R/'scripts/p4_engine.py',R/'scripts/p4_character.py',R/'scripts/p4_render.py',R/'story/p4-r1/shots.json'}
for rec in units['records']:
 files.update(R/rec[k] for k in ['video','strip','metadata'])
for rec in board['records']:files.update(R/rec[k] for k in ['file','large','metadata'])
files.add(R/board['contact_sheet'])
save(R/'assets/p4-source-manifest.json',{'stage':'P4 awaiting GATE-2','source':'Original hand-authored native pixel/code assets extending approved P3; no external character or scene assets and no image/video model','font':'Unmodified Cubic11, assets/LICENSES.md','music':'Only bounded review videos under render contain song slices; original rights unaffected','files':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)]})
state=read(R/'docs/stage-state.json');state['current_stage']='P4';state['p4_status']='submitted_awaiting_user_gate2';state['last_client_date']='2026-11-05';state['gates']['GATE-2'].update({'status':'submitted_awaiting_user','approved':False,'review_url':'http://127.0.0.1:8777/','revision':'p4-r1-actions-r2','submission_reference':'docs/p4-gate2-submission.json'});state['next_stage']='Wait at GATE-2; after explicit approval enter P5 full-film animation and QA, then stop at GATE-3';save(R/'docs/stage-state.json',state)
save(R/'docs/p4-gate2-submission.json',{'gate':'GATE-2','approved':False,'client_date':'2026-11-05','review_url':'http://127.0.0.1:8777/','scope':['28 formal keyframes and contact sheet','28 individual character action strips and videos','709-frame S19-S21 music sample','268-frame separate opening'],'sample':sample['file'],'sample_sha256':sample['video_sha256'],'opening':opening['file'],'opening_sha256':opening['video_sha256'],'source_manifest':'assets/p4-source-manifest.json','validation':'analysis/p4-final/validation.json','limits':'No P5 before explicit user approval; viewing is not approval'})
print(json.dumps({'root_docs':len(names),'current_stage':'P4','gate2_approved':False,'source_files':len(files)},ensure_ascii=False))
