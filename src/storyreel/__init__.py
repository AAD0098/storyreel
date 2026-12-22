"""storyreel — turn stories into viral-style vertical videos for TikTok, Instagram Reels and YouTube Shorts."""

__version__ = "0.1.0"

from .captions import CaptionStyle, build_ass, chunk_words
from .pipeline import Video, make_videos
from .platforms import PLATFORMS, post_text
from .render import Background, RenderOptions, render
from .scenes import FolderImages, OpenAIImages, PollinationsImages, Scene, plan_scenes
from .story import Story, load_story, parse_story, split_parts
from .timing import Word, align
from .tts import EdgeTTS, ElevenLabsTTS, OpenAITTS, SilentTTS, get_tts

__all__ = [
    "Background",
    "CaptionStyle",
    "EdgeTTS",
    "ElevenLabsTTS",
    "FolderImages",
    "OpenAIImages",
    "PollinationsImages",
    "Scene",
    "OpenAITTS",
    "PLATFORMS",
    "RenderOptions",
    "SilentTTS",
    "Story",
    "Video",
    "Word",
    "__version__",
    "align",
    "build_ass",
    "chunk_words",
    "get_tts",
    "load_story",
    "make_videos",
    "parse_story",
    "plan_scenes",
    "post_text",
    "render",
    "split_parts",
]
