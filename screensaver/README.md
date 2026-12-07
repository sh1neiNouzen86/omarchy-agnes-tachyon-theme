# tachyon-screensaver

An ASCII screensaver for Omarchy: Agnes Tachyon is assembled out of colored text by one of
[ttfx](https://github.com/ChrisBuilds/terminaltexteffects)'s effects (the engine Omarchy's own
screensaver uses), then dances in ASCII exactly like the source GIF, dissolves, and starts over
with a different effect. Any key or mouse click exits.

```
effect (random of 33)  ->  dance x2 (~6 s)  ->  dissolve  ->  next effect ...
```

## Everything is `make`

```bash
make help            # list the targets
make install         # launcher -> ~/.local/bin, player + frames -> ~/.local/share/tachyon-ascii
make run             # try it now (EFFECT=beams to pin an effect)
make hook            # once: use it on idle and from the menu instead of Omarchy's
```

| Target | What |
| --- | --- |
| `make deps` | Check the runtime tools: `foot ttfx hyprctl jq python3 awk flock pgrep pkill` |
| `make check` | Syntax-check the launcher and the Python files |
| `make frames` | Rebuild `lib/frames.json.gz` from the GIF (`ROWS=72`, `GIF=...`). Creates `.venv` with numpy on first use; needs `ffmpeg` |
| `make install` | Install the launcher and the player + frames. Warns if the frames are older than `build.py` or the GIF |
| `make hook` | Idle and the System > Screensaver menu row start this instead of Omarchy's (restarts the shell if it changed anything) |
| `make unhook` | Undo `hook`: Omarchy's own screensaver and menu row come back |
| `make restart-shell` | Restart the Omarchy shell (loads edits to the idle service) |
| `make run` | Start it now on every monitor |
| `make status` | Is the install current, is idle hooked, what did idle last launch |
| `make uninstall` | `unhook`, then remove the installed files |
| `make clean` | Remove `.venv` and caches |

What to run after a change:

| You changed | Run |
| --- | --- |
| `lib/player.py` or `bin/omarchy-tachyon-screensaver` | `make install` (each launch reads the installed copy; nothing to reload) |
| `lib/build.py`, the GIF, or `ROWS` | `make frames install` |
| the idle patch (`lib/idle_hook.py`) | `make hook` (it restarts the shell itself) |
| the menu override (`lib/menu_hook.py`) | `make hook` |

`omarchy toggle screensaver` (off) is honoured; `omarchy-tachyon-screensaver force` starts it anyway.

## Use it in place of Omarchy's screensaver (idle and menu)

Omarchy's idle service (`omarchy.idle`) hard-codes `omarchy-launch-screensaver` to start the
screensaver and a `pkill` of `/usr/lib/omarchy-screensaver` to dismiss it when you come back
without touching a key (mouse movement, media keys). `make hook` clones the service with
`omarchy plugin clone omarchy.idle` into `~/.config/omarchy/plugins/$USER.idle` and patches it
(`lib/idle_hook.py`). Timing is unchanged: `idle.screensaver` and `idle.lock` in
`~/.config/omarchy/shell.json`.

The patch is five edits, not two, because Omarchy's screensaver is a layer surface and this one is a
window:

| Edit | Why |
| --- | --- |
| launch `omarchy-tachyon-screensaver` | instead of `omarchy-launch-screensaver` |
| dismiss with `pkill` of the foot windows | instead of Omarchy's binary |
| a short-timeout `IdleMonitor` (`returnMonitor`) decides "the user came back" | **Hyprland reports input activity whenever any window opens or closes** (measured 40-90 ms after a window maps, with no input device touched). The main monitor therefore flips to "active" right after launch and, with a 150 s timeout, can say nothing more; the stock 3 s launch-grace check read that as "user returned" and killed the screensaver after 3 s. The short monitor goes quiet once the windows are up (~1 s), after which any input wakes it |
| the grace check asks `returnMonitor`, not the main monitor | same reason |
| stop the windows before `omarchy-system-lock` | that script only kills Omarchy's screensaver binary, so ours would still be on screen after unlocking |

Things to know:

- **Stay-awake blocks it.** With `stay-awake` on (`omarchy-shell idle status` shows
  `"stayAwake": true`) the idle service does nothing at all, screensaver and lock included.
- The clone stops receiving upstream changes to the idle service. `idle_hook.py` refuses to patch if
  the two lines it expects are gone, so after an Omarchy update run `make unhook hook` to re-clone.
- The System > Screensaver menu row (`SUPER+ESC`) is overridden in
  `~/.config/omarchy/extensions/omarchy-menu.jsonc`. The override carries every field (icon, label,
  action): a partial `{"action": ...}` replaces the stock row instead of merging with it and the
  menu shows the bare id `system.screensaver`.
