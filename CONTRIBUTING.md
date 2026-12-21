# Contributing to storyreel

Thanks for helping! Small, focused pull requests are the easiest to review.

## Setup

```bash
git clone https://github.com/z00mggwp/storyreel
cd storyreel
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e . pytest ruff
pytest            # includes a real render with the bundled ffmpeg (no network needed)
ruff check . && ruff format --check .
storyreel demo    # needs network for the voice
```

## Good places to start

- **A new language**: add part texts and default hashtags to `TEXT` in `src/storyreel/platforms.py`,
  a default voice to `DEFAULT_VOICES` in `tts.py` and a speaking speed to `WPM_BY_LANG` in `story.py`.
  Native speakers: please check that the phrases sound natural.
- **A caption style**: new options on `CaptionStyle` in `captions.py` (with a test in `tests/test_text.py`).
- **A voice engine**: implement `synthesize(text, out) -> Speech` in `tts.py` and register it in `get_tts`.
- **Docs**: example videos made with storyreel, guides for backgrounds and music.

## Rules

- Tests must not need the network: use `SilentTTS` and backgrounds generated with ffmpeg `lavfi`.
- Do not add copyrighted stories, footage, fonts or music to the repository.
- Keep dependencies minimal; anything heavy goes behind an optional extra (`storyreel[youtube]`).
- Add a line under *Unreleased* in `CHANGELOG.md` for user-visible changes.

## Releasing (maintainers)

Bump `__version__` in `src/storyreel/__init__.py`, update `CHANGELOG.md`, tag `vX.Y.Z` and push the
tag. The release workflow builds and publishes to PyPI through trusted publishing.
