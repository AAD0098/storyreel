"""Text-to-speech backends. Each returns the audio file and word timings (seconds)."""

from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import struct
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .timing import Word, align, estimate

#: Good default voices per language for Edge TTS (free, no API key).
DEFAULT_VOICES = {
    "tr": "tr-TR-AhmetNeural",
    "en": "en-US-AndrewMultilingualNeural",
    "de": "de-DE-ChristophNeural",
    "es": "es-ES-AlvaroNeural",
    "fr": "fr-FR-YvesNeural",
    "pt": "pt-BR-AntonioNeural",
    "it": "it-IT-DiegoNeural",
    "ar": "ar-SA-HamedNeural",
    "ru": "ru-RU-DmitryNeural",
    "hi": "hi-IN-MadhurNeural",
}


@dataclass
class Speech:
    audio: Path
    words: list[Word]
    duration: float


class TTS(Protocol):
    def synthesize(self, text: str, out: Path) -> Speech: ...


class EdgeTTS:
    """Microsoft Edge online voices via ``edge-tts``: free, natural, with exact word timings."""

    def __init__(self, voice: str | None = None, lang: str = "en", rate: str = "+8%", pitch: str = "+0Hz") -> None:
        self.voice = voice or DEFAULT_VOICES.get(lang.split("-")[0], DEFAULT_VOICES["en"])
        self.rate = rate
        self.pitch = pitch

    def synthesize(self, text: str, out: Path) -> Speech:
        return asyncio.run(self._run(text, Path(out).with_suffix(".mp3")))

    async def _run(self, text: str, out: Path) -> Speech:
        import edge_tts  # imported lazily so other backends work without network libraries

        com = edge_tts.Communicate(text, self.voice, rate=self.rate, pitch=self.pitch, boundary="WordBoundary")
        spoken: list[Word] = []
        with open(out, "wb") as f:
            async for chunk in com.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 1e7
                    spoken.append(Word(chunk["text"], start, start + chunk["duration"] / 1e7))
        if not spoken:
            raise RuntimeError(f"Edge TTS returned no audio for voice {self.voice!r}. Check the voice name and your connection.")
        words = align(text, spoken)
        return Speech(out, words, words[-1].end + 0.15)


class OpenAITTS:
    """OpenAI-compatible ``/audio/speech`` endpoint. No word events, so timings are estimated."""

    def __init__(
        self, voice: str = "onyx", model: str = "gpt-4o-mini-tts", base_url: str | None = None, api_key: str | None = None
    ) -> None:
        self.voice = voice
        self.model = model
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("Set OPENAI_API_KEY to use the openai voice backend.")

    def synthesize(self, text: str, out: Path) -> Speech:
        out = Path(out).with_suffix(".wav")
        body = json.dumps({"model": self.model, "voice": self.voice, "input": text, "response_format": "wav"}).encode()
        req = urllib.request.Request(
            f"{self.base_url}/audio/speech",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            out.write_bytes(r.read())
        duration = _wav_duration(out)
        words = estimate(text)
        _stretch(words, duration - 0.2)
        return Speech(out, words, duration)


def _elevenlabs_words(alignment: dict) -> list[Word]:
    chars = alignment["characters"]
    starts = alignment["character_start_times_seconds"]
    ends = alignment["character_end_times_seconds"]
    if not len(chars) == len(starts) == len(ends):
        raise ValueError("Mismatched character timings")

    words: list[Word] = []
    token: list[str] = []
    start = 0.0
    for i, char in enumerate(chars):
        if not math.isfinite(starts[i]) or not math.isfinite(ends[i]) or not 0 <= starts[i] <= ends[i]:
            raise ValueError("Invalid character timing")
        if char.isspace():
            if token:
                words.append(Word("".join(token), start, ends[i - 1]))
                token.clear()
        else:
            if not token:
                start = starts[i]
            token.append(char)
    if token:
        words.append(Word("".join(token), start, ends[-1]))
    return words


class ElevenLabsTTS:
    """Use the original character alignment to keep punctuation and written numbers."""

    def __init__(self, voice: str | None = None) -> None:
        if not voice:
            raise ValueError("Pass an ElevenLabs voice ID with --voice.")
        self.voice = voice
        self.api_key = os.environ.get("ELEVENLABS_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("Set ELEVENLABS_API_KEY to use the elevenlabs voice backend.")

    def synthesize(self, text: str, out: Path) -> Speech:
        voice = urllib.parse.quote(self.voice, safe="")
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
            data=json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode(),
            headers={"Content-Type": "application/json"},
        )
        req.add_unredirected_header("xi-api-key", self.api_key)
        with urllib.request.urlopen(req, timeout=120) as response:
            try:
                data = json.load(response)
                audio = base64.b64decode(data["audio_base64"], validate=True)
                words = _elevenlabs_words(data["alignment"])
                if not audio or not words:
                    raise ValueError("Empty speech")
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise RuntimeError("ElevenLabs returned invalid audio or character timings.") from exc

        out = Path(out).with_suffix(".mp3")
        out.write_bytes(audio)
        return Speech(out, words, words[-1].end + 0.15)


class SilentTTS:
    """Writes silence with estimated timings. For previews, tests and caption-only videos."""

    def __init__(self, wpm: int = 160) -> None:
        self.wpm = wpm

    def synthesize(self, text: str, out: Path) -> Speech:
        out = Path(out).with_suffix(".wav")
        words = estimate(text, self.wpm)
        duration = (words[-1].end if words else 0) + 0.3
        rate = 16000
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(struct.pack("<h", 0) * int(duration * rate))
        return Speech(out, words, duration)


def _wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError):
        # some servers stream WAV with a 0 length header: fall back to the byte size (24 kHz mono 16-bit)
        return max(0.0, (path.stat().st_size - 44) / (24000 * 2))


def _stretch(words: list[Word], target_end: float) -> None:
    if not words or words[-1].end <= 0 or target_end <= 0:
        return
    k = target_end / words[-1].end
    for w in words:
        w.start *= k
        w.end *= k


def get_tts(name: str, *, voice: str | None = None, lang: str = "en", rate: str = "+8%") -> TTS:
    name = name.lower()
    if name == "edge":
        return EdgeTTS(voice, lang=lang, rate=rate)
    if name == "elevenlabs":
        return ElevenLabsTTS(voice)
    if name == "openai":
        return OpenAITTS(voice or "onyx")
    if name in ("silent", "none"):
        return SilentTTS()
    raise ValueError(f"Unknown voice backend {name!r} (use edge, elevenlabs, openai or silent)")


async def _list_voices() -> list[dict]:
    import edge_tts

    return await edge_tts.list_voices()


def list_voices(lang: str | None = None) -> list[dict]:
    voices = asyncio.run(_list_voices())
    if lang:
        voices = [v for v in voices if v["Locale"].lower().startswith(lang.lower())]
    return voices
