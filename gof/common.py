"""公共工具：媒体类型判断、尺寸读取、ffmpeg 叠加。"""
import json
import subprocess
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
# 素材目录：仓库根目录下的 .素材/（不纳入版本管理，需自行放置）
ASSETS = Path(__file__).resolve().parents[1] / ".素材"
VIDEO_CRF = "22"
AUDIO_SAMPLE_RATE = 44100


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
        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", VIDEO_CRF,
        "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(out)])


def overlay_image(src, overlay, x, y, out):
    from PIL import Image
    with Image.open(src) as im:
        base = im.convert("RGBA")
    base.alpha_composite(overlay, (x, y))
    if Path(out).suffix.lower() in {".jpg", ".jpeg"}:
        base = base.convert("RGB")
    base.save(out)


TARGET_LUFS = -12  # 涉及视频拼接时，成片统一响度
TARGET_TP = -1.0


def measure_lufs(src):
    import re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-vn", "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True,
                       encoding="utf-8", errors="ignore")
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])


def loudnorm(src, out, lufs=TARGET_LUFS):
    """把视频整体响度统一到 lufs（视频流直接复制）。

    先测量积分响度，按差值做线性增益，再用限幅器压住真峰值；
    限幅可能让响度略降，所以迭代校正，直到误差 <= 0.2 LU。
    """
    import shutil
    import tempfile
    limit = 10 ** (TARGET_TP / 20)
    gain = lufs - measure_lufs(src)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / ("norm" + Path(out).suffix)
        for _ in range(4):
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v", "-map", "0:a",
                "-c:v", "copy", "-af",
                f"volume={gain:.2f}dB,alimiter=limit={limit:.4f}:level=false:latency=true,aresample={AUDIO_SAMPLE_RATE}",
                "-c:a", "aac", "-b:a", "192k", "-ar", str(AUDIO_SAMPLE_RATE), "-movflags", "+faststart",
                str(tmp)])
            err = lufs - measure_lufs(tmp)
            if abs(err) <= 0.2:
                break
            gain += err
        shutil.move(tmp, out)


def has_audio(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
        "-of", "csv=p=0", str(path)])
    return bool(out.strip())


def video_fps(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=r_frame_rate", "-of", "csv=p=0", str(path)]).decode().strip().strip(",")
    return out or "30"
