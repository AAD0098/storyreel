"""Story text: parsing and splitting into parts that fit a platform's length."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

#: Default speaking speed used for estimates (words per minute, at rate +0%).
WPM = 160
#: Languages with long words are spoken with fewer words per minute.
WPM_BY_LANG = {"tr": 115, "fi": 110, "hu": 115, "de": 135, "ru": 130, "ar": 130, "en": 160, "es": 165, "pt": 160, "fr": 165, "it": 160}


def wpm_for(lang: str) -> int:
    return WPM_BY_LANG.get(lang.split("-")[0], WPM)


_SENTENCE = re.compile(r"(?<=[.!?…])\s+|(?<=[.!?…][\"'”’»)])\s+|\n{2,}")


@dataclass
class Story:
    title: str
    body: str
    hook: str = ""
    hashtags: list[str] = field(default_factory=list)
    lang: str = "en"

    @property
    def words(self) -> int:
        return len((self.hook + " " + self.body).split())

    def estimated_seconds(self, wpm: int = WPM) -> float:
        return self.words / wpm * 60


def parse_story(text: str, lang: str = "en") -> Story:
    """Parses a story file.

    Plain text: the first line is the title, the rest is the story. Optional header lines
    ``Title:``, ``Hook:``, ``Tags:`` (also ``Başlık:``, ``Kanca:``, ``Etiketler:``) and a
    Markdown ``# Title`` are understood. JSON with ``title``/``story``/``hook``/``hashtags`` works too.
    """
    stripped = text.strip()
    if stripped.startswith("{"):
        data = json.loads(stripped)
        return Story(
            title=str(data.get("title", "")).strip(),
            body=str(data.get("story") or data.get("body") or "").strip(),
            hook=str(data.get("hook", "")).strip(),
            hashtags=_tags(data.get("hashtags", [])),
            lang=str(data.get("lang", lang)),
        )

    title = hook = ""
    tags: list[str] = []
    lines = stripped.splitlines()
    body_start = 0
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(title|başlık|baslik|hook|kanca|tags|hashtags|etiketler)\s*:\s*(.*)$", line, re.I)
        if m:
            key, value = m.group(1).lower(), m.group(2).strip()
            if key in ("title", "başlık", "baslik"):
                title = value
            elif key in ("hook", "kanca"):
                hook = value
            else:
                tags = _tags(value)
            body_start = i + 1
            continue
        if not line.strip() and body_start == i:
            body_start = i + 1
            continue
        break
    rest = lines[body_start:]
    if not title and rest:
        first = rest[0].strip()
        title = re.sub(r"^#+\s*", "", first)
        rest = rest[1:]
    body = "\n".join(rest).strip()
    if not body:
        raise ValueError("The story is empty: put the title on the first line and the story below it.")
    return Story(title=title, body=body, hook=hook, hashtags=tags, lang=lang)


def load_story(path: str | Path, lang: str = "en") -> Story:
    return parse_story(Path(path).read_text(encoding="utf-8"), lang=lang)


def _tags(value: object) -> list[str]:
    items = value if isinstance(value, list) else re.split(r"[\s,]+", str(value))
    out = []
    for t in items:
        t = str(t).strip().lstrip("#")
        if t and t.lower() not in (x.lower() for x in out):
            out.append(t)
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE.split(text) if s and s.strip()]


def split_parts(body: str, max_seconds: float, wpm: int = WPM, reserve_seconds: float = 6.0) -> list[str]:
    """Splits the story at sentence boundaries so each part fits in ``max_seconds``.

    ``reserve_seconds`` leaves room for the intro ("Part 2") and the outro ("follow for part 3").
    Parts are balanced: 100 seconds with a 60 second limit gives two parts of ~50, not 60 + 40.
    """
    budget_words = max(10, int((max_seconds - reserve_seconds) / 60 * wpm))
    sents = sentences(body)
    total = sum(len(s.split()) for s in sents)
    if total <= budget_words:
        return [" ".join(sents)]
    n_parts = -(-total // budget_words)
    target = total / n_parts
    parts: list[str] = []
    cur: list[str] = []
    cur_words = 0
    for s in sents:
        w = len(s.split())
        remaining_parts = n_parts - len(parts)
        if cur and remaining_parts > 1 and (cur_words + w > budget_words or cur_words >= target):
            parts.append(" ".join(cur))
            cur, cur_words = [], 0
        cur.append(s)
        cur_words += w
    if cur:
        parts.append(" ".join(cur))
    return parts
