import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gof.common import measure_loudness


class LoudnessTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "clip.mp4"
        self.out = Path(folder.name) / "result.mp4"

    def concat(self, audio):
        audio_args = ["-an"] if audio is None else [
            "-f", "lavfi", "-i", audio, "-c:a", "aac", "-b:a", "320k", "-ac", "2",
        ]
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=320x240:r=25:d=1",
            *audio_args, "-c:v", "libx264", str(self.src),
        ], check=True)
        return subprocess.run([
            sys.executable, "-m", "gof", "concat", str(self.src), str(self.src),
            "--no-endcard", "-o", str(self.out),
        ], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def test_no_audio_tracks(self):
        result = self.concat(None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(measure_loudness(self.out)[1], float("-inf"))

    def test_silent_audio_tracks(self):
        result = self.concat("anullsrc=r=44100:cl=stereo:d=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(measure_loudness(self.out)[1], float("-inf"))

    def test_45ms_tone_uses_available_headroom(self):
        result = self.concat("aevalsrc='if(lt(abs(t-0.5),0.0225),0.4*sin(2*PI*1000*t),0)':s=44100:d=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        level, peak = measure_loudness(self.out)
        self.assertAlmostEqual(level, -12, delta=0.2)
        self.assertLessEqual(peak, -1)

    def test_6ms_tone_fails_without_overwriting_output(self):
        self.out.write_bytes(b"previous output")
        result = self.concat("aevalsrc='if(lt(abs(t-0.5),0.003),0.4*sin(2*PI*1000*t),0)':s=44100:d=1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("LUFS", result.stderr)
        self.assertIn("dBTP", result.stderr)
        self.assertNotIn(str(self.out), result.stdout)
        self.assertEqual(self.out.read_bytes(), b"previous output")
