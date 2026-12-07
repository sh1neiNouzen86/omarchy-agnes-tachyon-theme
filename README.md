# Agnes Tachyon

A dark Omarchy theme inspired by Agnes Tachyon from Uma Musume: Pretty Derby, with warm red accents, a near-black background, and cool blue highlights.

![Agnes Tachyon theme shown on an Omarchy desktop](preview.webp)

## Palette

- Background: `#0d0807`
- Foreground: `#f3e6df`
- Accent: `#e8402e`
- Selection: `#3d1a14`

The foreground has 16.3:1 contrast against the background; the accent and palette colors each exceed 3:1. The palette and downloaded wallpapers were checked with `omarchy agent look theme` (no problems).

## Installation

Install the theme, download its wallpapers and sounds, and install the theme-set hook with one command:

```sh
omarchy theme install https://github.com/sh1neiNouzen86/omarchy-agnes-tachyon-theme.git && "$HOME/.config/omarchy/themes/agnes-tachyon/setup-assets"
```

Omarchy applies the theme after cloning. Its theme installer does not run scripts from theme repositories, so the command explicitly runs `setup-assets` after installation. If you install through the menu instead, run this once afterward:

```sh
cd ~/.config/omarchy/themes/agnes-tachyon
./setup-assets
```

The hook downloads missing files on later theme switches. Wallpapers go in `~/.config/omarchy/backgrounds/agnes-tachyon/` and sounds in `~/.local/share/agnes-tachyon/sounds/`; existing files are preserved. Downloads require `curl`, `file`, and `flock`, and need the source websites to be available. Hook errors are recorded in `~/.local/state/agnes-tachyon/assets.log`. If a download fails, run `./setup-assets` again to retry missing files.

## Optional screensaver

The complete Tachyon ASCII screensaver project is in [screensaver/](screensaver/README.md). It is installed separately from the theme:

```sh
cd ~/.config/omarchy/themes/agnes-tachyon/screensaver
make install
make run
```

To use it for idle and the System menu, run `make hook`; `make unhook` restores the standard behavior. Read the screensaver README first: hooking clones and changes the idle plugin and restarts the shell.

The source GIF and generated ASCII frames are included. The animation's original creator and redistribution terms have not yet been identified.

## Optional event sounds

Three game voice clips are downloaded by `./setup-assets`; the event player is in [sounds/](sounds/README.md). Preview them while Agnes Tachyon is active with `sounds/play-event notification`, `sounds/play-event success`, or `sounds/play-event attention` (requires `mpv`). The player stays silent when another theme is active. The theme does not automatically attach it to desktop notifications. Source and rights information is in the sounds README.

## Wallpapers

Wallpapers are downloaded from their original hosts and are not included in the repository. See [ATTRIBUTION.md](ATTRIBUTION.md) for the sources and rights note.
