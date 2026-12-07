# Agnes Tachyon

A dark Omarchy theme inspired by Agnes Tachyon from Uma Musume: Pretty Derby, with warm red accents, a near-black background, and cool blue highlights.

## Palette

- Background: `#0d0807`
- Foreground: `#f3e6df`
- Accent: `#e8402e`
- Selection: `#3d1a14`

## Installation

Install the theme with:

```sh
omarchy theme install https://github.com/sh1neiNouzen86/omarchy-agnes-tachyon-theme.git
```

The installer applies the theme after cloning.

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

Three game voice clips and a small event player are in [sounds/](sounds/README.md). Preview them with `sounds/play-event notification`, `sounds/play-event success`, or `sounds/play-event attention` (requires `mpv`). The theme does not automatically attach them to desktop notifications. Source and rights information is in the sounds README.

## Wallpapers

The local wallpaper candidates are excluded from Git pending verification of their redistribution permissions. See [ATTRIBUTION.md](ATTRIBUTION.md) for their sources. Add only artwork that you have permission to redistribute to `backgrounds/` before publishing.
