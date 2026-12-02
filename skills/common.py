"""公共工具：媒体类型判断、尺寸读取、ffmpeg 叠加。"""
import json
import subprocess
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}


def is_video(path):
    ext = Path(path).suffix.lower()
    if ext in VIDEO_EXTS:
        return True
    if ext in IMAGE_EXTS:
        return False
    raise ValueError(f"不支持的文件类型: {path}")


def media_size(path):
    if not is_video(path):
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height:stream_side_data=rotation",
        "-of", "json", str(path)])
    s = json.loads(out)["streams"][0]
    w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    return (h, w) if abs(rot) % 180 == 90 else (w, h)


def default_output(src, suffix):
    p = Path(src)
    return str(p.with_name(f"{p.stem}_{suffix}{p.suffix}"))


def overlay_video(src, overlay_png, x, y, out):
    """把一张 PNG 叠加到视频 (x, y) 处，音频原样复制。"""
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(src), "-i", str(overlay_png),
        "-filter_complex", f"[0:v][1:v]overlay={x}:{y}:format=auto,format=yuv420p[v]",
        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18",
        "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(out)])


def overlay_image(src, overlay, x, y, out):
    from PIL import Image
    with Image.open(src) as im:
        base = im.convert("RGBA")
    base.alpha_composite(overlay, (x, y))
    if Path(out).suffix.lower() in {".jpg", ".jpeg"}:
        base = base.convert("RGB")
    base.save(out)
