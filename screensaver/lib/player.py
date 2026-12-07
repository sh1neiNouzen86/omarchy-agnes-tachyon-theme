#!/usr/bin/env python3
"""Tachyon ASCII screensaver.

Builds the ASCII Tachyon with one of ttfx's text effects (the same engine Omarchy's
screensaver uses), then plays the GIF's dance as ASCII frames, then dissolves and
starts over with another effect. Any key press or mouse click exits.

Run it inside a terminal; omarchy-tachyon-screensaver opens one fullscreen for it.
"""
import codecs
import fcntl
import gzip
import json
import os
import pty
import random
import select
import signal
import subprocess
import sys
import struct
import tempfile
import termios
import time
import tty
from pathlib import Path

HERE = Path(__file__).resolve().parent
DANCE_LOOPS = 2          # about 18 s of dancing between effects
GRACE = 1.5              # ignore input for this long so the launch keypress can't close it
# ttfx effects that read well on a picture rather than on a line of text.
EFFECTS = [
    "beams", "decrypt", "rain", "fireworks", "scattered", "slide", "spotlights",
    "swarm", "waves", "wipe", "expand", "middleout", "randomsequence", "synthgrid",
    "laseretch", "sweep", "unstable", "pour", "orbittingvolley", "rings", "bubbles",
    "blackhole", "burn", "slice", "spray", "smoke", "crumble", "errorcorrect",
    "binarypath", "overflow", "vhstape", "matrix", "thunderstorm",
]

ESC = "\x1b"
out = sys.stdout


def load():
    with gzip.open(HERE / "frames.json.gz", "rt") as f:
        d = json.load(f)
    cols, rows = d["cols"], d["rows"]
    frames = []
    for g, c in zip(d["glyphs"], d["colors"]):
        cells = []
        for r in range(rows):
            line = g[r]
            for x in range(cols):
                ch = line[x]
                cells.append((ch, c[(r * cols + x) * 6:(r * cols + x) * 6 + 6]) if ch != " " else None)
        frames.append(cells)
    return cols, rows, d["fps"], frames


def sgr(hexcolor):
    return "%s[38;2;%d;%d;%dm" % (ESC, int(hexcolor[0:2], 16), int(hexcolor[2:4], 16), int(hexcolor[4:6], 16))


def move(y, x):
    return "%s[%d;%dH" % (ESC, y + 1, x + 1)


def draw(cells, prev, cols, ox, oy):
    """Return the escape string that turns `prev` into `cells` (prev=None draws everything)."""
    parts = []
    last = None            # (row, col) the cursor sits at after the previous write
    for i, cell in enumerate(cells):
        if prev is not None and prev[i] == cell:
            continue
        r, c = divmod(i, cols)
        if last != (r, c):
            parts.append(move(oy + r, ox + c))
        if cell is None:
            parts.append(" ")
        else:
            parts.append(sgr(cell[1]) + cell[0])
        last = (r, c + 1)
    return "".join(parts)


class Quit(Exception):
    pass


class Input:
    def __init__(self):
        self.fd = sys.stdin.fileno()
        self.t0 = time.monotonic()

    def pending(self, timeout=0.0):
        """Wait up to `timeout`; raise Quit on any input once the grace period is over."""
        r, _, _ = select.select([self.fd], [], [], max(timeout, 0))
        if r:
            data = os.read(self.fd, 4096)
            if time.monotonic() - self.t0 > GRACE and data:
                raise Quit
        return bool(r)

    def sleep(self, seconds):
        end = time.monotonic() + seconds
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return
            self.pending(left)


class Replay:
    """Interpret ttfx's cursor-relative output and repaint it at fixed screen cells.

    ttfx draws with save/restore cursor and relative moves, so where its picture lands
    depends on the terminal. We run it in a pty sized to the picture, follow its virtual
    cursor, and write every glyph at an absolute position of our choosing instead.
    """

    def __init__(self, rows, cols, ox, oy, screen_rows, screen_cols):
        self.R, self.C, self.ox, self.oy = rows, cols, ox, oy
        self.sr, self.sc = screen_rows, screen_cols
        self.row = self.col = 0
        self.saved = (0, 0)
        self.last = None
        self.pending = ""
        self.dec = codecs.getincrementaldecoder("utf-8")("replace")

    def feed(self, data):
        s = self.pending + self.dec.decode(data)
        self.pending = ""
        parts, i, n = [], 0, len(s)
        while i < n:
            ch = s[i]
            if ch == ESC:
                if i + 1 >= n:
                    self.pending = s[i:]
                    break
                nxt = s[i + 1]
                if nxt == "[":
                    j = i + 2
                    while j < n and not ("@" <= s[j] <= "~"):
                        j += 1
                    if j >= n:
                        self.pending = s[i:]
                        break
                    self.csi(s[i + 2:j], s[j], s[i:j + 1], parts)
                    i = j + 1
                    continue
                if nxt == "7":
                    self.saved = (self.row, self.col)
                elif nxt == "8":
                    self.row, self.col = self.saved
                i += 2
                continue
            if ch == "\r":
                self.col = 0
            elif ch == "\n":
                self.row = min(self.row + 1, self.R - 1)
            elif ch >= " ":
                self.put(ch, parts)
            i += 1
        return "".join(parts)

    def csi(self, params, final, raw, parts):
        if params.startswith("?"):
            return
        nums = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else []
        n = nums[0] if nums and nums[0] else 1
        if final == "m":
            parts.append(raw)
        elif final == "A":
            self.row = max(self.row - n, 0)
        elif final == "B":
            self.row = min(self.row + n, self.R - 1)
        elif final == "C":
            self.col = min(self.col + n, self.C - 1)
        elif final == "D":
            self.col = max(self.col - n, 0)
        elif final == "G":
            self.col = min(max(n - 1, 0), self.C - 1)
        elif final in "Hf":
            self.row = min(max((nums[0] if nums and nums[0] else 1) - 1, 0), self.R - 1)
            self.col = min(max((nums[1] if len(nums) > 1 and nums[1] else 1) - 1, 0), self.C - 1)

    def put(self, ch, parts):
        y, x = self.oy + self.row, self.ox + self.col
        if self.col < self.C and 0 <= y < self.sr and 0 <= x < self.sc:
            if self.last != (self.row, self.col):
                parts.append(move(y, x))
            parts.append(ch)
            self.last = (self.row, self.col + 1)
        self.col += 1


