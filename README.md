# gof-package

《无尽冬日》广告素材的包装与拼接工作流：加 logo、加底部警示语、拼接 A 面 + B 面 + 落版。

## 准备

运行环境和依赖都用系统级的，不建虚拟环境：

```
python -m pip install -r requirements.txt
```

另需系统 PATH 中的 ffmpeg / ffprobe。

素材统一放在仓库根目录 `.素材/`（`logo.png`、`警示语/横版.png`、`警示语/竖版.png`、`落版/*_宽x高.mp4`），不纳入版本管理。

## 使用

```
python -m gof logo 输入 [-o 输出] [--position auto|left|right] [--scale 0.24]
python -m gof disclaimer 输入 [-o 输出] [--orient auto|portrait|landscape]
python -m gof concat A面 B面 [-o 输出] [--name 落版关键字] [--no-endcard]
python -m gof concat --list
```

- A 面 → B 面 → 落版默认音画同步硬切，不加定格、淡入或淡出。逐条试听接点，确保末字完整、旧解说没有漏入。仅在明确要求 A 面淡出时使用 `--a-fade-out START END`。
- 完整说明和各命令的使用要点见 [.claude/skills/gof-package/SKILL.md](.claude/skills/gof-package/SKILL.md)。
- 代码在 `gof/`：`common.py`（媒体尺寸、ffmpeg/PIL 叠加、响度）、`logo.py`、`disclaimer.py`、`concat.py`，入口 `cli.py`。

## 约定

- 拼接输出为 H.264 CRF 22，音频 44.1 kHz。全片静音时保留静音。有声成片按编码后的实测值校正到 -12 ± 0.2 LUFS，真峰值 ≤ -1 dBTP。校正 16 次仍未达标时，命令返回非零退出码并报告实测值，不写入或覆盖目标文件。
- 以 `.` 开头的文件夹（`.素材/`、`.test/` 等）不纳入版本管理，`.claude/` 除外，见 `.gitignore`。
