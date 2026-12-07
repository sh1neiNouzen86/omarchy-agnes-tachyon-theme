# Tachyon event sounds

Three short Japanese voice clips attributed to Agnes Tachyon in *Umamusume: Pretty Derby*, voiced by **[Sumire Uesaka (上坂すみれ)](https://x.com/uesaka_official)**. `../setup-assets` downloads them from the [UMA Voice Archive](https://uma.0xcjy.top/); its [public source repository](https://github.com/0xcjy/uma-audio) describes the archive as game voice audio. The recordings are game assets, not original audio from the archive's GitHub code repository. Rights belong to their respective holders; permission to redistribute has not been verified.

| Event | Clip | Japanese | Approximate meaning | Archive source |
| --- | --- | --- | --- | --- |
| `notification` | `curious.mp3` | ふぅン…… | Hmm... | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103200/15.mp3) |
| `success` | `research.mp3` | 研究がはかどるねぇ！ | Research is going well! | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103203/0.mp3) |
| `attention` | `interesting.mp3` | ククッ、面白くなってきたねぇ。 | Heh, this is getting interesting. | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103201/0.mp3) |

## Preview and use

First run `../setup-assets` to download the clips. Requires `mpv`. With Agnes Tachyon active, run `./play-event notification`, `./play-event success`, or `./play-event attention` from this directory. Other scripts can call the same command for a matching event. The player exits silently when another theme is active, so a caller can remain installed across theme switches. A clip already playing can finish.

The theme's `../setup-assets` installs the notification hook automatically. You can also run `./notification-hook install` from this directory. This clones Omarchy's notification service, adds the hook, installs the player in `~/.local/share/agnes-tachyon/`, and restarts the shell. It skips Do Not Disturb, suppressed or fullscreen-hidden notifications, and the `suppress-sound` hint. The player checks the active theme on each event. Success and attention remain manual event mappings.

Notification sounds are batched by default: the first plays immediately, and further notifications stay silent for two seconds or until the clip finishes, whichever is longer. Popups still appear individually. To turn batching off, create `~/.config/agnes-tachyon/notification-batching` containing `off`; remove the file to turn it back on. The player requires `flock` when batching is enabled.

Run `./notification-hook remove` to remove the sound hook and player; the notification-service clone remains in place. A cloned service does not receive upstream fixes automatically. After Omarchy updates, check the clone against the packaged notification service; the installer refuses to overwrite an unrelated existing clone or patch an unrecognized service.
