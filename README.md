# Pixel MV Automation Pipeline（像素动画 MV 自动化生产管线）

面向原创像素风音乐视频的 Python 自动化制作与校验工程（仅公开管线代码、配置与分析文档，约 **7,018 SLOC** / 424 个函数）。

> **English Overview**: A Python automation pipeline (~7,018 SLOC across `scripts/`, `analysis/`, and `story/`) for music-beat alignment, storyboard planning, continuity validation, pixel-art rendering orchestration, and multi-stage QA checks.

## 管线流程 / Pipeline

```mermaid
flowchart LR
    AUD["Audio Analysis (analysis/p2-music)"] --> ALN["Beat & Lyric Alignment (p2-alignment)"]
    ALN --> STY["Storyboard & Continuity (story/)"]
    STY --> RND["Pixel Scene Render Scripts (scripts/)"]
    RND --> QA["Visual & Preservation Checks (analysis/)"]
```

## 目录结构

- `scripts/`（60 个脚本）：音频差异检测、参考帧分析、渲染编排、校验与辅助工具
- `analysis/`（173 个文件）：音频响度、节拍对齐、分镜审校与元数据记录（含 13.44 MB `base-probe/metadata.json`）
- `story/`（24 个文件）：镜头表（`shot-list.md`）、因果链与连续性校验脚本
- 根目录历史记录：`ART_DIRECTION.md`、`CHANGELOG.md`、`PROJECT_STATUS.md`、`QUALITY_REPORT.md`、`HANDOFF.md`

## 协作说明、已知局限与待补充材料

- 本项目包含 **AI 辅助协同制作与脚本生成**；为尊重音乐/画面版权与控制仓库体积，已排除所有 `.mp4`/`.wav`/`.flac`/`.png`/`.jpg` 音视频成品与渲染帧。
- 部分工具探测脚本（如 `analysis/p0-toolchain/probe_toolchain.py`）含本地 Windows 运行库路径默认值，迁移运行前需按本地 FFmpeg/Python 环境调整。
- 尚未附带统一的 `requirements.txt` 与跨平台一键复现入口。
- **展示材料待补充**：精简依赖清单 `requirements.txt` 及原创低体积像素分镜静帧示意图（不含受版权保护的歌曲/MV 原片）。

## 后续展望 / Future Work

- 移除或压缩 13.44 MB 探测 JSON 以进一步瘦身仓库。
- 梳理核心依赖并补齐 `requirements.txt` 与 CLI 使用文档。
- 将内部阶段审批记录归档至 `docs/history/`，保持根目录简洁。
