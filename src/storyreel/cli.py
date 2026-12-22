"""Command line: ``storyreel make | auto | write | demo | voices | upload-youtube``."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__
from .captions import CAPTION_PRESETS, CaptionStyle
from .pipeline import Video, make_videos
from .platforms import PLATFORMS
from .render import Background, RenderOptions
from .scenes import DEFAULT_VISUAL_STYLE, get_images
from .story import Story, load_story
from .tts import get_tts


def _caption_position(value: str) -> float:
    message = "expected a fraction between 0 and 1"
    try:
        y = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(message) from exc
    if not 0.0 <= y <= 1.0:
        raise argparse.ArgumentTypeError(message)
    return y


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--lang", default=None, help="story language: en, tr, de, es, fr, pt ... (default: en)")
    p.add_argument("--bg", default=None, help="background video or folder (random clip per part). Default: animated gradient")
    p.add_argument("--music", default=None, help="background music file; it is ducked under the voice")
    p.add_argument("--music-volume", type=float, default=0.16)
    p.add_argument("--tts", default="edge", choices=["edge", "elevenlabs", "openai", "silent"], help="voice engine (default: edge, free)")
    p.add_argument("--voice", default=None, help="ElevenLabs voice ID or Edge voice name, see `storyreel voices --lang tr`")
    p.add_argument("--rate", default="+8%", help="speaking speed for edge voices, e.g. +15%%")
    p.add_argument("--platform", default="all", choices=list(PLATFORMS), help="length and post-text preset")
    p.add_argument("--part-seconds", type=float, default=None, help="max length of one part (default per platform)")
    p.add_argument("--out", default="out", help="output folder")
    p.add_argument("--size", default="1080x1920", help="video size WxH")
    p.add_argument("--font", default="Arial")
    p.add_argument("--caption-color", default="FFFFFF")
    p.add_argument("--highlight", default="FFE400", help="colour of the word being spoken (RRGGBB)")
    p.add_argument(
        "--caption-y",
        type=_caption_position,
        default=CaptionStyle.y,
        help="caption centre as a fraction of the video height from the top (0 to 1; default: %(default)s)",
    )
    p.add_argument("--top-text", default="", help="show a short line at the top throughout each video")
    p.add_argument("--style", choices=CAPTION_PRESETS, default="default", help="caption preset (hype: one large word at a time)")
    p.add_argument("--words-per-caption", type=int, help="override the preset's word count")
    p.add_argument("--no-upper", action="store_true", help="keep caption casing")
    p.add_argument("--no-progress-bar", action="store_true")
    p.add_argument(
        "--images",
        default=None,
        help="animated scenes instead of a background video: a folder of pictures, or generate them with openai / pollinations (free)",
    )
    p.add_argument("--visual-style", default=None, help="style added to every image prompt, e.g. 'pixar style 3d animation'")
    p.add_argument("--scene-seconds", type=float, default=5.0, help="about how long each picture stays on screen")
    p.add_argument("--seed", type=int, default=None, help="make background choices reproducible")


def _render(story: Story, a: argparse.Namespace) -> list[Video]:
    w, h = (int(x) for x in a.size.lower().split("x"))
    preset = CAPTION_PRESETS[a.style]
    style = replace(
        preset,
        font=a.font,
        color=a.caption_color,
        highlight=a.highlight,
        progress_color=a.highlight,
        uppercase=not a.no_upper,
        y=a.caption_y,
        top_text=a.top_text,
        max_words=preset.max_words if a.words_per_caption is None else a.words_per_caption,
        progress_bar=not a.no_progress_bar,
    )
    videos = make_videos(
        story,
        a.out,
        platform=a.platform,
        tts=get_tts(a.tts, voice=a.voice, lang=story.lang, rate=a.rate),
        background=Background(Path(a.bg) if a.bg else None),
        render_options=RenderOptions(width=w, height=h, music=Path(a.music) if a.music else None, music_volume=a.music_volume, seed=a.seed),
        style=style,
        part_seconds=a.part_seconds,
        images=get_images(a.images, a.seed) if a.images else None,
        visual_style=a.visual_style or DEFAULT_VISUAL_STYLE,
        scene_seconds=a.scene_seconds,
        on_progress=lambda msg: print(f"  {msg}", file=sys.stderr),
    )
    for v in videos:
        print(f"✓ {v.path}  ({v.duration:.0f}s, part {v.part}/{v.parts})")
    first = videos[0].post
    key = next((k for k in first if k.endswith("_caption")), None)
    if key:
        print(f"\nCaption ({key.split('_')[0]}):\n{first[key]}")
    print("\nPost texts for every platform are next to each video as .json")
    return videos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="storyreel", description="Turn stories into viral-style vertical videos for TikTok, Reels and Shorts."
    )
    ap.add_argument("--version", action="version", version=f"storyreel {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("make", help="make videos from a story file (.txt / .md / .json)")
    p.add_argument("story")
    _common(p)

    p = sub.add_parser("auto", help="let an LLM write an original story about TOPIC, then make the videos")
    p.add_argument("topic")
    p.add_argument("--words", type=int, default=220)
    p.add_argument("--model", default=None)
    p.add_argument("--provider", default=None, choices=["anthropic", "openai"])
    _common(p)

    p = sub.add_parser("write", help="only write a story with an LLM and save it as JSON")
    p.add_argument("topic")
    p.add_argument("--lang", default="en")
    p.add_argument("--words", type=int, default=220)
    p.add_argument("--model", default=None)
    p.add_argument("--provider", default=None, choices=["anthropic", "openai"])
    p.add_argument("-o", "--output", default=None, help="file to write (default: print)")

    p = sub.add_parser("demo", help="render a built-in sample story (no files needed)")
    _common(p)

    p = sub.add_parser("voices", help="list or preview Edge TTS voices")
    p.add_argument("--preview", nargs=2, metavar=("VOICE", "TEXT"), help="save a spoken sample to preview.mp3")
    p.add_argument("--lang", default=None, help="filter by language, e.g. tr or en-US")

    p = sub.add_parser("upload-youtube", help="upload a rendered video to YouTube (private by default)")
    p.add_argument("video")
    p.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    p.add_argument("--client-secret", default="client_secret.json")

    a = ap.parse_args(argv)

    if a.cmd == "make":
        story = load_story(a.story, lang=a.lang or "en")
        _render(story, a)
    elif a.cmd == "demo":
        from .samples import SAMPLES

        _render(SAMPLES.get(a.lang or "en", SAMPLES["en"]), a)
    elif a.cmd in ("auto", "write"):
        from .llm import write_story

        story = write_story(a.topic, lang=a.lang or "en", words=a.words, provider=a.provider, model=a.model)
        data = json.dumps(
            {"title": story.title, "hook": story.hook, "story": story.body, "hashtags": story.hashtags, "lang": story.lang},
            ensure_ascii=False,
            indent=2,
        )
        if a.cmd == "write":
            if a.output:
                Path(a.output).write_text(data, encoding="utf-8")
                print(f"✓ {a.output}")
            else:
                print(data)
        else:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            print(f"Story: {story.title}", file=sys.stderr)
            videos = _render(story, a)
            videos[0].path.with_name("story.json").write_text(data, encoding="utf-8")
    elif a.cmd == "voices":
        from tempfile import TemporaryDirectory

        from .tts import EdgeTTS, list_voices

        if a.preview:
            voice, text = a.preview
            target = Path("preview.mp3")
            # Edge streams to disk, so a failed request must not truncate the previous sample.
            with TemporaryDirectory(dir=target.parent) as folder:
                sample = Path(folder) / target.name
                EdgeTTS(voice=voice).synthesize(text, sample)
                sample.replace(target)
            print(f"Saved {target}")
            return 0

        voices = list_voices(a.lang)
        for v in voices:
            print(f"{v['ShortName']:40} {v['Gender']:7} {v['Locale']}")
        if voices:
            print(f'Example: storyreel voices --preview {voices[0]["ShortName"]} "Once upon a time..."')
        else:
            print("No matching voices found.")
    elif a.cmd == "upload-youtube":
        from .youtube import upload

        meta_path = Path(a.video).with_suffix(".json")
        post = json.loads(meta_path.read_text(encoding="utf-8"))["post"] if meta_path.exists() else {}
        title = post.get("shorts_title") or Path(a.video).stem
        url = upload(
            a.video,
            title,
            post.get("shorts_caption", ""),
            [t.lstrip("#") for t in post.get("hashtags", "").split()],
            a.privacy,
            a.client_secret,
        )
        print(f"✓ uploaded ({a.privacy}): {url}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
