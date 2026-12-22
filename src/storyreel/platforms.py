"""Platform presets and post text (captions, titles, hashtags)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Platform:
    name: str
    #: default length of one part, in seconds (the platforms allow longer, this is what performs)
    part_seconds: int
    max_seconds: int
    caption_limit: int
    title_limit: int = 0


PLATFORMS: dict[str, Platform] = {
    "tiktok": Platform("TikTok", part_seconds=75, max_seconds=600, caption_limit=2200),
    "reels": Platform("Instagram Reels", part_seconds=75, max_seconds=180, caption_limit=2200),
    "shorts": Platform("YouTube Shorts", part_seconds=58, max_seconds=180, caption_limit=5000, title_limit=100),
}
#: "all" makes one video that fits every platform
PLATFORMS["all"] = Platform("All", part_seconds=58, max_seconds=180, caption_limit=2200, title_limit=100)

TEXT = {
    "en": {
        "part": "Part {n}",
        "outro": "Part {next} is on my profile.",
        "follow": "Follow for part {next}",
        "tags": ["storytime", "story", "fyp"],
    },
    "tr": {
        "part": "Bölüm {n}",
        "outro": "Bölüm {next} profilimde.",
        "follow": "Bölüm {next} için takip et",
        "tags": ["hikaye", "hikayezamanı", "keşfet"],
    },
    "de": {
        "part": "Teil {n}",
        "outro": "Teil {next} ist auf meinem Profil.",
        "follow": "Folge für Teil {next}",
        "tags": ["geschichte", "storytime", "fyp"],
    },
    "es": {
        "part": "Parte {n}",
        "outro": "La parte {next} está en mi perfil.",
        "follow": "Sígueme para la parte {next}",
        "tags": ["historia", "storytime", "parati"],
    },
    "fr": {
        "part": "Partie {n}",
        "outro": "La partie {next} est sur mon profil.",
        "follow": "Abonne-toi pour la partie {next}",
        "tags": ["histoire", "storytime", "pourtoi"],
    },
    "pt": {
        "part": "Parte {n}",
        "outro": "A parte {next} está no meu perfil.",
        "follow": "Me segue para a parte {next}",
        "tags": ["historia", "storytime", "fyp"],
    },
    "it": {
        "part": "Parte {n}",
        "outro": "La parte {next} è sul mio profilo.",
        "follow": "Seguimi per la parte {next}",
        "tags": ["storytime", "storie", "perte"],
    },
    "ar": {
        "part": "الجزء {n}",
        "outro": "الجزء {next} على صفحتي الشخصية.",
        "follow": "تابعني لمشاهدة الجزء {next}",
        "tags": ["قصص", "حكايات", "ستوري_تايم"],
    },
    "ru": {
        "part": "Часть {n}",
        "outro": "Часть {next} у меня в профиле.",
        "follow": "Подпишись, чтобы увидеть часть {next}",
        "tags": ["истории", "сторитайм", "рекомендации"],
    },
}


def text_for(lang: str) -> dict:
    return TEXT.get(lang.split("-")[0], TEXT["en"])


def post_text(
    title: str,
    hashtags: list[str],
    lang: str,
    part: int,
    parts: int,
    platform: str,
) -> dict[str, str]:
    """Title and caption ready to paste into each platform."""
    t = text_for(lang)
    label = f" ({t['part'].format(n=part)})" if parts > 1 else ""
    tags = []
    for x in [*hashtags, *t["tags"]]:
        x = x.lstrip("#").replace(" ", "")
        if x and x.lower() not in (y.lower() for y in tags):
            tags.append(x)
    follow = f"\n{t['follow'].format(next=part + 1)} 👀" if part < parts else ""
    out: dict[str, str] = {}
    targets = ["tiktok", "reels", "shorts"] if platform == "all" else [platform]
    for name in targets:
        p = PLATFORMS[name]
        extra = ["shorts"] if name == "shorts" else []
        hash_line = " ".join(f"#{x}" for x in [*tags, *extra][:8])
        caption = f"{title}{label}{follow}\n\n{hash_line}"
        out[f"{name}_caption"] = caption[: p.caption_limit]
        if p.title_limit:
            yt_title = f"{title}{label}"
            suffix = " #shorts"
            out[f"{name}_title"] = (
                (yt_title[: p.title_limit - len(suffix)].rstrip() + suffix) if name == "shorts" else yt_title[: p.title_limit]
            )
    out["hashtags"] = " ".join(f"#{x}" for x in tags)
    return out
