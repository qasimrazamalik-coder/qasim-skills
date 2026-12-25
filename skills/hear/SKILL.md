---
name: hear
description: Listen to audio or video with the hear CLI - transcribe speech (99 languages, word timing, speaker labels, subtitles), a timeline of sound events, find a sound by describing it, or read music (tempo, meter, beats, key, loudness). Use whenever a task needs to know what is said, who says it, what happens in the sound, or what a piece of music is. Triggers - "transcribe", "subtitles", "srt", "who is speaking", "what do they say", "translate this video", "find the explosion", "when does the dog bark", "sound events", "what key", "BPM", "tempo", "LUFS", "loudness".
allowed-tools: Bash(hear:*)
---

# hear: listen to audio or video

`hear` takes anything ffmpeg opens, video included. If it isn't on PATH, it's the `hear` script at
the root of this repo (`hear.cmd` on Windows; install: `README.md`). An NVIDIA GPU makes it fast;
without one it runs on the CPU, much slower. **Read `README.md` before the
first call:** it has every flag, the measured results behind the defaults, and the failure modes.

## Route

| Task | Command |
|---|---|
| What is said → subtitles, transcript, word timing | `hear transcribe <file> -l <iso>` |
| …and who said it | add `--speakers` |
| …with speech buried under music or effects | add `--isolate` (runs `stemsep cinema` first) |
| …in English, from any language | add `--translate` |
| What sounds happen when (527 AudioSet classes) | `hear events <file> --ignore Speech Music` |
| Where is a sound I can describe | `hear find <file> "glass breaking" "dog barking"` |
| Tempo, meter, beats, key, loudness | `hear music <file>` |

## Pick the right tool first

- **A video that already has captions, and text is all you need:** fetch the captions (for
  example `yt-dlp --write-subs --skip-download`). No download of the media, no GPU.
- **The dialogue as audio** (not text): use [stemsep](https://github.com/badwolf-ro/stemsep)
  (`stemsep cinema`). `hear` reads audio; it doesn't produce stems.
- **Song lyrics timed word by word:** use [songmap](https://github.com/badwolf-ro/songmap). It
  aligns a lyric sheet to the separated vocal; a plain transcript of a full mix loses sung lines.

## Rules that decide whether the output is right

- **Always pass `-l` when you know the language.** Whisper detects from the first 30 s only,
  so a music intro or an English opening mislabels the whole file.
- **Engine stays `whisper` for Romanian.** `-e qwen` measured clearly worse there (lost
  diacritics, misheard words). Try it for Chinese, English or sung lyrics.
- **Don't force a speaker count you don't know.** `--num-speakers 2` on a mostly one-voice clip
  split that voice in two.
- **`--isolate` is a trade-off.** It can recover words masked by music or effects and can lose
  lines shouted over them. Skip it on clean speech.
- **`find`: read `score`, not `z`.** Under about 0.1 the sound is probably not there; `z` only
  says how far a window stands out from the rest of the file.
- **`events`:** `-t 0.3` is a sane floor. AudioSet has a fixed list of 527 labels; for anything
  outside it, use `find`.
- **Where output goes:** `transcribe` writes `<name>.srt/.vtt/.json/.txt` **next to the input**
  unless `-o DIR`. Point `-o` at a scratch folder when the input's folder isn't yours to write
  into.
- **`--context` is for names and rare words,** not whole passages of expected text.

## The Hugging Face token

Only `--speakers` needs it. `hear` reads `HF_TOKEN` from the environment, else from `.env` next to
`hear.py` (git-ignored). If it's missing, tell the person to add it as `README.md` explains.
**Never print the token, never put it on a command line, and never write it anywhere except
`.env`.**
