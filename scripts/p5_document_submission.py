"""Document the actual P5 first cut and submit it for GATE-3, never approve it."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'analysis/p5-review'
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
for name in ['visual-cross-a.md','visual-cross-b.md']:
 assert (O/name).is_file(), 'Complete actual cross-review before submission'
movie=read(R/'render/p5-r1/current.json');media=read(O/'r2/media-qa.json');motion=read(O/'motion.json');browser=read(O/'browser/browser-qa.json');env=read(O/'environment.json')
assert all(r['all_pass'] for r in [media,motion,browser,env])
names=['README.md','PROJECT_STATUS.md','HANDOFF.md','CHANGELOG.md','ART_DIRECTION.md','QUALITY_REPORT.md'];history=R/'docs/history/p5-before-submission';history.mkdir(parents=True,exist_ok=True)
for n in names:
 if not (history/n).exists():shutil.copyfile(R/n,history/n)
gain=media['variants']['gain19'];original=media['variants']['original-level'];cv=media['encoded_colour'];coverage=motion['measurement_coverage'];current_path=movie['file'];original_path=movie['original_file']
status=f'''# 《泪桥》重制版：项目状态

2026-11-06，北京时间。**P5完整初版 r1 已完成，停在GATE-3等待用户看片验收。** GATE-L、GATE-1、GATE-2已通过；GATE-3尚未批准。没有开始P6终版交付。

唯一权威docs/leiqiao-master-prompt-v3.md。故事D《最后一张合照》、原创两主角、384×216×5、标题A及三变体字幕沿用用户确认；旧工程的原图人物／机场／两地结局要求不适用。

## 当前可查看成果

- [完整初版审核页](http://127.0.0.1:8778/)：完整播放、两种音量、28镜定位、实际动画帧、18页半秒接触表、25行字幕位置、无字幕因果节点图与质量说明。
- 6170帧、30fps，名义帧时长205.666667秒（约3分26秒），实际媒体视频流{gain['video_duration']:.6f}秒；原曲完整音轨205.662041秒，差{gain['av_delta_s']*1000:.3f}毫秒。
- 增益版：{current_path}；原电平版：{original_path}。H.264 High／yuv420p／1080P、AAC 44.1kHz。两版编码视频流完全相同。
- 增益版实测{gain['lufs']:.1f} LUFS、{gain['true_peak_dbtp']:.1f} dBTP；原电平{original['lufs']:.1f} LUFS、{original['true_peak_dbtp']:.1f} dBTP。纯线性+19dB，无压缩、限幅、EQ、变速、变调。
- 当前全片、逐镜缓存、6170帧元数据与独立SRT由render/p5-r1/current.json统一索引；原始输入和旧工程只读。

## 实际完成与检查

28镜全部有实际连续画面，不再以P4静态关键帧代替。S04／S09补充持握预备和余韵，S22／S23修正可达手位，S25逐脚下阶重画；经内容依赖缓存只重做受影响镜头。媒体{len(media['checks'])}项、逐帧画面／动作{len(motion['checks'])}项、审核页{len(browser['checks'])}项、环境分层／动态{len(env['checks'])}项分别通过。

实测7398对角色连续根位置、7925对同一支撑脚、12779个手部目标、4101帧字幕真实mask；脚滑最大0px、手目标误差最大0px、字幕碰脸／关键手部0帧，最长完全相同RGB为24帧（0.8秒）。近景无双脚和独立手部插镜不伪装为可测全身数据。

实际编码视频固定半秒412样本：暖色主导{cv['warm_pct']:.2f}%、冷色主导{cv['cool_pct']:.2f}%、偏亮{cv['bright_meanV_over045_pct']:.2f}%，均达到v3默认目标。比例使用P1同一HSV口径；切镜补帧不重复加权。

## 仍待用户验收

交叉审阅已逐页查看全部18页编码接触表及指定切点，未发现需要阻断送审的明确物件／字幕错误。仍须完整播放确认S04照片被保护手臂遮挡时的阅读、S08／S11的情绪停留、镜头节奏与屋顶余韵。定镜与动作／物件匹配切为本版主要摄影手法，河堤有规则整数跟移；实际机位见逐帧记录，不能把原计划中的所有平移都称作已执行。

没有真人无字幕盲看，也没有宣称主流程完整实时听看。机器检测、抽帧审阅不代替GATE-3。请等待用户明确通过或提出时间／镜号反馈；通过后才进入P6修订与正式终版整理。

当前质量入口analysis/p5-review/validation.json；复现、依赖、缓存和恢复见HANDOFF。P4批准凭据docs/gate2-approval-20261105.json；P4历史审核8777已标记通过，保留材料供查阅。
'''
readme='''# 《泪桥（深情版）》原创像素动画MV重制版

**当前：P5完整初版 r1 已完成，停在GATE-3。** 上一关GATE-2已由用户明确通过；本关还没有用户批准，正式终版尚未交付。

打开[完整初版审核页](http://127.0.0.1:8778/)，先完整播放约3分26秒。可切换+19dB／原电平，按28镜定位，查看实际画面与接触表。页面只读，播放和选择音量不构成批准；反馈请回当前对话。

## 已实现

6170帧／1920×1080／30fps，原生384×216最近邻5倍。沿用已确认D《最后一张合照》、两名原创主角、手绘标题A、三变体像素字幕。28镜实际动画、完整原曲一次封装、两种音量、独立SRT、分镜／连续性和可恢复缓存齐备。

## 文件入口

- render/p5-r1/current.json：准确的当前影片、两音量、字幕、逐镜缓存与全帧元数据路径。
- story/p5-r1/shots.json：批准的正式计划；continuity-actual.md：按实际首尾画面整理的状态。
- assets/scenes/p5-r1/：8场景×3层索引色素材；assets/p5-source-manifest.json：P5来源与摘要。
- analysis/p5-review/current.json：当前报告索引；validation.json：提交检查；quality-summary.md：可读质量说明。
- PROJECT_STATUS.md、HANDOFF.md、ART_DIRECTION.md、QUALITY_REPORT.md：当前状态、接力和限制。

唯一权威docs/leiqiao-master-prompt-v3.md。旧工程和三份原始输入只读；已批准歌词／P3／P4素材不改。完整歌词正文仍仅在批准TXT／SRT及按要求导出的SRT中；其他文档用行号。依赖均复用D盘环境，本轮没有下载安装或系统配置改动。

GATE-3通过后才进入P6修订和终版整理。当前作品位于render，不放入final冒充最终交付。审核服务与重做某个镜头的方法见HANDOFF。
'''
handoff=f'''# P5接力说明 · 完整初版等待GATE-3

2026-11-06，北京时间。**全片已生成并完成本轮检查，当前停在GATE-3。不要重做P2／P3／P4，不要把普通“继续”视作越过本关。** 唯一权威docs/leiqiao-master-prompt-v3.md；先读PROJECT_STATUS、本文、QUALITY_REPORT，再看当前索引。

## 授权和目录

工程D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版。旧工程同级泪桥_像素MV和song.mp3／cankao.mp4／lyrics_sheet.png只读。GATE-L／1／2凭据分别为docs/gate-l-approval-20261103.json、gate1-approval-20261104.json、gate2-approval-20261105.json。GATE-2原话“认可本版，通过 GATE-2，进入 P5”，只授权P5初版与质检；GATE-3未批准。

当前增益片{current_path}；原电平{original_path}。使用render/p5-r1/current.json查路径，不猜最新文件夹。目录名p5-r1为初版创作批次，media-r2是抽帧报告恢复后的检查批次，不是用户第二版成片。final/没有新版MP4。

## 当前实现

- p5_engine.py：全局6170帧，n/30采样，按ceil的镜头边界归属分镜，不逐镜四舍五入累计。共用P4原生背景／rig和font；8场景三类实际动态。字幕从批准TXT／逐字时间读取。
- p5_part_a.py：S02–S13实际动作；S04握柄／杯倾预备、S09双手与纸同步±1px呼吸，桌面不动。S09约73%纸／手插镜到独立半身为已说明的内部匹配剪辑，metadata.internal_edit记录；独立手部的袖口坐标属于insert_screen，不冒称世界根。
- p5_part_b.py：S14–S18、S22–S28。S22单相机从颈→手→脚架；S23袖口／定时后共同入画；S25下阶腿／鞋／裙摆按真实支撑点重画；S26借木凳晾新照；S27双手从下方扶框，不再用跨图直杆；S28自带色板结束抖色，勿重复调色。
- S01、S19–S21复用已批准P4画面函数与实际原曲时钟。P5只在独立进程中临时替换背景／抑制旧字幕，再统一字幕，不修改P4文件。进程内串行绘帧；镜头可独立进程并行。
- p5_render.py：无字幕基底→按实际关键区域为每镜每行选固定版位→带字幕逐镜编码→无声视频拼接→原曲一次封装。不是逐镜AAC拼接。S09:L10在原上方带内上移10px避照片，不增加第四版位；实际仅上／下两种位置，12／24字号不变。

cache指纹含具体镜头内容、实际handler及局部函数调用图、共享绘制源、字体、字幕时间／排版等。修改_S22不会使其余九个part-B镜头失效。第一次整模块缓存到函数图的迁移以scripts/history/p5-first-base/原始冻结源证明调用图相同，核对保存PNG与metadata摘要后复用；不是只凭元数据目录命中。渲染中源码变化会终止本段；中断的目录保留，下一次验证后续做。

当前原生6140之外没有额外尾静帧：准确总数6170，名义205.666667秒；实际视频205.666016秒，音频205.662041秒，约3.975ms差。不要用旧版24fps或人为延长歌曲。独立SRT与批准文件字节相同。

## 剧情与道具

保持D故事。过去S02–S13、S16–S17有乳白纸边，S01／S14后现在，S26后明确稍后金色屋顶。旧照old固定左水痕，修框不洗痕；mirror为最后一卷中两人共同工作的已处理湿印件，无水痕；new为桥上新姿态、无水痕。旧框S20后留店，稍后屋顶桌上；新片上晾绳。不要把三类照片合并。摄影机／脚架的后景店内陈列属于布景，现场手持／安装的主器材始终按owner记录。

P4早期continuity.md有旧坐标，不用于重布角色；以批准JSON、实际P5画面和story/p5-r1/continuity-actual.md为准。部分原定缓移在实际表演时采用定镜以保留接触、空间和字幕稳定；整数河堤跟移已实现。不要声称所有规划平移已执行；本关需用户完整观看节奏。

## 运行与恢复

Python：D:/codex/runtimes/python-envs/music-mv/Scripts/python.exe，加-B -X utf8。Node：D:/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node.exe。Playwright在该runtime的dependencies/node/node_modules/playwright；Chrome使用现有C:/Users/Seven/AppData/Local/Google/Chrome/Application/chrome.exe。FFmpeg位于D:/codex/runtimes/media-tools/gyan-essentials-60f467265b1e/ffmpeg-9.0.2-essentials_build/bin/。

从工程根目录运行：p5_render.py --base --workers 2，或加--shots S22仅重做指定原生段；全部基底确认后--base全表仅校验缓存并刷新索引。然后--compose --finalize，只编码变化镜头，统一合成音频。保留旧cache／versions，源或排版变化后再跑相关检查，不无理由重新渲全片。

审核服务Python -B -X utf8 scripts/serve_gate3.py --port 8778。先检查端口，已有本工程服务则复用；后台启动WindowStyle Hidden。服务127.0.0.1、只读、Range、路径限定、POST405；不会写批准。8777已标记GATE-2通过，8775／8776保留历史。

检查：p5_motion_qa.py；p5_media_qa.py --out-dir analysis/p5-review/r2；p5_environment_qa.py；Node p5_browser_qa.mjs；p5_preservation_check.py --final-scan；p5_verify_submission.py。报告路径current.json有索引。媒体检查使用创建式报告，确需重新检查请新建r3等目录，勿覆盖旧版本。r1长FFmpeg select表达式失败后分成48项批次，r2成功；这是抽帧恢复，不是新渲画面。

## 验证边界

媒体17项、原生／动作27项、网页19项、环境4项分别通过。7398对根位置、7925对支撑脚、12779个手目标；插镜及中近景缺双脚明确列为不可测，不计作零误差。4101可见字幕帧重建实际二值mask并比对最终PNG，碰脸与关键手部为0。交叉审阅已实际看全18页半秒表及指定切点；它不是全6170帧人工审阅、完整实时听看或真人盲测。

S04护照手臂遮照片人物、S08／S11停留及店内陈列器材辨识是GATE-3看片重点。当前数字通过不代表用户已接受艺术效果。收到反馈按具体镜头修订、保留旧视频；用户通过GATE-3后才进入P6最终整理。
'''
# Remove a drafting typo rather than preserving a misleading frame number.
handoff=handoff.replace('当前原生6140之外没有额外尾静帧：准确总数6170','全片没有额外尾静帧：准确总数6170')
quality=f'''# 质量报告 · P5完整初版／GATE-3

2026-11-06。**当前初版已完成本轮技术与抽帧审核，等待用户GATE-3；不是最终交付或艺术验收。** 当前影片由render/p5-r1/current.json定位。

## 实际检查结果

- 媒体17项通过：两个完整MP4解码、1080P／30fps／6170帧、H.264 High yuv420p、AAC 44.1kHz、源音频和SRT一致、同一视频流、线性增益、七处原曲对齐、视频PTS统一时钟、完整半秒抽帧。
- 原生画面／动作27项通过：6170原生图、同一96色主板、整数相机、位置跳变／支撑脚、手目标、真实字幕mask、首尾非黑、最大完全重复24帧、28镜不同画面及同口径色彩目标。
- 网页19项通过：实际全片播放、音量切换保位置、28镜定位、所有图像、接触表切换／放大、独立SRT、Range、手机不横溢出、拒绝越界与写批准、GATE-3边界、无脚本／异常HTTP错误。
- 环境4项通过：8场景、每景3类空间区域内实测动态、24层非空索引PNG／二值透明、逐层合回原生背景像素完全一致。这只证明实现与像素，不证明感知景深或美术感染力。

详细证据分别为r2/media-qa.json、motion.json、browser/browser-qa.json、environment.json；最终源保护和提交汇总由preservation.json、validation.json记录。

## 时长、音源与响度

原曲song.mp3不改。每镜只产无声画面，完成后一次性封装完整原曲。名义帧时长205.666667秒，实际视频{gain['video_duration']:.6f}秒、音频{gain['audio_duration']:.6f}秒，差{gain['av_delta_s']*1000:.3f}ms，小于1帧。编码PTS相对n/30最大偏差{media['encoded_video_timestamps']['max_global_frame_grid_error_s']*1000:.3f}ms。

原曲{media['source_audio']['lufs']:.1f} LUFS、{media['source_audio']['true_peak_dbtp']:.1f} dBTP；原电平版{original['lufs']:.1f}／{original['true_peak_dbtp']:.1f}，+19dB版{gain['lufs']:.1f}／{gain['true_peak_dbtp']:.1f}。LRA均3.8LU；没有压缩、限幅、EQ、变速、变调。七处4秒窗口为0／40／83／112／158／187／201秒，相关／偏移和RMS增益见媒体报告。保留原曲低电平开头及尾韵，不在片头前后加音乐或额外时长。

## 动作、字幕和测量覆盖

7398对连续根位置最大位移{coverage['max_measured_root_delta_px']:.3f}px；7925对同一支撑脚最大滑动0px；12779个已指定手目标误差最大0px。中近景与独立手部插镜没有可测双脚，未计作0px成功；未指定IK目标的摆臂也不伪造目标测试。覆盖与不可测项逐组列在motion.json。

4101帧可见字幕逐一重建包含描边／阴影／装饰／有序抖色的mask，与无字幕基底及最终PNG核对；碰脸和关键手部均0帧。39个镜头／行分组固定版位，避免一行内跳位；实际使用上／下两带。S09:L10在上带内上移10px避照片，字形字号不改。歌词与239个时间值沿用GATE-L，不重新识别或自行修字。

最长完全相同RGB24帧＝0.8秒。该数不能证明所有情绪停留都自然；半秒实际RGB帧差曲线、每镜角色状态统计和接触表均保存。已修S04／S09的33／64／32帧静止，当前两镜原生全帧最大7／13帧；已修S22／S23目标短暂超距及S25下阶植足，以实际肢体重画消除，没放宽门限或隐藏contact。

## 全片色彩与空间

固定n=15k的412个实际编码样本，采用P1的HSV饱和度加权分类：暖色{cv['warm_pct']:.2f}%（目标≥30）、冷色{cv['cool_pct']:.2f}%（≤55）、平均V>0.45偏亮{cv['bright_meanV_over045_pct']:.2f}%（≥30）。原生测得暖38.59／冷31.07／亮91.99%；有损色度采样导致边缘类别差异，两种口径均满足目标。切点补抽不混入比例。V不是感知亮度，冷暖不是物理色温。

8处场景有不同空间结构；湿冷街口／候车廊、暖室与暗房、烈日桥、金色屋顶形成至少4套明确光线／天气主调。五类景别采用独立原生素材。摄影主要使用定镜、动作／物件匹配与前景遮挡，河堤16px规则跟移；P4若干移动计划在执行时改为稳定构图，未将未执行的平移称为完成，实际camera元数据和ART_DIRECTION说明保留。

## 实际画面和叙事审核

主流程查看28镜实际帧总表、无字幕因果节点图与关键构图；两组交叉审阅逐页实际查看18页编码半秒表及指定9处切点、无字幕故事图。审阅范围、图像位置与局限见visual-cross-a.md／b.md。当前查看范围未见需阻断送审的明确硬性物件／字幕错误。

S04护照手臂遮住照片中人物，完整旧照在S09重新呈现；S08／S11有较长情绪停留，需要实际播放判断；店内后景器材为陈列，与主器材在小画面里有一定辨识风险。12个无字幕因果节点用实际无字幕帧复查，未招募陌生观众盲测；书面读取与导演观察不作为真人理解通过。

## 保护、恢复与交付边界

GATE-L TXT／SRT与239时间值、P3／P4批准资产、旧883文件及三原始输入按摘要复核。原始素材不修改；源码、缓存、元数据和内部旧版保留。本轮没有安装依赖或修改系统。第一次长select抽帧因解析预算失败，保留r1记录，48项一批后r2完成；视频和音轨没有为此重渲。

GATE-3仍须用户完整看片。P6最终封装、封面与正式交付合集尚未开始，不把render中的本轮初版称为终版。
'''
art='''# 美术与动画规范 · P5／GATE-3

2026-11-06。沿用GATE-1／2批准的D故事、两原创主角、384×216×5、96色、Cubic11、标题A和三变体字幕。当前完整初版待GATE-3。

## 原生绘制与角色

人物、场景、道具、标题和字幕共用384×216逻辑网格，最近邻5倍输出1080P30fps。全身约49px；中景约93px，面部／手／照片插镜独立绘制。原生无主色板外色、无亚像素旋转／分数缩放／模糊alpha。8个场景×3层索引色原生素材，以及24项环境动态区域验证已落盘。

苔绿夹克男主、赭金外套女主轮廓与服装保持；配角采用灰蓝／低对比独立造型。角色默认用二，重要手部按需30fps；实际支持脚与手/道具坐标统一。S25下阶双腿和鞋逐脚转移重心；S04／S09持握预备与纸边呼吸属于物理表演，不靠无意义噪点增加帧差。

## 摄影的实际选择

正式28镜故事、景别和关键构图沿用批准基准；生产以定镜、物件/动作匹配切、前景门框／叶簇遮挡为主。河堤实际采用每9帧1px、最多16px的整数跟移，镜头与人物世界锚点一致。S20锁门握钥匙与若干器材近景优先定镜以保留接触和空间读取；原计划中的全部平移没有逐项照搬。实际机位写入全帧camera元数据，不能把计划当完成证明。无分数推拉、拍子缩放或来回晃动。

## 连续性与色彩

过去S02–S13及S16–S17为乳白纸边；现在无纸边，片头末尾实际擦入过去首场；S26金色屋顶是稍后省略。old为左水痕旧合照，修框不洗痕；mirror是镜中共同工作的无水痕湿印件；new是桥上新姿态无水痕。旧框S20后留店，稍后桌上，新照片上绳；相机/脚架按owner逐阶段唯一移动。

八场景具有湿冷、暖室／暗房、烈日、金色夕照等不同主调。实际编码固定半秒412样本：暖38.59%、冷29.61%、偏亮91.99%，达到v3目标；算法口径与原生差异见质量报告。保留96色总板和部分场景约26色的已说明选择，不以“颜色数越少越好”牺牲共同材料辨识。

## 字幕和片头片尾

Cubic11原文件及OFL不变，主歌／回忆12px、副歌24px，二值描边／阴影和纸角装饰。39个镜号/Lid分组基于全部实际动作区域选择固定上/下位置；S09:L10在同上带内上移10px，没增加字号或第四版位。逐字按GATE-L时间，入退场为4帧以内有序抖色，不模糊淡化。实际字形mask包含装饰，与脸和关键手部无相交。

标题A沿用手绘桥／水痕字骨架，版本和演唱署名分时显露；从原曲0秒开始，不加片头静帧或额外声音。结尾约201.7秒起在屋顶保持动作与帘角，8级主板映射／有序抖色随原声收束；末帧可见环境，不突然全黑。

艺术自然度、情绪停留和摄影节奏仍由GATE-3完整播放验收。P5的技术通过不等于最终美术或叙事成功。
'''
change='''# 版本记录

## 2026-11-06 · P5完整初版提交GATE-3

- 登记用户明确通过GATE-2，沿用批准故事／角色／网格／标题／字幕，完成28镜6170帧实际动画和完整原曲一次封装。
- 实现逐镜内容/函数调用图缓存、原生基底/字幕两遍流程、逐帧位置与道具记录；保留初次基底和原模块快照，只重做受影响镜头。
- S22／S23修可达手位，S25真实重画转身与逐脚下阶，消除6个植足跳动和22个手目标误差；S04／S09补真实握持预备与余韵，消除过长完全静止，没放宽门限。
- 全片两音量同视频流，+19dB实测−16.2LUFS／−1.2dBTP，原电平−35.2／−20.2；独立SRT字节不变。
- 媒体17项、原生动作27项、网页19项、环境4项分别通过；编码半秒412样本和所有切点/字幕位置图已生成，两组实际逐页交叉审阅完成。
- r1审核抽帧长表达式触及FFmpeg解析预算，保留失败记录；分48项批次的r2成功，没有为此重渲视频。media-r2是检查批次而非第二版艺术成片。
- 新审核页8778只读，六根文档与接力更新。当前GATE-3未批准，P6/最终交付尚未开始。

---

以下为历史记录，旧等待状态不代表当前批准状态。

'''+(history/'CHANGELOG.md').read_text('utf-8')
for n,c in {'PROJECT_STATUS.md':status,'README.md':readme,'HANDOFF.md':handoff,'QUALITY_REPORT.md':quality,'ART_DIRECTION.md':art,'CHANGELOG.md':change}.items():(R/n).write_text(c,'utf-8')
(O/'quality-summary.md').write_text(quality,'utf-8')
files=list((R/'assets/scenes/p5-r1').rglob('*.png'))+list((R/'scripts').glob('p5*.py'))+[R/'scripts/p5_browser_qa.mjs',R/'scripts/serve_gate3.py',R/'art/p5-r1/review/index.html']
save(R/'assets/p5-source-manifest.json',{'stage':'P5 first cut awaiting GATE-3','source':'Original authored native pixel/code animation extending approved P3/P4; no image/video model or external scene/character assets','font':'Unmodified original Cubic11/OFL from prior approval','music':'Original user song, only two authorized linear levels in local review movies','files':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)]})
save(R/'docs/p5-gate3-submission.json',{'gate':'GATE-3','approved':False,'client_date':'2026-11-06','review_url':'http://127.0.0.1:8778/','movie':movie['file'],'movie_sha256':movie['variants']['gain19']['sha256'],'original':movie['original_file'],'original_sha256':movie['variants']['original-level']['sha256'],'frames':6170,'duration_nominal':6170/30,'actual_video_duration':gain['video_duration'],'audio_duration':gain['audio_duration'],'validation':'analysis/p5-review/validation.json','scope':'Complete first cut and actual QA; no final acceptance','next':'Wait for user GATE-3; only after approval enter P6 revision/final delivery'})
state=read(R/'docs/stage-state.json');state.update({'current_stage':'P5','p5_status':'submitted_awaiting_user_gate3','last_client_date':'2026-11-06','next_stage':'Wait at GATE-3 for user full first-cut acceptance; P6 only after explicit approval'});state['gates']['GATE-3'].update({'status':'submitted_awaiting_user','approved':False,'review_url':'http://127.0.0.1:8778/','revision':'p5-r1','submission_reference':'docs/p5-gate3-submission.json'});save(R/'docs/stage-state.json',state)
print(json.dumps({'root_docs':6,'stage':'P5','gate3_approved':False,'source_files':len(files)},ensure_ascii=False))
