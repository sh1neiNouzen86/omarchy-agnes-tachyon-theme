# Tachyon event sounds

Three short Japanese voice clips attributed to Agnes Tachyon in *Umamusume: Pretty Derby*, voiced by **[Sumire Uesaka (上坂すみれ)](https://x.com/uesaka_official)**. `../setup-assets` downloads them from the [UMA Voice Archive](https://uma.0xcjy.top/); its [public source repository](https://github.com/0xcjy/uma-audio) describes the archive as game voice audio. The recordings are game assets, not original audio from the archive's GitHub code repository. Rights belong to their respective holders; permission to redistribute has not been verified.

| Event | Clip | Japanese | Approximate meaning | Archive source |
| --- | --- | --- | --- | --- |
| `notification` | `curious.mp3` | ふぅン…… | Hmm... | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103200/15.mp3) |
| `success` | `research.mp3` | 研究がはかどるねぇ！ | Research is going well! | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103203/0.mp3) |
| `attention` | `interesting.mp3` | ククッ、面白くなってきたねぇ。 | Heh, this is getting interesting. | [audio](https://uma.0xcjy.top/data/audio/1032/character_system_text/1032/snd_voi_outgame_103201/0.mp3) |

## Preview and use

First run `../setup-assets` to download the clips. Requires `mpv`. With Agnes Tachyon active, run `./play-event notification`, `./play-event success`, or `./play-event attention` from this directory. Other scripts can call the same command for a matching event. The player exits silently when another theme is active, so a caller can remain installed across theme switches. A clip already playing can finish.

This is an opt-in event mapping, not an automatic notification integration. Installing the theme does not connect it to Omarchy's notification daemon or change desktop settings. A notification integration still needs to respect notification silencing and sound-suppression hints before calling the player.
