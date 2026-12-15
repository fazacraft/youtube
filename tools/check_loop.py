"""Check that rendered stairs videos follow the Shorts rules: 12 s, 1080x1920, 30 fps and a
seamless loop (the last frame flows into the first, the audio wraps without a click).

  uv run --python 3.12 --with numpy --with pillow python -I tools/check_loop.py SLUG [SLUG ...]
  uv run ... tools/check_loop.py SLUG --seconds 4      # only when the user allowed another length

Video seam: mean |last frame - first frame| must not exceed the largest step between
neighbouring frames inside the loop. Audio seam: the jump from the last sample to the first
must not exceed the 99th percentile of sample-to-sample steps. Exit code 1 if anything fails.
"""
import argparse
import glob
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
         "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = (int(x) for x in video["r_frame_rate"].split("/"))
    return float(info["format"]["duration"]), video["width"], video["height"], num / den


def check(slug, seconds):
    problems = []
    frames = sorted(glob.glob(str(HERE / f"frames_{slug}" / "f_*.png")))
    if not frames:
        return [f"frames_{slug}/ is empty"]

    def frame(i):
        return np.asarray(Image.open(frames[i])).astype(float)

    steps = [np.abs(frame(i) - frame(i + 1)).mean() for i in range(0, len(frames) - 1, 9)]
    seam = np.abs(frame(-1) - frame(0)).mean()
    if seam > max(steps) * 1.05:
        problems.append(f"video seam {seam:.1f} > largest neighbour step {max(steps):.1f}")

    with wave.open(str(HERE / f"{slug}.wav")) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(float)
    p99 = np.percentile(np.abs(np.diff(x, axis=0)), 99)
    jump = np.abs(x[0] - x[-1]).max()
    if jump > p99:
        problems.append(f"audio seam {jump:.0f} > p99 step {p99:.0f}")

    duration, width, height, fps = probe(HERE / f"{slug}_stairs.mp4")
    if abs(duration - seconds) > 0.05:
        problems.append(f"duration {duration:.2f} s, expected {seconds} s")
    if (width, height) != (1080, 1920) or round(fps) != 30:
        problems.append(f"format {width}x{height} @ {fps:g} fps, expected 1080x1920 @ 30")
    if len(frames) != round(seconds * 30):
        problems.append(f"{len(frames)} frames, expected {round(seconds * 30)}")

    print(f"{slug}: {len(frames)} frames, {duration:.2f} s | neighbour median {np.median(steps):.1f} "
          f"max {max(steps):.1f} | seam {seam:.1f} | audio p99 {p99:.0f} seam {jump:.0f} | "
          + ("OK" if not problems else "FAIL: " + "; ".join(problems)))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--seconds", type=float, default=12.0)
    args = ap.parse_args()
    failed = [s for s in args.slugs if check(s, args.seconds)]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
