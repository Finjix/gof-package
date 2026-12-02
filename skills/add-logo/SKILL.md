---
name: add-logo
description: 给《无尽冬日》广告图片/视频加游戏 logo，自动在左上或右上中选择不遮挡 HUD、UI、文字、人物的一侧。
---

# 加 logo

```bash
python skills/add-logo/add_logo.py 输入文件 [-o 输出文件] [--position auto|left|right] [--scale 0.24]
```

- 素材：`.素材/logo.png`（仓库根目录，不纳入版本管理），四周透明留白会自动裁掉。
- 默认 logo 宽度 = 短边 × 0.24，边距 = 短边 × 2.5%（参考竖版广告右上角样式）。
- `auto`：对左上、右上候选区域（视频均匀抽 8 帧）计算边缘密度、文字/HUD 类高对比细节、色彩方差，选得分低（更空）的一侧，并打印两侧得分。
- 自动判断不理想时用 `--position left/right` 强制指定。
- 与警示语同时使用时，先加 logo 再加警示语即可（互不重叠）。
