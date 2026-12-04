---
name: add-endcard
description: 拼接《无尽冬日》广告视频的 A 面 + B 面 + 落版（落版从 .素材/落版 中按横竖版随机或指定），成片响度统一为 -12 LUFS。
---

# 拼接 A 面 + B 面 + 落版

```bash
python skills/add-endcard/add_endcard.py A面 B面 [-o 输出] [--name 关键字]
python skills/add-endcard/add_endcard.py --list   # 列出可用落版
```

- 按参数顺序拼接 A 面、B 面，最后接落版；只给一个视频时就是“正片 + 落版”。分辨率、帧率以 A 面为准，B 面和落版缩放补边对齐。
- 素材：仓库根目录 `.素材/落版/*_宽x高.mp4`（不纳入版本管理），按 A 面横竖版筛选对应尺寸。
- 不指定 `--name` 时随机选一个；`--name 化冰人` 按文件名关键字匹配。
- 音频统一 48kHz 立体声；任一片段无音轨时自动补静音。
- **响度规范**：凡涉及视频拼接，成片统一为 **-12 LUFS**（真峰值 ≤ -1 dBTP），由 `common.loudnorm` 处理。
- 与 logo / 警示语配合时建议顺序：拼落版 → 加 logo → 加警示语（或先包装正片再拼落版，按需求）。
