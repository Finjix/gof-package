"""给图片/视频加游戏 logo，自动在左上 / 右上中选择遮挡更少的一侧。

用法: python add_logo.py 输入 [-o 输出] [--position auto|left|right] [--scale 0.24]
自动判断：对候选区域（视频抽多帧）计算边缘密度 + 色彩方差 + 文字/HUD 类高对比细节，
得分越低说明越"空"（背景、雪地、人群纹理较少），logo 放在得分低的一侧。
"""
import argparse
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import default_output, is_video, media_size, overlay_image, overlay_video  # noqa: E402

# 素材：仓库根目录下的 .素材/logo.png（不纳入版本管理，需自行放置）
LOGO = Path(__file__).resolve().parents[2] / ".素材" / "logo.png"
MARGIN = 0.025  # 边距，相对短边


def logo_geometry(w, h, scale):
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.crop(logo.getbbox())  # 去掉素材四周透明留白
    lw = round(min(w, h) * scale)
    lh = round(logo.height * lw / logo.width)
    m = round(min(w, h) * MARGIN)
    return logo.resize((lw, lh), Image.LANCZOS), lw, lh, m


def sample_frames(path, n=8):
    if not is_video(path):
        return [cv2.cvtColor(np.array(Image.open(path).convert("RGB")), cv2.COLOR_RGB2BGR)]
    cap = cv2.VideoCapture(str(path))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    frames = []
    for i in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * (i + 0.5) / n))
        ok, f = cap.read()
        if ok:
            frames.append(f)
    cap.release()
    return frames


def region_score(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 80, 200).mean() / 255
    # 文字/HUD：形态学梯度提取的高对比细小结构
    grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    text_like = (grad > 60).mean()
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sat_std = hsv[..., 1].std() / 128
    return edges * 1.0 + text_like * 1.5 + sat_std * 0.5


def choose_side(path, w, h, lw, lh, m):
    # 检测区域比 logo 稍大一些，留出缓冲
    pad = m
    rw, rh = lw + 2 * pad, lh + 2 * pad
    left = right = 0.0
    frames = sample_frames(path)
    for f in frames:
        if f.shape[1] != w or f.shape[0] != h:
            f = cv2.resize(f, (w, h))
        left += region_score(f[0:rh, 0:rw])
        right += region_score(f[0:rh, w - rw:w])
    n = max(len(frames), 1)
    return ("left" if left <= right else "right"), left / n, right / n


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="加 logo（左上/右上自动选择）")
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--position", default="auto", choices=["auto", "left", "right"])
    ap.add_argument("--scale", type=float, default=0.24, help="logo 宽度占短边比例")
    a = ap.parse_args()
    out = a.output or default_output(a.input, "logo")
    w, h = media_size(a.input)
    logo, lw, lh, m = logo_geometry(w, h, a.scale)
    side = a.position
    if side == "auto":
        side, ls, rs = choose_side(a.input, w, h, lw, lh, m)
        print(f"左上得分 {ls:.3f} / 右上得分 {rs:.3f} -> {'左上' if side == 'left' else '右上'}")
    x = m if side == "left" else w - lw - m
    y = m
    if is_video(a.input):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "logo.png"
            logo.save(p)
            overlay_video(a.input, p, x, y, out)
    else:
        overlay_image(a.input, logo, x, y, out)
    print(out)


if __name__ == "__main__":
    main()
