# Good first issues

Drafts for the issue tracker. Each one is small and self-contained.

## 1. Italian, Arabic and Russian part texts

**Labels:** `good first issue`, `i18n`

Add `it`, `ar` and `ru` entries to `TEXT` in `src/storyreel/platforms.py` ("Part {n}", "Part {next} is on my
profile.", "Follow for part {next}", three popular storytime hashtags). Native speakers preferred.
Add a test like `test_post_text_per_platform`.

## 2. Caption position option `--caption-y`

**Labels:** `good first issue`, `cli`

`CaptionStyle.y` already exists (fraction of the height). Expose it as `--caption-y 0.5` in `cli.py` and
document it in the README options table.

## 3. One-word "hype" caption preset

**Labels:** `good first issue`, `captions`

Add `--style hype`: one word per caption, size 120, highlight colour on every word, stronger pop
(`\fscx70` → 100). Implement as a small dict of `CaptionStyle` presets in `captions.py`.

## 4. Export an `.srt` next to each video

**Labels:** `good first issue`, `enhancement`

Some creators upload captions separately (YouTube). Write `title-partN.srt` from the word timings
(one cue per caption chunk). Add a unit test for the timestamp format (`00:00:01,250`).

## 5. `storyreel voices` should show the sample text command

**Labels:** `good first issue`, `cli`, `docs`

After listing voices, print an example command, and add `--preview VOICE "text"` that saves
`preview.mp3` with that voice so people can compare voices quickly.

## 6. Background folder: pick a random clip

**Labels:** `good first issue`, `enhancement`

Allow `--bg folder/`: choose a random video file from the folder for each part (use the seed).

## 7. ElevenLabs voice backend

**Labels:** `help wanted`, `tts`

ElevenLabs' `with-timestamps` endpoint returns character timings. Convert them to word timings and
add `--tts elevenlabs` (key from `ELEVENLABS_API_KEY`). Mock the HTTP call in tests.

## 8. Emoji / keyword highlighting

**Labels:** `help wanted`, `captions`

Let story files mark words to emphasise, e.g. `*never*` → shown in red and slightly bigger. Strip the
markers before speaking.

## 9. Hook text overlay at the top

**Labels:** `good first issue`, `captions`

Optional `--top-text "Wait for the end 😳"`: a small line at the top for the whole video
(new ASS style + event in `build_ass`).

## 10. Docs: background and music sources

**Labels:** `good first issue`, `docs`

A `docs/backgrounds.md` page listing places with clear licences for background footage and music,
and how to record your own gameplay at 1080×1920.
