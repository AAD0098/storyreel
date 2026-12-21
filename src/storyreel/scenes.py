"""Animated scenes: one picture per part of the story, brought to life with slow zoom / pan
("Ken Burns") moves and cross-fades, timed to the narration.

Pictures come from a folder, or are generated per scene with an image API.
"""

from __future__ import annotations

import base64
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from . import ffmpeg
from .timing import Word

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
DEFAULT_VISUAL_STYLE = "cinematic digital illustration, dramatic lighting, rich colors, vertical composition, no text, no captions"


@dataclass
class Scene:
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return self.end - self.start


def plan_scenes(words: list[Word], duration: float, target: float = 5.0, min_len: float = 2.5, max_len: float = 9.0) -> list[Scene]:
    """Groups the narration into scenes of about ``target`` seconds, cutting at sentence ends when possible.

    Scenes cover the whole video without gaps: the first starts at 0, the last ends at ``duration``.
    """
    if not words:
        return [Scene(0.0, duration, "")]
    scenes: list[Scene] = []
    start_idx = 0
    scene_start = 0.0
    for i, w in enumerate(words):
        length = w.end - scene_start
        sentence_end = w.text[-1:] in ".!?…"
        last = i == len(words) - 1
        if last or (length >= target and sentence_end) or length >= max_len:
            nxt = words[i + 1].start if not last else duration
            if not last and nxt - scene_start < min_len:
                continue
            text = " ".join(x.text for x in words[start_idx : i + 1])
            scenes.append(Scene(scene_start, nxt if not last else duration, text))
            scene_start = nxt
            start_idx = i + 1
    # a very short last scene is merged into the previous one
    if len(scenes) > 1 and scenes[-1].duration < min_len:
        tail = scenes.pop()
        scenes[-1] = Scene(scenes[-1].start, tail.end, f"{scenes[-1].text} {tail.text}")
    return scenes


class ImageSource(Protocol):
    def image(self, index: int, prompt: str, out: Path) -> Path: ...


class FolderImages:
    """Uses the pictures in a folder in name order (repeats if there are fewer pictures than scenes)."""

    def __init__(self, folder: str | Path) -> None:
        self.files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_EXTS)
        if not self.files:
            raise ValueError(f"No images ({', '.join(sorted(IMAGE_EXTS))}) found in {folder}")

    def image(self, index: int, prompt: str, out: Path) -> Path:
        return self.files[index % len(self.files)]


class OpenAIImages:
    """OpenAI-compatible ``/images/generations`` (needs ``OPENAI_API_KEY``)."""

    def __init__(self, model: str = "gpt-image-1", size: str = "1024x1536", quality: str = "medium") -> None:
        self.model, self.size, self.quality = model, size, quality
        self.base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.key = os.environ.get("OPENAI_API_KEY", "")
        if not self.key:
            raise RuntimeError("Set OPENAI_API_KEY to generate images with OpenAI.")

    def image(self, index: int, prompt: str, out: Path) -> Path:
        body = {"model": self.model, "prompt": prompt, "size": self.size, "quality": self.quality, "n": 1}
        req = urllib.request.Request(
            f"{self.base}/images/generations",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read().decode())["data"][0]
        out = out.with_suffix(".png")
        if data.get("b64_json"):
            out.write_bytes(base64.b64decode(data["b64_json"]))
        else:
            with urllib.request.urlopen(data["url"], timeout=120) as r:
                out.write_bytes(r.read())
        return out


class PollinationsImages:
    """Free image generation through pollinations.ai. The scene text is sent to their servers.

    Without a key the free tier allows about one image every 45 seconds, so a 60 s video takes a few
    minutes; set ``POLLINATIONS_API_KEY`` for no waiting.
    """

    def __init__(self, model: str = "flux", seed: int | None = None, on_wait=None) -> None:  # type: ignore[no-untyped-def]
        self.model = model
        self.seed = seed if seed is not None else random.randint(0, 10**6)
        self.on_wait = on_wait

    def image(self, index: int, prompt: str, out: Path) -> Path:
        q = urllib.parse.urlencode({"width": 1080, "height": 1920, "nologo": "true", "model": self.model, "seed": self.seed + index})
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt[:900])}?{q}"
        headers = {"User-Agent": "storyreel"}
        key = os.environ.get("POLLINATIONS_API_KEY")
        if key:
            headers["Authorization"] = f"Bearer {key}"
        for attempt in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=300) as r:
                    out = out.with_suffix(".jpg")
                    out.write_bytes(r.read())
                return out
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")
                # the free tier allows about one image every 45 s: wait and retry
                if e.code in (402, 429, 500, 502, 503, 504) and attempt < 7:
                    m = re.search(r"[Rr]etry after (\d+)", body)
                    wait = int(m.group(1)) + 2 if m else 46
                    if self.on_wait:
                        self.on_wait(wait)
                    time.sleep(wait)
                    continue
                raise RuntimeError(f"pollinations.ai returned {e.code}: {body[:300]}") from None
        raise RuntimeError("pollinations.ai: too many retries")


