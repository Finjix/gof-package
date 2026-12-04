"""拼接 A 面 + B 面 + 落版，成片响度统一为 -12 LUFS。

用法: python concat_video.py A面 B面 [-o 输出] [--name 落版名关键字] [--no-endcard] [--list]
默认拼接 A 面 + B 面 + 落版；仅在明确要求时用 --no-endcard 不拼落版。分辨率与帧率以 A 面为准，其余片段缩放/补边对齐。
落版素材：仓库根目录 .素材/落版/*_宽x高.mp4。按 A 面横竖版筛选对应尺寸，
未指定 --name 时随机选一个。
"""
import argparse
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import AUDIO_SAMPLE_RATE, VIDEO_CRF, default_output, has_audio, loudnorm, media_size, video_fps  # noqa: E402

# 素材目录：仓库根目录下的 .素材/落版/（不纳入版本管理，需自行放置）
ENDCARDS = Path(__file__).resolve().parents[2] / ".素材" / "落版"


def list_endcards(portrait):
    res = []
    for p in sorted(ENDCARDS.glob("*.mp4")):
        m = re.search(r"_(\d+)x(\d+)$", p.stem)
        if m and (int(m[2]) >= int(m[1])) == portrait:
            res.append(p)
    return res


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="拼接 A 面 + B 面 + 落版")
    ap.add_argument("inputs", nargs="*", help="按顺序拼接的视频，如 A面 B面")
    ap.add_argument("-o", "--output")
    ap.add_argument("--name", help="落版文件名关键字，如 化冰人；不填则随机")
    ap.add_argument("--no-endcard", action="store_true", help="不拼落版（仅在明确要求时使用）")
    ap.add_argument("--list", action="store_true", help="列出可用落版")
    a = ap.parse_args()
    if a.list or not a.inputs:
        for p in sorted(ENDCARDS.glob("*.mp4")):
            print(p.name)
        return

    first = a.inputs[0]
    w, h = media_size(first)
    srcs = list(a.inputs)
    if not a.no_endcard:  # 默认一定拼落版，除非明确要求不拼
        cands = list_endcards(h >= w)
        if a.name:
            cands = [p for p in cands if a.name in p.stem]
        if not cands:
            sys.exit("没有匹配的落版素材")
        end = random.choice(cands)
        print(f"落版: {end.name}")
        srcs.append(end)
    if len(srcs) < 2:
        sys.exit("至少需要两段视频才能拼接")
    out = a.output or default_output(first, "concat")
    fps = video_fps(first)

    parts = []
    for i, src in enumerate(srcs):
        parts.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                     f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{i}]")
        if has_audio(src):
            parts.append(f"[{i}:a]aresample={AUDIO_SAMPLE_RATE},"
                         f"aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
        else:  # 无音轨时补静音，长度跟随视频
            parts.append(f"anullsrc=r={AUDIO_SAMPLE_RATE}:cl=stereo,atrim=0:{duration(src)}[a{i}]")
    pads = "".join(f"[v{i}][a{i}]" for i in range(len(srcs)))
    parts.append(f"{pads}concat=n={len(srcs)}:v=1:a=1[v][a]")
    inputs = [x for src in srcs for x in ("-i", str(src))]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "concat.mp4"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", *inputs,
            "-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-crf", VIDEO_CRF, "-preset", "medium",
            "-c:a", "aac", "-b:a", "320k", str(tmp)])
        loudnorm(tmp, out)
    print(out)


def duration(path):
    return subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(path)]).decode().strip().strip(",")


if __name__ == "__main__":
    main()