- Omarchy's Appearance > Branding > Screensaver rows still edit *its* screensaver text; they don't
  affect this one.
- **Edits to the idle service need a shell restart.** The shell keeps `idle` (and `lock`, `polkit`)
  loaded across plugin hot-reloads so a reload can't drop the lock screen. Saving the file or
  toggling the plugin therefore leaves the old code running, and idle keeps launching Omarchy's
  screensaver on top of this one. `make hook` restarts the shell itself when it changes something
  (it refuses while the session is locked); `make restart-shell` forces it.
- **Check what idle actually does** after the next idle period with `make status`: the last
  `screensaver` lines must end in `omarchy-tachyon-screensaver`, not `omarchy-launch-screensaver`.
  The launcher logs to the journal (`journalctl --user -t tachyon-screensaver`): `start`, `opened N
  window(s)`, `a window closed`, or `exit: <reason>` when it bails out early (toggled off, another
  supervisor, windows already up). A healthy unattended cycle in the idle log is `process-start`,
  `idle-monitor: active` + `screensaver cycle remains armed` (that is the window opening, expected),
  and then nothing until you return or the lock timer fires.

## Monitors

One fullscreen foot window per active monitor, placed with Hyprland's Lua dispatcher
(`hl.dsp.exec_cmd(cmd, { monitor = ..., fullscreen = true })`; the old `exec [rules]` syntax is gone
in 0.57). The font is sized per monitor so about 80 rows fit, and all windows share a seed so they
play the same effects in the same order. The launcher stays alive as a supervisor: a key press or
click in any window closes all of them and focus returns to the monitor you were on. A monitor too
small for her goes black but still closes with the rest.

Tested with the built-in panel plus a temporary virtual output (`hyprctl output create headless`);
not yet on a physical second display.

## Layout

| Path | What |
| --- | --- |
| `Makefile` | The one entry point (see above) |
| `bin/omarchy-tachyon-screensaver` | Supervisor: opens a fullscreen foot window on every monitor (font sized per monitor so ~80 rows fit), runs the player in each, closes them all together |
| `lib/player.py` | Effect, dance and dissolve loop. Stdlib only |
| `lib/build.py` | GIF to ASCII frames (needs numpy). Writes `frames.json.gz` |
| `lib/frames.json.gz` | Prebuilt: 90 frames, 103x72 cells, 30 fps |
| `lib/agnes_tachyon_dance.gif` | Source animation |
| `lib/idle_hook.py` | Clones `omarchy.idle` and points it at this screensaver (`add` / `remove`) |
| `lib/menu_hook.py` | Adds/removes the System > Screensaver menu override in `omarchy-menu.jsonc` |
| `extras/omarchy-gif-screensaver` | First attempt: the plain GIF fullscreen via mpv with a blurred fill |

## How it works

**build.py.** The GIF's backdrop is flat (white wall over a grey floor), so anything that differs
from the backdrop colour of its row is the character. The one-pixel antialiased seam between wall
and floor is character only where the rows above and below it are. Antialiasing also leaves a pale
halo where the character meets the wall (a few percent hair blended into white); left in, it draws
a ring of bright glyphs around the hair, so pale pixels touching the wall are peeled off
(`PALE`, `PEEL_PASSES`). Each frame is then cropped to the character's bounding box, reduced to a
cell grid (`CELL_ASPECT` is the terminal cell's height over width), and each cell gets a glyph from
luminance (`.:-=+*#%@`) and the cell's mean colour, gamma lifted and quantised to 32 levels so few
cells change between frames.

**player.py.** Per-frame diffs are drawn with absolute cursor moves. For the build phase ttfx runs
in a pty the size of the screen and its output is *interpreted*: ttfx draws with save/restore
cursor and relative moves, so where its picture lands depends on the terminal. `Replay` follows
ttfx's virtual cursor and repaints every glyph at fixed screen cells, which makes the end of the
effect line up with the first dance frame. ttfx trims blank rows above the input, so the input
starts with a black `.` marker in the top-left cell to keep the picture's vertical position.

## Swap the animation

```bash
make frames install GIF=path/to/other.gif ROWS=72
```

A different GIF needs its backdrop colours set in `build.py` (`wall`, `floor`, `horizon`). A flat
backdrop works best.

## Known limits

- Tuned on one machine: 2560x1600 at scale 1.25, foot, Hyprland. `CELL_ASPECT = 2.5` matches
  foot at `pixelsize=11`; other fonts or scales will stretch her a little.
- The figure is 72 rows; the launcher targets 80 rows. A smaller screen needs a lower `ROWS`.
- Colours are the GIF's own, lifted for a black background, so skin and hair read muted.

## Ideas

- Package it as a proper Omarchy shell plugin instead of a patched clone of `omarchy.idle`, so it keeps receiving upstream idle fixes
- Edge-aware glyph choice so the face and coat outlines read sharper
