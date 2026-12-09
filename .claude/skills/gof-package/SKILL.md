---
name: gof-package
description: 包装和拼接《无尽冬日》广告素材：给图片/视频加游戏 logo（左上或右上自动避开 HUD、文字、人物）、加底部警示语（横竖版自动选择），以及拼接 A 面 + B 面 + 落版（成片 -12 LUFS）。用户要求给素材加 logo、加警示语、拼落版、拼接视频时使用。
---

# 《无尽冬日》素材包装与拼接

## 准备（一次性）

- 依赖：`python -m venv .venv`，`.venv\Scripts\python -m pip install -r requirements.txt`（Pillow、opencv-python、numpy），PATH 中要有 ffmpeg / ffprobe。
- 素材都在仓库根目录 `.素材/`（不纳入版本管理）：`logo.png`、`警示语/横版.png`、`警示语/竖版.png`、`落版/*_宽x高.mp4`。缺素材时先找用户要。

所有命令都从仓库根目录用 `.venv\Scripts\python -m gof <命令>` 运行，输出路径打印在最后一行。

## 加 logo

```
.venv\Scripts\python -m gof logo 输入文件 [-o 输出文件] [--position auto|left|right] [--scale 0.24]
```

- 素材 `.素材/logo.png`，四周透明留白会自动裁掉。
- 默认 logo 宽度 = 短边 × 0.24，边距 = 短边 × 2.5%（参考竖版广告右上角样式）。
- `auto`：对左上、右上候选区域（视频均匀抽 8 帧）计算边缘密度、文字/HUD 类高对比细节、色彩方差，选得分低（更空）的一侧，并打印两侧得分。
- 自动判断不理想时用 `--position left/right` 强制指定。
- 默认输出到 `原名_logo.扩展名`。

## 加底部警示语

```
.venv\Scripts\python -m gof disclaimer 输入文件 [-o 输出文件] [--orient auto|portrait|landscape]
```

- 支持图片（png/jpg/webp）和视频（mp4/mov 等，音频原样保留）。
- 竖版（高≥宽）用 `.素材/警示语/竖版.png`，横版用 `.素材/警示语/横版.png`，按画面宽度等比缩放后贴底。
- 默认输出到 `原名_disclaimer.扩展名`。
- 与 logo 同时使用时，先加 logo 再加警示语（互不重叠）。

## 拼接 A 面 + B 面 + 落版

```
.venv\Scripts\python -m gof concat A面 B面 [-o 输出] [--name 关键字]
.venv\Scripts\python -m gof concat --list   # 列出可用落版
```

- **拼接视频默认就是 A 面 + B 面 + 落版**，落版一定要拼；只有用户明确要求不拼落版时才加 `--no-endcard`。分辨率、帧率以 A 面为准，B 面和落版缩放补边对齐。
- 落版按 A 面横竖版筛选对应尺寸；不指定 `--name` 时随机选一个，`--name 化冰人` 按文件名关键字匹配。
- 视频以 H.264、CRF 22 编码。音频统一为 44.1 kHz 立体声，任一片段无音轨时自动补静音。
- **响度规范**：凡涉及视频拼接，成片统一为 **-12 LUFS**（真峰值 ≤ -1 dBTP），由 `gof/common.py` 的 `loudnorm` 处理。
- 默认输出到 `A面名_concat.mp4`。

## 顺序

与 logo / 警示语配合时建议：拼落版 → 加 logo → 加警示语（或先包装正片再拼落版，按需求）。
