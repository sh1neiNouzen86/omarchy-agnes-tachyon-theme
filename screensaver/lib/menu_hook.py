#!/usr/bin/env python3
"""Point Omarchy's System > Screensaver menu row at the Tachyon screensaver.

  menu_hook.py add    [file]   add/refresh the "system.screensaver" override
  menu_hook.py remove [file]   take it out again

The default file is ~/.config/omarchy/extensions/omarchy-menu.jsonc (JSONC: // comments
allowed). The override is given every field, because a partial entry replaces the stock row
instead of merging with it, which leaves a blank-looking "system.screensaver" row.
"""
import json
import re
import sys
from pathlib import Path

STOCK = Path("/usr/share/omarchy/default/omarchy/omarchy-menu.jsonc")
DEFAULT = Path.home() / ".config/omarchy/extensions/omarchy-menu.jsonc"
KEY = "system.screensaver"
COMMENT = "  // Tachyon ASCII screensaver (tachyon-screensaver) instead of Omarchy's."
ACTION = str(Path.home() / ".local/bin/omarchy-tachyon-screensaver") + " force"


def stock_entry():
    m = re.search(r'"%s": (\{.*?\})(?:,|\s*$)' % re.escape(KEY), STOCK.read_text(), re.M)
    return json.loads(m.group(1))


def significant(lines, upto):
    """Index of the last line before `upto` that holds more than whitespace or a // comment."""
    for i in range(upto - 1, -1, -1):
        s = lines[i].strip()
        if s and not s.startswith("//"):
            return i
    return -1


def closing(lines):
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip().startswith("}"):
            return i
    sys.exit("no closing brace found")


def add(path):
    entry = stock_entry()
    entry["action"] = ACTION
    line = "  " + json.dumps(KEY) + ": " + json.dumps(entry, ensure_ascii=False, separators=(",", ":"))
    lines = path.read_text().split("\n") if path.exists() else ["{", "}"]
    existing = [i for i, l in enumerate(lines) if l.lstrip().startswith('"%s"' % KEY)]
    if existing:
        i = existing[0]
        tail = "," if lines[i].rstrip().endswith(",") else ""
        if lines[i] == line + tail:
            print("menu: already set")
            return
        lines[i] = line + tail
    else:
        end = closing(lines)
        prev = significant(lines, end)
        if prev >= 0 and lines[prev].strip() not in ("{",) and not lines[prev].rstrip().endswith((",", "{")):
            lines[prev] = lines[prev].rstrip() + ","
        lines[end:end] = ["", COMMENT, line]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    print("menu: System > Screensaver now runs the Tachyon screensaver")


def remove(path):
    if not path.exists():
        return
    lines = path.read_text().split("\n")
    keep = [l for i, l in enumerate(lines)
            if not l.lstrip().startswith('"%s"' % KEY) and l != COMMENT]
    if keep == lines:
        print("menu: nothing to remove")
        return
    end = closing(keep)
    prev = significant(keep, end)
    if prev >= 0 and keep[prev].rstrip().endswith(","):
        keep[prev] = keep[prev].rstrip()[:-1]          # no dangling comma before the closing brace
    path.write_text("\n".join(keep))
    print("menu: restored Omarchy's Screensaver row")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT
    {"add": add, "remove": remove}.get(cmd, lambda _: sys.exit(__doc__))(target)
