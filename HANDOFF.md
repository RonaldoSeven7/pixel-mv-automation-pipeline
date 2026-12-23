# P6当前状态 · GATE-3已通过

2026-11-06。用户完整看过并明确“完整看过，认可初版，通过 GATE-3，进入 P6”。凭据docs/gate3-approval-20261106.json。当前仅整理已认可版本的终版文件、封面、制作报告与可恢复源码，不重新设计或改动画面/音轨。P5批准时根文档快照docs/history/p5-gate3/。下文为历史，以本段为当前状态。

---

# P5接力说明 · 完整初版等待GATE-3

2026-11-06，北京时间。**全片已生成并完成本轮检查，当前停在GATE-3。不要重做P2／P3／P4，不要把普通“继续”视作越过本关。** 唯一权威docs/leiqiao-master-prompt-v3.md；先读PROJECT_STATUS、本文、QUALITY_REPORT，再看当前索引。

## 授权和目录

工程D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版。旧工程同级泪桥_像素MV和song.mp3／cankao.mp4／lyrics_sheet.png只读。GATE-L／1／2凭据分别为docs/gate-l-approval-20261103.json、gate1-approval-20261104.json、gate2-approval-20261105.json。GATE-2原话“认可本版，通过 GATE-2，进入 P5”，只授权P5初版与质检；GATE-3未批准。

当前增益片render/p5-r1/versions/0acb6b5e69558a17/mv-r1-gain19.mp4；原电平render/p5-r1/versions/0acb6b5e69558a17/mv-r1-original-level.mp4。使用render/p5-r1/current.json查路径，不猜最新文件夹。目录名p5-r1为初版创作批次，media-r2是抽帧报告恢复后的检查批次，不是用户第二版成片。final/没有新版MP4。

## 当前实现

- p5_engine.py：全局6170帧，n/30采样，按ceil的镜头边界归属分镜，不逐镜四舍五入累计。共用P4原生背景／rig和font；8场景三类实际动态。字幕从批准TXT／逐字时间读取。
- p5_part_a.py：S02–S13实际动作；S04握柄／杯倾预备、S09双手与纸同步±1px呼吸，桌面不动。S09约73%纸／手插镜到独立半身为已说明的内部匹配剪辑，metadata.internal_edit记录；独立手部的袖口坐标属于insert_screen，不冒称世界根。
- p5_part_b.py：S14–S18、S22–S28。S22单相机从颈→手→脚架；S23袖口／定时后共同入画；S25下阶腿／鞋／裙摆按真实支撑点重画；S26借木凳晾新照；S27双手从下方扶框，不再用跨图直杆；S28自带色板结束抖色，勿重复调色。
- S01、S19–S21复用已批准P4画面函数与实际原曲时钟。P5只在独立进程中临时替换背景／抑制旧字幕，再统一字幕，不修改P4文件。进程内串行绘帧；镜头可独立进程并行。
- p5_render.py：无字幕基底→按实际关键区域为每镜每行选固定版位→带字幕逐镜编码→无声视频拼接→原曲一次封装。不是逐镜AAC拼接。S09:L10在原上方带内上移10px避照片，不增加第四版位；实际仅上／下两种位置，12／24字号不变。

cache指纹含具体镜头内容、实际handler及局部函数调用图、共享绘制源、字体、字幕时间／排版等。修改_S22不会使其余九个part-B镜头失效。第一次整模块缓存到函数图的迁移以scripts/history/p5-first-base/原始冻结源证明调用图相同，核对保存PNG与metadata摘要后复用；不是只凭元数据目录命中。渲染中源码变化会终止本段；中断的目录保留，下一次验证后续做。

全片没有额外尾静帧：准确总数6170，名义205.666667秒；实际视频205.666016秒，音频205.662041秒，约3.975ms差。不要用旧版24fps或人为延长歌曲。独立SRT与批准文件字节相同。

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
