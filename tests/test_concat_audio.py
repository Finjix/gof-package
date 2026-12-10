import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


class ConcatAudioTest(unittest.TestCase):
    def test_remove_early_narration_without_moving_b(self):
        rate = 44100
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # A switches to a different tone 40 ms before the picture cut.
            for name, color, audio in [
                ("a", "red", "if(lt(t,0.96),sin(2*PI*440*t),sin(2*PI*2200*t))"),
                ("b", "blue", "sin(2*PI*880*t)"),
            ]:
                subprocess.run([
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={color}:s=64x64:r=25:d=1",
                    "-f", "lavfi", "-i", f"aevalsrc='0.3*({audio})':s={rate}:d=1",
                    "-c:v", "libx264", "-c:a", "pcm_s16le", str(root / f"{name}.mkv"),
                ], check=True)

            for name, options in [("clean", ["--a-fade-out", "0.87", "0.95"]), ("original", [])]:
                with self.subTest(name=name):
                    dest = root / f"{name}.mp4"
                    subprocess.run([
                        sys.executable, "-m", "gof", "concat", str(root / "a.mkv"), str(root / "b.mkv"),
                        "--no-endcard", *options, "-o", str(dest),
                    ], check=True, stdout=subprocess.DEVNULL)
                    data = subprocess.check_output([
                        "ffmpeg", "-v", "error", "-i", str(dest), "-map", "0:a:0",
                        "-ac", "1", "-ar", str(rate), "-f", "f32le", "-",
                    ])
                    samples = np.frombuffer(data, dtype="<f4")
                    def rms(start, end):
                        window = samples[round(start * rate):round(end * rate)]
                        return np.sqrt(np.mean(window ** 2))

                    self.assertGreater(rms(0.82, 0.86), 0.05)
                    if options:
                        self.assertLess(rms(0.965, 0.995), 0.001)
                    else:
                        self.assertGreater(rms(0.965, 0.995), 0.05)
                    # B starts at the original picture cut and keeps its last sound.
                    self.assertGreater(rms(1.001, 1.005), 0.05)
                    self.assertGreater(rms(1.97, 1.99), 0.05)
                    count = subprocess.check_output([
                        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_frames", "-of", "csv=p=0", str(dest),
                    ])
                    self.assertEqual(int(count.strip()), 50)