def get_images(source: str, seed: int | None = None) -> ImageSource:
    if source == "openai":
        return OpenAIImages()
    if source == "pollinations":
        return PollinationsImages(seed=seed, on_wait=lambda s: print(f"  free image limit: waiting {s}s", file=sys.stderr))
    if Path(source).is_dir():
        return FolderImages(source)
    raise ValueError(f"--images must be a folder, 'openai' or 'pollinations' (got {source!r})")


def scene_prompt(scene: Scene, title: str, style: str) -> str:
    return f"{style}. Story: {title}. Scene: {scene.text}"


# ------------------------------------------------------------------ rendering

MOVES = ["zoom_in", "pan_right", "zoom_out", "pan_left", "pan_down", "zoom_in_up"]


def _zoompan(move: str, frames: int, w: int, h: int, fps: int, strength: float = 0.14) -> str:
    n = max(frames - 1, 1)
    p = f"(on/{n})"
    z0, z1 = 1.0, 1.0 + strength
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if move == "zoom_in":
        z, x, y = f"{z0}+{strength}*{p}", cx, cy
    elif move == "zoom_out":
        z, x, y = f"{z1}-{strength}*{p}", cx, cy
    elif move == "pan_right":
        z, x, y = f"{z1}", f"(iw-iw/zoom)*{p}", cy
    elif move == "pan_left":
        z, x, y = f"{z1}", f"(iw-iw/zoom)*(1-{p})", cy
    elif move == "pan_down":
        z, x, y = f"{z1}", cx, f"(ih-ih/zoom)*{p}"
    else:  # zoom_in_up
        z, x, y = f"{z0}+{strength}*{p}", cx, f"(ih-ih/zoom)*(1-{p})"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps}"


def build_scenes_command(
    images: list[Path], scenes: list[Scene], out: Path, *, width: int, height: int, fps: int, fade: float = 0.45, seed: int | None = None
) -> list[str]:
    """ffmpeg arguments that turn still images into one animated video with cross-fades."""
    assert len(images) == len(scenes) and scenes
    rnd = random.Random(seed)
    moves = MOVES[:]
    rnd.shuffle(moves)
    args: list[str] = []
    for img in images:
        args += ["-i", str(img)]
    parts = []
    n = len(scenes)
    # work at 2x resolution so the slow camera moves are smooth (zoompan rounds to whole pixels)
    big_w, big_h = width * 2, height * 2
    for i, sc in enumerate(scenes):
        length = sc.duration + (fade if i < n - 1 else 0)
        frames = max(2, round(length * fps))
        parts.append(
            f"[{i}:v]scale={big_w}:{big_h}:force_original_aspect_ratio=increase,crop={big_w}:{big_h},setsar=1,"
            f"{_zoompan(moves[i % len(moves)], frames, width, height, fps)},format=yuv420p,trim=duration={length:.3f}[s{i}]"
        )
    last = "s0"
    for k in range(1, n):
        label = f"x{k}" if k < n - 1 else "vout"
        parts.append(f"[{last}][s{k}]xfade=transition=fade:duration={fade}:offset={scenes[k].start:.3f}[{label}]")
        last = label
    graph = ";".join(parts)
    if n == 1:
        graph = graph.replace("[s0]", "[vout]")
    return [*args,
        "-filter_complex", graph,
        "-map", "[vout]",
        "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out),
    ]  # fmt: skip


def render_scenes(
    images: list[Path], scenes: list[Scene], out: Path, *, width: int, height: int, fps: int, seed: int | None = None
) -> Path:
    ffmpeg.run(build_scenes_command(images, scenes, out, width=width, height=height, fps=fps, seed=seed))
    return out
