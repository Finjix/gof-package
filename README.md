# gof-package

《无尽冬日》广告素材的包装与拼接工作流：加 logo、加底部警示语、拼接 A 面 + B 面 + 落版。

## 准备

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

另需 PATH 中的 ffmpeg / ffprobe。

素材统一放在仓库根目录 `.素材/`（`logo.png`、`警示语/横版.png`、`警示语/竖版.png`、`落版/*_宽x高.mp4`），不纳入版本管理。

## 使用

```
.venv\Scripts\python -m gof logo 输入 [-o 输出] [--position auto|left|right] [--scale 0.24]
.venv\Scripts\python -m gof disclaimer 输入 [-o 输出] [--orient auto|portrait|landscape]
.venv\Scripts\python -m gof concat A面 B面 [-o 输出] [--name 落版关键字] [--no-endcard]
.venv\Scripts\python -m gof concat --list
```

- 完整说明和各命令的使用要点见 [.claude/skills/gof-package/SKILL.md](.claude/skills/gof-package/SKILL.md)。
- 代码在 `gof/`：`common.py`（媒体尺寸、ffmpeg/PIL 叠加、响度）、`logo.py`、`disclaimer.py`、`concat.py`，入口 `cli.py`。

## 约定

- 涉及视频拼接的输出，响度统一为 -12 LUFS（`gof/common.py` 中 `loudnorm`）。视频 H.264 CRF 22，音频 44.1 kHz。
- 以 `.` 开头的文件夹（`.素材/`、`.test/`、`.venv/` 等）不纳入版本管理，`.claude/` 除外，见 `.gitignore`。