def construct(frame0, cols, rows, ox, oy, effect, inp):
    """Let a ttfx effect assemble the first frame, drawn on the exact cells the dance uses.

    ttfx runs in a pty the size of the real screen, so its effects roam the whole screen
    the way Omarchy's do. The picture is padded to its place in that canvas; a black
    marker in the top-left cell stops ttfx trimming the blank rows above the picture.
    """
    size = os.get_terminal_size()
    live = [i for i, c in enumerate(frame0) if c is not None]
    r0, r1 = min(i // cols for i in live), max(i // cols for i in live)
    lines = [sgr("000000") + "." + ESC + "[0m"] + [""] * (oy + r0 - 1) if oy + r0 > 0 else []
    for r in range(r0, r1 + 1):
        row = [" " * ox]
        for x in range(cols):
            cell = frame0[r * cols + x]
            row.append(" " if cell is None else sgr(cell[1]) + cell[0])
        lines.append("".join(row) + ESC + "[0m")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tmp:
        tmp.write("\n".join(lines))
        path = tmp.name

    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", size.lines, size.columns, 0, 0))
    replay = Replay(size.lines, size.columns, 0, 0, size.lines, size.columns)
    out.write(ESC + "[2J" + ESC + "[H")
    out.flush()
    proc = subprocess.Popen(
        ["ttfx", "-i", path, "--existing-color-handling", "always",
         "--canvas-width", "0", "--canvas-height", "0",
         "--anchor-canvas", "nw", "--anchor-text", "nw", effect],
        stdin=subprocess.DEVNULL, stdout=slave, stderr=subprocess.DEVNULL,
        env=dict(os.environ, TERM="xterm-256color"), close_fds=True)
    os.close(slave)
    try:
        while True:
            r, _, _ = select.select([master, inp.fd], [], [], 0.05)
            if inp.fd in r:
                inp.pending(0)
            if master in r:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break
                if not data:
                    break
                out.write(replay.feed(data))
                out.flush()
            elif proc.poll() is not None:
                break
    except Quit:
        proc.kill()
        raise
    finally:
        os.close(master)
        proc.wait()
        os.unlink(path)
    out.write(ESC + "[0m" + ESC + "[?25l")
    out.flush()


def dissolve(frame, cols, rows, ox, oy, inp):
    """Blank the picture away cell by cell, like the effects that built it."""
    live = [i for i, c in enumerate(frame) if c is not None]
    random.shuffle(live)
    steps = 24
    per = max(1, len(live) // steps + 1)
    for s in range(steps):
        buf = []
        for i in live[s * per:(s + 1) * per]:
            r, c = divmod(i, cols)
            buf.append(move(oy + r, ox + c) + " ")
        out.write("".join(buf))
        out.flush()
        inp.sleep(1 / 40)


def main():
    cols, rows, fps, frames = load()
    size = os.get_terminal_size()
    too_small = size.columns < cols or size.lines < rows + 1
    ox = (size.columns - cols) // 2
    oy = max((size.lines - 1 - rows) // 2, 0)

    inp = Input()
    old = termios.tcgetattr(inp.fd)
    tty.setcbreak(inp.fd)
    out.write(ESC + "[?25l" + ESC + "[?1000h")      # hide cursor, report mouse clicks
    out.flush()
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: (_ for _ in ()).throw(Quit))
    # Per-frame diffs; the last one turns the final frame back into the first.
    diffs = [draw(frames[i], frames[i - 1], cols, ox, oy) for i in range(len(frames))]
    # Windows on every monitor share TACHYON_SEED, so they play the same effects in the same order.
    seed = os.environ.get("TACHYON_SEED")
    if seed:
        random.seed(seed)
    order = EFFECTS[:]
    random.shuffle(order)
    forced = os.environ.get("TACHYON_EFFECT")
    try:
        if too_small:
            # A monitor she doesn't fit on still goes black with the others, and still closes on input.
            out.write(ESC + "[2J")
            out.flush()
            while True:
                inp.sleep(1)
        n = 0
        while True:
            effect = forced or order[n % len(order)]
            n += 1
            construct(frames[0], cols, rows, ox, oy, effect, inp)
            out.write(draw(frames[0], None, cols, ox, oy))      # same cells; makes sure nothing is stale
            out.flush()
            tick = 1.0 / fps
            nxt = time.monotonic()
            for loop in range(DANCE_LOOPS):
                for i in range(len(frames)):
                    out.write(diffs[i])
                    out.flush()
                    nxt += tick
                    inp.pending(nxt - time.monotonic())
            dissolve(frames[-1], cols, rows, ox, oy, inp)
    except (Quit, KeyboardInterrupt):
        pass
    finally:
        try:
            out.write(ESC + "[?1000l" + ESC + "[?25h" + ESC + "[0m" + ESC + "[2J" + ESC + "[H")
            out.flush()
            termios.tcsetattr(inp.fd, termios.TCSADRAIN, old)
        except (OSError, termios.error):
            pass                      # the window is already gone


if __name__ == "__main__":
    main()
