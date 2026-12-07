#!/usr/bin/env python3
"""Make Omarchy's idle service start the Tachyon screensaver instead of its own.

  idle_hook.py add      clone omarchy.idle to ~/.config/omarchy/plugins/$USER.idle and patch it
  idle_hook.py remove   remove that clone; the built-in omarchy.idle comes back

Omarchy's idle service hard-codes `omarchy-launch-screensaver` (start) and a pkill of
/usr/lib/omarchy-screensaver (dismiss). Cloning is the supported way to change that: the clone
survives updates, but it stops receiving upstream fixes to the idle service.

The shell keeps the idle service loaded across plugin reloads (a reload must not drop the lock
screen), so saving the file or toggling the plugin does NOT replace the running code: idle would
keep launching Omarchy's screensaver. Only a shell restart loads the edit, so `add` restarts it
whenever it changed something.
"""
import getpass
import subprocess
import sys
import time
from pathlib import Path

PLUGIN_ID = f"{getpass.getuser()}.idle"
SERVICE = Path.home() / ".config/omarchy/plugins" / PLUGIN_ID / "Service.qml"

# Opening or closing a window makes Hyprland report input activity (measured: ~40-90 ms after the
# window maps, for any window, with no input device touched). Omarchy's own screensaver is a layer
# surface and never hit this. Ours is a window, so right after launch the main idle monitor says
# "active" and, with a 150 s timeout, cannot say anything else; the stock launch-grace check then reads
# that as "user returned" and kills the screensaver after 3 s. This monitor has a short timeout
# instead: once it has been quiet for a moment (the windows are up) any input wakes it.
RETURN_MONITOR = """\
  IdleMonitor {
    id: returnMonitor
    enabled: root.idleEnabled && root.idledThisCycle && root.screensaverStartedThisCycle
    timeout: 1
    respectInhibitors: false
    property bool quiet: false
    onEnabledChanged: quiet = false
    onIsIdleChanged: {
      if (!enabled) return            // switching it off reports "not idle"; that is not the user
      if (isIdle) { quiet = true; return }
      if (quiet) { quiet = false; root.userReturned() }
    }
  }

"""

# omarchy-system-lock only stops Omarchy's own screensaver binary. Ours is a window that would still
# be on screen after unlocking.
STOP_ON_LOCK = """\
    // The tachyon screensaver is a window: stop it before locking, omarchy-system-lock only stops Omarchy's.
    screensaverStopProcess.running = true
"""

EDITS = [
    (' == \\"true\\" ]] || omarchy-launch-screensaver")',
     ' == \\"true\\" ]] || \\"$HOME/.local/bin/omarchy-tachyon-screensaver\\"")'),
    ('["pkill", "-f", "[/]usr/lib/omarchy-screensaver/omarchy-screensaver"]',
     '["pkill", "-f", "^foot .*--app-id=tachyon-screensaver"]'),
    # the 3 s launch grace: judge "user came back" by the short-timeout monitor, not the main one
    ("if (root.idleEnabled && root.idledThisCycle && root.screensaverStartedThisCycle && !idleMonitor.isIdle) root.userReturned()",
     "if (root.idleEnabled && root.idledThisCycle && root.screensaverStartedThisCycle && !returnMonitor.isIdle) root.userReturned()",
     "!returnMonitor.isIdle) root.userReturned()"),
    ("  Timer {\n    id: idleMonitorRearmTimer",
     RETURN_MONITOR + "  Timer {\n    id: idleMonitorRearmTimer",
     "id: returnMonitor"),
    ('    runProcess(lockProcess, "lock", "omarchy-system-lock")',
     STOP_ON_LOCK + '    runProcess(lockProcess, "lock", "omarchy-system-lock")',
     "The tachyon screensaver is a window: stop it before locking"),
]


def run(*cmd):
    return subprocess.run(cmd, check=True)


def add():
    fresh = not SERVICE.exists()
    if fresh:
        run("omarchy", "plugin", "clone", "omarchy.idle")

    text = SERVICE.read_text()
    changed = 0
    for old, new, *marker in EDITS:
        if (marker[0] if marker else new) in text:
            continue
        if text.count(old) != 1:
            sys.exit(f"{SERVICE}: expected exactly one match for {old!r}; "
                     "the idle service changed upstream, so re-clone it (make unhook, then make hook)")
        text = text.replace(old, new)
        changed += 1
    if changed:
        SERVICE.write_text(text)          # saving reloads the plugin, so only write when needed
    print(f"idle: {PLUGIN_ID} {changed} edit(s) applied" if changed else f"idle: {PLUGIN_ID} already patched")

    if fresh or changed:
        print("idle: restarting the Omarchy shell so the idle service reloads (the bar blinks for a second)...")
        run("omarchy", "restart", "shell")
        time.sleep(3)
    status = subprocess.run(["omarchy-shell", "idle", "status"], capture_output=True, text=True)
    if status.returncode == 0:
        print("idle status:", status.stdout.strip())


def remove():
    if not SERVICE.parent.exists():
        print("idle: no clone to remove")
        return
    run("omarchy", "plugin", "remove", PLUGIN_ID, "--yes")
    print("idle: restarting the Omarchy shell so the built-in idle service loads...")
    run("omarchy", "restart", "shell")


if __name__ == "__main__":
    {"add": add, "remove": remove}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
