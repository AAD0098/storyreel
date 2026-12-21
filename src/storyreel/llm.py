"""Optional: let an LLM write an original story. Anthropic or any OpenAI-compatible API (OpenAI, Groq, OpenRouter, Ollama...)."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from .story import Story, _tags

LANG_NAMES = {"tr": "Turkish", "en": "English", "de": "German", "es": "Spanish", "fr": "French", "pt": "Portuguese", "it": "Italian"}

PROMPT = """Write an ORIGINAL short story for a vertical video (TikTok / Reels / Shorts), narrated in the first person.

Topic or idea: {topic}
Language: {lang}
Length: about {words} words.

Rules:
- The first sentence is the hook: it must make people stop scrolling (a surprising fact, a question, stakes).
- Short sentences that sound natural when read aloud. No emojis, no stage directions, no headings.
- Build tension and end with a twist or a satisfying payoff.
- Completely fictional: no real private people, no real company accusations, nothing copied.
- Suitable for all audiences on social platforms.

Answer with JSON only:
{{"title": "a curiosity-gap title, max 70 chars", "hook": "first sentence", "story": "the rest of the story", "hashtags": ["5 relevant hashtags without #"]}}"""


class LLMError(RuntimeError):
    pass


def _post(url: str, headers: dict[str, str], body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise LLMError(f"{url} returned {e.code}: {e.read().decode(errors='replace')[:500]}") from None


def complete(prompt: str, provider: str | None = None, model: str | None = None) -> str:
    provider = provider or (
        "anthropic"
        if os.environ.get("ANTHROPIC_API_KEY")
        else "openai"
        if os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL")
        else ""
    )
    model = model or os.environ.get("STORYREEL_MODEL")
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            raise LLMError("Set ANTHROPIC_API_KEY.")
        data = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model or "claude-haiku-5-5", "max_tokens": 2000, "messages": [{"role": "user", "content": prompt}]},
        )
        return "".join(b.get("text", "") for b in data.get("content", []))
    if provider == "openai":
        base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        key = os.environ.get("OPENAI_API_KEY", "")
        data = _post(
            f"{base}/chat/completions",
            {"Authorization": f"Bearer {key}"} if key else {},
            {"model": model or "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}], "temperature": 0.9},
        )
        return data["choices"][0]["message"]["content"]
    raise LLMError(
        "No LLM configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY "
        "(or OPENAI_BASE_URL=http://localhost:11434/v1 for a local Ollama), or write the story yourself."
    )


def parse_json_reply(text: str) -> dict:
    """Extracts the JSON object from a model reply (tolerates code fences and prose around it)."""
    text = re.sub(r"```(?:json)?", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError(f"The model did not return JSON: {text[:200]!r}")
    return json.loads(text[start : end + 1])


def write_story(topic: str, lang: str = "en", words: int = 220, provider: str | None = None, model: str | None = None) -> Story:
    reply = complete(PROMPT.format(topic=topic, lang=LANG_NAMES.get(lang, lang), words=words), provider, model)
    data = parse_json_reply(reply)
    body = str(data.get("story") or data.get("body") or "").strip()
    if not body:
        raise LLMError("The model returned an empty story.")
    return Story(
        title=str(data.get("title", topic)).strip(),
        hook=str(data.get("hook", "")).strip(),
        body=body,
        hashtags=_tags(data.get("hashtags", [])),
        lang=lang,
    )
