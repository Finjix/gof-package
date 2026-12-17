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
LUFS_TOLERANCE = 0.2
MAX_NORM_PASSES = 16


def measure_loudness(src):
    """返回积分响度 (LUFS) 和真峰值 (dBTP)，全静音的峰值为 -inf。"""
    import re
    r = subprocess.run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-vn",
        "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-",
    ], check=True, capture_output=True, encoding="utf-8", errors="replace")
    summary = r.stderr.rpartition("Summary:")[-1]
    level = re.search(r"\bI:\s+(\S+) LUFS", summary)
    peak = re.search(r"\bPeak:\s+(\S+) dBFS", summary)
    if not level or not peak:
        raise RuntimeError(f"无法读取 {src} 的响度和真峰值")
    return float(level[1]), float(peak[1])


def measure_lufs(src):
    return measure_loudness(src)[0]


def loudnorm(src, out, lufs=TARGET_LUFS):
    """把视频整体响度统一到 lufs、真峰值不超过 TARGET_TP（视频流直接复制）。

    在 4 倍过采样上限幅，根据 AAC 编码后的实测值调整增益和门限。
    全静音时仅重新封装。有声成片未达标时保留原输出文件并报错。
    """
    import shutil
    import tempfile
    level, peak = measure_loudness(src)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / ("norm" + Path(out).suffix)
        if peak == float("-inf"):
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v", "-map", "0:a",
                "-c", "copy", "-movflags", "+faststart", str(tmp)])
            shutil.move(tmp, out)
            return

        ceiling = TARGET_TP
        gain = lufs - level
        for _ in range(MAX_NORM_PASSES):
            limit = 10 ** (ceiling / 20)
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v", "-map", "0:a",
                "-c:v", "copy", "-af",
                f"volume={gain:.2f}dB,aresample={AUDIO_SAMPLE_RATE * 4},"
                f"alimiter=limit={limit:.4f}:attack=1:level=false:latency=true,aresample={AUDIO_SAMPLE_RATE}",
                "-c:a", "aac", "-b:a", "192k", "-ar", str(AUDIO_SAMPLE_RATE), "-movflags", "+faststart",
                str(tmp)])
            level, peak = measure_loudness(tmp)
            if abs(lufs - level) <= LUFS_TOLERANCE and peak <= TARGET_TP:
                shutil.move(tmp, out)
                return
            gain += lufs - level
            if peak > TARGET_TP:
                ceiling -= peak - TARGET_TP + 0.1
            elif level < lufs - LUFS_TOLERANCE and peak < TARGET_TP - 0.1:
                # 编码后的峰值有余量时，允许回升此前压低的门限。
                ceiling = min(TARGET_TP, ceiling + min(lufs - level, TARGET_TP - peak - 0.1))

        raise RuntimeError(
            f"{out} 响度校正 {MAX_NORM_PASSES} 次后仍未达标，"
            f"实测 {level:.1f} LUFS、{peak:.1f} dBTP，"
            f"目标 {lufs} ± {LUFS_TOLERANCE} LUFS、真峰值 ≤ {TARGET_TP} dBTP"
        )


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
