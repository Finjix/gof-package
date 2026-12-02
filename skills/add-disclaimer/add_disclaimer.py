"""给图片/视频底部加广告警示语。

用法: python add_disclaimer.py 输入 [-o 输出] [--orient auto|portrait|landscape]
横竖版按输入宽高比自动选择；警示语素材按输入宽度等比缩放、贴底放置。
"""
import argparse
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import default_output, is_video, media_size, overlay_image, overlay_video  # noqa: E402

# 素材目录：仓库根目录下的 .素材/（不纳入版本管理，需自行放置）
ASSETS = Path(__file__).resolve().parents[2] / ".素材" / "警示语"
FILES = {"portrait": "竖版.png", "landscape": "横版.png"}


def build_overlay(w, h, orient="auto"):
    if orient == "auto":
        orient = "portrait" if h >= w else "landscape"
    tpl = Image.open(ASSETS / FILES[orient]).convert("RGBA")
    # 素材是整帧透明底，文字在底部；按宽度缩放后贴底
    scale = w / tpl.width
    tpl = tpl.resize((w, round(tpl.height * scale)), Image.LANCZOS)
    # 只保留文字所在区域，避免高度超出画面
    bbox = tpl.getbbox()
    top = max(0, bbox[1] - 4) if bbox else 0
    tpl = tpl.crop((0, top, w, tpl.height))
    y = h - tpl.height
    if y < 0:
        tpl = tpl.crop((0, -y, w, tpl.height + 0))
        y = 0
    return tpl, 0, y


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="加底部警示语")
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--orient", default="auto", choices=["auto", "portrait", "landscape"])
    a = ap.parse_args()
    out = a.output or default_output(a.input, "disclaimer")
    w, h = media_size(a.input)
    ov, x, y = build_overlay(w, h, a.orient)
    if is_video(a.input):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ov.png"
            ov.save(p)
            overlay_video(a.input, p, x, y, out)
    else:
        overlay_image(a.input, ov, x, y, out)
    print(out)


if __name__ == "__main__":
    main()
