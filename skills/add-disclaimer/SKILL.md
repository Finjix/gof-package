---
name: add-disclaimer
description: 给《无尽冬日》广告图片/视频底部加警示语（"广告创意仅供参考…"）。横竖版按宽高比自动选择。
---

# 加底部警示语

```bash
python skills/add-disclaimer/add_disclaimer.py 输入文件 [-o 输出文件] [--orient auto|portrait|landscape]
```

- 支持图片（png/jpg/webp）和视频（mp4/mov 等，音频原样保留）。
- 竖版（高≥宽）用 `assets/portrait.png`，横版用 `assets/landscape.png`，按画面宽度等比缩放后贴底。
- 默认输出到 `原名_disclaimer.扩展名`。
