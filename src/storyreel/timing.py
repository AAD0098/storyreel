"""Word timings and aligning TTS word events back to the original text (to keep punctuation)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class Word:
    text: str
    start: float
    end: float
    emphasized: bool = False


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold()
    return re.sub(r"[\W_]+", "", s)


def align(source: str, spoken: list[Word], lookahead: int = 4) -> list[Word]:
    """Replaces TTS word texts with the matching source tokens, so captions keep punctuation and casing.

    TTS engines drop punctuation and sometimes split one token into several words ("3.5" -> "3", "5")
    or merge several. Tokens are matched greedily by normalised prefix; a spoken word that cannot be
    matched keeps its own text and does not advance the position.
    """
    tokens = source.split()
    out: list[Word] = []
    ti = 0
    rem = ""  # unspoken remainder of the last matched token
    for w in spoken:
        nw = _norm(w.text)
        if not nw:
            continue
        if rem and rem.startswith(nw) and out:
            out[-1].end = w.end
            rem = rem[len(nw) :]
            continue
        rem = ""
        match = None
        for k in range(ti, min(ti + lookahead, len(tokens))):
            nt = _norm(tokens[k])
            if nt and (nt.startswith(nw) or nw.startswith(nt)):
                match = k
                break
        if match is None:
            out.append(Word(w.text, w.start, w.end))
            continue
        nt = _norm(tokens[match])
        if nt.startswith(nw):
            out.append(Word(tokens[match], w.start, w.end))
            rem = nt[len(nw) :]
            ti = match + 1
        else:
            # the engine merged several tokens into one word
            j, acc = match, ""
            while j < len(tokens) and nw.startswith(acc + _norm(tokens[j])):
                acc += _norm(tokens[j])
                j += 1
            out.append(Word(" ".join(tokens[match:j]), w.start, w.end))
            ti = j
    return out


def estimate(text: str, wpm: int = 160, start: float = 0.0) -> list[Word]:
    """Synthetic timings for engines without word events: proportional to word length, pauses at punctuation."""
    tokens = text.split()
    if not tokens:
        return []
    per_char = 60 / wpm / 5.2
    t = start
    out = []
    for tok in tokens:
        d = max(0.12, len(_norm(tok)) * per_char + 0.06)
        out.append(Word(tok, t, t + d))
        t += d
        if tok[-1:] in ".!?…":
            t += 0.35
        elif tok[-1:] in ",;:—":
            t += 0.15
    return out
