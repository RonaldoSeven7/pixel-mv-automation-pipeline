# P6 最终交付覆盖清单

2026-11-06，只读核对快照。依据 `docs/leiqiao-master-prompt-v3.md` 第18章及实际文件；用户已通过 GATE-3，凭据为 `docs/gate3-approval-20261106.json`。本清单只记录交付覆盖，不重复艺术审核，也不修改工程。下文路径均相对工程根 `D:/桌面文件/新建文件夹 (2)/泪桥_像素MV_重制版/`。父任务正在并行制作封面和最终文件，以下“缺少”表示本次检查时未发现实际文件，不代表后续仍缺少。

## 已具备，可直接引用

- **两个完整 MP4 源成片**：`render/p5-r1/current.json` 指向 `render/p5-r1/versions/0acb6b5e69558a17/mv-r1-gain19.mp4`（18,961,547字节）和 `mv-r1-original-level.mp4`（18,439,319字节）。批准凭据保存两者摘要；现有探测记录为 H.264／AAC、1920×1080、30fps、6170帧。P6可复制并核对摘要，无需重新渲染或重编码。
- **音乐分析与歌词时间轴**：`analysis/song.md`、`song-analysis.json`、`lyrics-review.md`、`word-timing.json`、批准 `lyrics.txt`／`lyrics.srt`；`analysis/p2-music/` 与 `p2-review/` 保留依据。正式影片旁已有 `render/p5-r1/versions/0acb6b5e69558a17/lyrics.srt`，可直接复制作为独立字幕，不重新识别或校时。SRT是附带交付项，第18章没有单独规定其最终文件名。
- **故事、正式分镜与镜头／转场计划**：`story/story.md`、`causal-chain.md`；`story/p4-r1/storyboard.md`、`shot-list.md`、`shots.json`、`transition-plan.md` 及 `art/p4-r1/storyboard/`；生产对应配置为 `story/p5-r1/shots.json`，实际连续性以 `story/p5-r1/continuity-actual.md` 为准。P4早期Markdown中的坐标或平移计划不能覆盖实际P5记录，不必为交付改写已批准P4。
- **人物、场景、美术、字幕与片头设计**：`ART_DIRECTION.md` 已汇总网格、调色板、角色尺度、字幕12／24px、标题A、实际摄影选择与结尾；设计板在 `art/p3-r1/characters/`、`scenes/`、`subtitles/`、`titles/`，色彩剧本为 `art/p3-r1/colour-script.json`／PNG。生产资源在 `assets/characters/`、`props/`、`titles/`、`animation/`、`scenes/p5-r1/`、`palettes/master-96.json`；各阶段manifest有文件／摘要。无需新增同内容设计或新画面。
- **完整源码、资源与可恢复渲染数据**：`scripts/` 已有绘制、逐镜渲染、字幕规划、音视频合成、审核与检查脚本；`render/p5-r1/` 保留基底／逐镜缓存、帧与字幕索引、当前版本receipt和FFmpeg命令。`HANDOFF.md` 已有本机恢复命令，音轨由完整 `song.mp3` 一次封装，两音量共用视频流。现有目录就是源码工程；第18章没有强制另做ZIP。
- **质量、版本和许可证据**：`QUALITY_REPORT.md`、`CHANGELOG.md`、`analysis/p5-review/current.json` 及其索引的媒体／动作／环境报告、网页检查、源保护和提交检查均在；四关批准凭据在 `docs/`。字体OFL与来源在 `assets/fonts/`、`assets/LICENSES.md`、`docs/p3-font-license-audit.md`。本次只确认文件与覆盖，没有独立重跑这些检查。

## 本次检查时应补齐／收束

- [ ] **正式媒体**：检查时 `final/` 为空，尚无第18章指定的 `final/泪桥_深情版_原创像素动画MV_1080P.mp4`，也无同目录原电平版本或独立SRT。将已认可影片原样复制为正式文件，原电平版另清楚命名；核对两份MP4与批准摘要一致、SRT与批准版一致。
- [ ] **封面**：检查时没有 `final/cover.png`。由父任务从已认可画面提取并确认实际PNG即可，本清单不出新图。
- [ ] **最终制作报告**：未找到独立的最终制作报告文件。应简要汇总采用的故事／美术／音乐时间依据、实际动画与合成方式、两音量、用户GATE-3接受范围、检查结果和已有局限，并链接上述现有成果；不要将自动检测写成人工全帧审阅或真人盲看。
- [ ] **最终依赖与恢复说明**：现有 `HANDOFF.md` 和 `analysis/p0-toolchain/` 有本机路径、历史版本日志和命令，未找到独立的最终依赖／恢复清单。最小补充应区分渲染所需 Python＋Pillow＋NumPy＋FFmpeg/ffprobe，与仅早期分析／网页检查所需 librosa、soundfile、faster-whisper、Node、Playwright。实际源中 `p5_render.py` 的Python路径和 `p4_render.py` 的FFmpeg路径写定D盘；音频依赖工程同级 `song.mp3`，字体依赖 `assets/fonts/Cubic_11.ttf`。需写明原始输入位置／摘要、路径恢复方式、缓存复用与单镜续做方式、必要源码／配置／资源目录。不能仅凭“文件在”声称异机恢复已经通过；无需为交付安装依赖或重渲全片。
- [ ] **根文档最终收束**：`README.md`、`PROJECT_STATUS.md`、`HANDOFF.md`、`CHANGELOG.md`、`QUALITY_REPORT.md` 和 `ART_DIRECTION.md` 均已实际存在，且已加“P6／GATE-3通过”头标；下文仍保留大量“等待GATE-3”“final为空”等历史段。最终应把当前入口、正式文件／摘要、完成状态和剩余限制写清，旧状态可留在既有 `docs/history/p5-gate3/`，避免读者把历史待审状态当成当前状态。旧 `render/p5-r1/current.json` 的 `approved:false` 属P5原始提交快照，可用新的最终交付索引／凭据解释，不必改写批准时原文件。
- [ ] **发布前提醒**：已有字体／素材来源说明和音乐许可边界；最终报告或README还应完整保留第18章要求的提醒：公开发布前由用户核查音乐使用许可（含翻唱、改编授权）、素材与字体授权及平台AI内容标识要求。此任务没有授权公开发布，本轮不执行发布。

## 最小完成判断

按批准影片原样落定两音量MP4、独立SRT和cover；补最终制作报告与准确的依赖／恢复说明；收束根文档并给出可核验的正式文件索引后，第18章所列交付范围即可由现有工程加上述必要文件覆盖。音乐分析、故事分镜、人物场景、字幕与片头规范、源代码和检查脚本均已有实际成果，可引用交付，不需要重新制作。