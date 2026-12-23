# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Add a [guide to background footage, music and portrait gameplay capture](docs/backgrounds.md).
- Localize multipart narration, post captions and default hashtags for Italian, Arabic and Russian.
- Emphasize `*marked*` words in video captions without reading the markers aloud.
- Add `--tts elevenlabs` for narration with word timings derived from character alignment.
- Add `--style hype` for larger, individually highlighted words that pop from 70% to full size.
- Show a short line at the top of each video throughout playback with `--top-text`.
- Pass a folder to `--bg` to pick a random clip per part. Use `--seed` for repeatable choices.
- Position burned-in captions vertically with `--caption-y` (default stays at 62% of the video height).
- Export timed SRT subtitles alongside each video, including every part of a split story.
- Animated story mode (`--images`): one picture per scene from a folder, pollinations.ai (free) or
  OpenAI, animated with zoom / pan camera moves and cross-fades timed to the narration.
- Preview an Edge voice with `storyreel voices --preview VOICE "text"` before rendering a video.

## [0.1.0] - 2026-12-21

### Added

- `storyreel make | auto | write | demo | voices | upload-youtube` command line.
- Free Edge neural voices with exact word timings; OpenAI-compatible TTS; silent mode.
- Word-by-word highlighted captions, pop-in animation, title card and progress bar (ASS subtitles).
- Automatic splitting into parts at sentence boundaries, re-planned with the measured speaking speed.
- Background video cropped to 9:16 from a random start point, or a generated animated gradient.
- Background music ducked under the narrator.
- Post text (titles, captions, hashtags) for TikTok, Instagram Reels and YouTube Shorts.
- Optional story writing with Anthropic or any OpenAI-compatible API (incl. Ollama).
- Optional YouTube upload through the official Data API (private by default).
- Localised part texts for English, Turkish, German, Spanish, French and Portuguese.

[Unreleased]: https://github.com/z00mggwp/storyreel/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/z00mggwp/storyreel/releases/tag/v0.1.0
