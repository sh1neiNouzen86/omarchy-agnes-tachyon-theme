#!/usr/bin/env python3
"""Convert the Agnes Tachyon dance GIF into colored ASCII frames.

Run with the venv python (needs numpy):
  make frames   (or: .venv/bin/python lib/build.py [gif] [rows])

Writes frames.json.gz next to this script: {cols, rows, fps, glyphs[], colors[]}
glyphs[i] is a list of `rows` strings of `cols` characters (' ' = background),
colors[i] is one hex string, 6 hex digits per cell, row-major.
"""
import gzip
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
GIF = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "agnes_tachyon_dance.gif"
ROWS = int(sys.argv[2]) if len(sys.argv) > 2 else 72
CELL_ASPECT = 2.5          # terminal cell height / width (JetBrains Mono, foot, pixelsize 11)
COVERAGE = 0.38            # fraction of a cell that must be character, not backdrop
# dense -> light. Chosen so mid-tones (hair, sweater) still read as solid texture.
RAMP = ".:-=+*#%@"

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
     "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(GIF)],
    capture_output=True, text=True, check=True).stdout.strip().split(",")
W, H = int(probe[0]), int(probe[1])
num, den = probe[2].split("/")
FPS = round(int(num) / int(den))

raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(GIF), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
    capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
N = len(frames)

# The GIF backdrop is flat: a white wall over a grey floor. Anything that differs from
# the backdrop colour of its own row is the character.
wall = np.array([254, 254, 252])
floor = np.array([149, 151, 148])
horizon = next(y for y in range(H) if abs(int(frames[0][y, 5].sum()) - int(floor.sum())) < 12)
bg = np.zeros((H, 3), np.int16)
bg[:horizon] = wall
bg[horizon:] = floor
tol = 7
fg = np.abs(frames - bg[None, :, None, :]).max(3) > tol
# The seam between wall and floor is one antialiased row of blended colour. It is
# character only where the rows directly above and below it are.
seam = horizon - 1
fg[:, seam] = fg[:, seam - 1] & fg[:, seam + 1]

# Antialiasing also leaves a pale halo where the character meets the white wall: pixels that are
# mostly wall with a little hair or coat blended in. Kept, they become a ring of bright glyphs
# around the hair. Peel pale pixels that touch the backdrop, PEEL_PASSES times. Only against the
# wall: on the floor a dark leg beside grey is not a blend, it is just darker.
PALE = 165            # luminance above this counts as pale (a ~45% blend of hair into white)
PEEL_PASSES = 3
lum = 0.2126 * frames[..., 0] + 0.7152 * frames[..., 1] + 0.0722 * frames[..., 2]
pale = (lum > PALE) & (np.arange(H) < seam)[None, :, None]
for _ in range(PEEL_PASSES):
    backdrop = ~fg
    touching = np.zeros_like(fg)
    touching[:, 1:, :] |= backdrop[:, :-1, :]
    touching[:, :-1, :] |= backdrop[:, 1:, :]
    touching[:, :, 1:] |= backdrop[:, :, :-1]
    touching[:, :, :-1] |= backdrop[:, :, 1:]
    fg &= ~(pale & touching)

# Bounding box of the character, ignoring stray specks.
colsum, rowsum = fg.sum((0, 1)), fg.sum((0, 2))
xs = np.where(colsum > N * 2)[0]
ys = np.where(rowsum > N * 2)[0]
x0, x1 = xs.min() - 6, xs.max() + 7
y0, y1 = ys.min() - 4, ys.max() + 5
x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
ch, cw = y1 - y0, x1 - x0
COLS = int(round(cw / ch * ROWS * CELL_ASPECT))

ye = np.linspace(0, ch, ROWS + 1).astype(int)
xe = np.linspace(0, cw, COLS + 1).astype(int)


def reduce_blocks(a):
    """Sum a (ch, cw, ...) array into (ROWS, COLS, ...) blocks."""
    a = np.add.reduceat(a, ye[:-1], axis=0)
    return np.add.reduceat(a, xe[:-1], axis=1)


area = np.diff(ye)[:, None] * np.diff(xe)[None, :]
glyphs, colors = [], []
for i in range(N):
    m = fg[i, y0:y1, x0:x1]
    rgb = frames[i, y0:y1, x0:x1].astype(np.float64)
    cover = reduce_blocks(m.astype(np.float64)) / area
    wsum = reduce_blocks(m[..., None] * rgb)
    cnt = np.maximum(reduce_blocks(m.astype(np.float64)), 1)
    mean = wsum / cnt[..., None]
    on = cover >= COVERAGE

    lum = (0.2126 * mean[..., 0] + 0.7152 * mean[..., 1] + 0.0722 * mean[..., 2]) / 255
    idx = np.clip((lum ** 0.55 * len(RAMP)).astype(int), 0, len(RAMP) - 1)

    # Lift dark colours so they stay readable on a black screen, keeping their hue.
    # Gamma lifts mid-tones too (hair, skin), then a floor on the brightest channel.
    mean = 255 * (mean / 255) ** 0.8
    peak = mean.max(2, keepdims=True)
    gain = np.where(peak < 150, 150 / np.maximum(peak, 1), 1.0)
    # Quantise to 32 levels per channel: far fewer cells change between frames.
    shown = (np.clip(mean * gain, 0, 247).astype(np.uint8) // 8) * 8 + 4

    rows_txt, hexes = [], []
    for r in range(ROWS):
        rows_txt.append("".join(RAMP[idx[r, c]] if on[r, c] else " " for c in range(COLS)))
        hexes.append("".join("%02x%02x%02x" % tuple(shown[r, c]) if on[r, c] else "000000" for c in range(COLS)))
    glyphs.append(rows_txt)
    colors.append("".join(hexes))

out = {"cols": COLS, "rows": ROWS, "fps": FPS, "glyphs": glyphs, "colors": colors}
with gzip.open(HERE / "frames.json.gz", "wt", compresslevel=9) as f:
    json.dump(out, f, separators=(",", ":"))
print(f"{N} frames, {COLS}x{ROWS} cells, {FPS} fps, crop x{x0}-{x1} y{y0}-{y1}, horizon y{horizon}")
print("\n".join(glyphs[0]))
