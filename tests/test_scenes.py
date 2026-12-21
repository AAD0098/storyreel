from pathlib import Path

import pytest

from storyreel import RenderOptions, SilentTTS, Story, make_videos
from storyreel.ffmpeg import media_duration, run
from storyreel.scenes import FolderImages, Scene, build_scenes_command, get_images, plan_scenes, render_scenes
from storyreel.timing import estimate


def test_plan_scenes_covers_whole_video_without_gaps():
    words = estimate(" ".join(f"This is sentence number {i} in the story." for i in range(12)), wpm=160)
    total = words[-1].end + 0.6
    scenes = plan_scenes(words, total, target=5)
    assert scenes[0].start == 0 and scenes[-1].end == pytest.approx(total)
    assert all(a.end == pytest.approx(b.start) for a, b in zip(scenes, scenes[1:], strict=False))
    assert all(s.duration >= 2.5 for s in scenes)
    assert all(s.text.endswith(".") for s in scenes)  # cut at sentence ends
    assert 4 <= len(scenes) <= 12


def test_plan_scenes_long_sentence_is_cut_at_max_length():
    words = estimate(" ".join(["word"] * 120))
    scenes = plan_scenes(words, words[-1].end, target=5, max_len=8)
    assert len(scenes) > 3
    assert max(s.duration for s in scenes) < 8 + 2.5  # a short last scene may be merged


def test_plan_scenes_empty_words():
    assert plan_scenes([], 3.0) == [Scene(0.0, 3.0, "")]


def test_build_scenes_command_crossfades_at_scene_starts():
    scenes = [Scene(0, 4, "a"), Scene(4, 9, "b"), Scene(9, 12, "c")]
    args = build_scenes_command([Path("1.png"), Path("2.png"), Path("3.png")], scenes, Path("o.mp4"), width=540, height=960, fps=30, seed=1)
    graph = args[args.index("-filter_complex") + 1]
    assert graph.count("zoompan=") == 3
    assert "xfade=transition=fade:duration=0.45:offset=4.000[x1]" in graph
    assert "xfade=transition=fade:duration=0.45:offset=9.000[vout]" in graph
    assert "trim=duration=4.450[s0]" in graph and "trim=duration=3.000[s2]" in graph


def test_build_scenes_command_single_scene():
    args = build_scenes_command([Path("1.png")], [Scene(0, 3, "a")], Path("o.mp4"), width=540, height=960, fps=30)
    assert "[vout]" in args[args.index("-filter_complex") + 1]


def test_folder_images_and_errors(tmp_path):
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "a.jpg").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("x")
    src = get_images(str(tmp_path))
    assert isinstance(src, FolderImages)
    assert [src.image(i, "", tmp_path).name for i in range(3)] == ["a.jpg", "b.png", "a.jpg"]
    with pytest.raises(ValueError):
        get_images("not-a-folder-or-provider")
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ValueError):
        FolderImages(empty)


def _make_images(folder: Path, n: int) -> None:
    folder.mkdir()
    colors = ["red", "green", "blue", "orange"]
    for i in range(n):
        run(
            [
                "-f",
                "lavfi",
                "-i",
                f"color=c={colors[i % 4]}:s=300x400,drawgrid=w=50:h=50:t=4:c=white",
                "-frames:v",
                "1",
                str(folder / f"{i:02d}.png"),
            ]
        )


def test_render_scenes_duration(tmp_path):
    _make_images(tmp_path / "img", 3)
    scenes = [Scene(0, 2, "a"), Scene(2, 4.5, "b"), Scene(4.5, 6, "c")]
    out = render_scenes(sorted((tmp_path / "img").iterdir()), scenes, tmp_path / "s.mp4", width=180, height=320, fps=15, seed=3)
    assert abs(media_duration(out) - 6) < 0.3


def test_end_to_end_animated_story(tmp_path):
    _make_images(tmp_path / "img", 4)
    body = " ".join(f"Scene sentence number {i} goes here." for i in range(10))
    videos = make_videos(
        Story(title="Animated test", body=body),
        tmp_path / "out",
        tts=SilentTTS(wpm=300),
        images=FolderImages(tmp_path / "img"),
        scene_seconds=3,
        render_options=RenderOptions(width=180, height=320, fps=15, preset="ultrafast", seed=1),
    )
    assert len(videos) == 1
    assert abs(media_duration(videos[0].path) - videos[0].duration) < 0.5
