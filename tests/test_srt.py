from storyreel.captions import CaptionStyle, build_srt
from storyreel.timing import Word


def test_srt_uses_chunk_boundaries_and_preserves_text():
    words = [Word("Café", 1.25, 1.5), Word("time!", 1.5, 1.75), Word("Next", 1.8, 2.0)]
    assert build_srt(words) == (
        "1\n00:00:01,250 --> 00:00:01,750\nCafé time!\n\n"
        "2\n00:00:01,800 --> 00:00:02,000\nNext\n"
    )


def test_srt_keeps_title_separate_and_honors_style():
    title = [Word("Intro", 0, 0.5)]
    words = [Word("One", 0.5, 1), Word("two", 1, 2)]
    assert build_srt(words, title_words=title).splitlines()[2] == "Intro"
    cues = build_srt(words, style=CaptionStyle(max_words=1)).split("\n\n")
    assert [cue.splitlines()[2] for cue in cues] == ["One", "two"]


def test_srt_rounds_before_splitting_hours_and_keeps_short_cues():
    assert build_srt([]) == ""
    assert build_srt([Word("Hi", 3599.9999, 3600)]) == "1\n01:00:00,000 --> 01:00:00,001\nHi\n"
