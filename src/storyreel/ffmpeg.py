"""Finding and running ffmpeg. Uses a system ffmpeg if there is one, else the binary from imageio-ffmpeg."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def find_ffmpeg() -> str:
    env = os.environ.get("STORYREEL_FFMPEG")
    if env:
        return env
    system = shutil.which("ffmpeg")
    if system:
        return system
    try:
        import imageio_ffmpeg
    except ImportError as e:  # pragma: no cover
        raise FFmpegError("ffmpeg not found. Install ffmpeg or `pip install imageio-ffmpeg`.") from e
    exe = _bundled_exe(imageio_ffmpeg)
    return _runnable(exe)


def _bundled_exe(mod) -> str:  # type: ignore[no-untyped-def]
    try:
        return mod.get_ffmpeg_exe()
    except RuntimeError:
        # imageio-ffmpeg refuses binaries it cannot run (e.g. very long Windows paths): look for the file
        binaries = Path(mod.__file__).parent / "binaries"
        found = sorted(p for p in binaries.glob("ffmpeg*") if p.is_file())
        if not found:
            raise FFmpegError("ffmpeg not found. Install ffmpeg or set STORYREEL_FFMPEG.") from None
        return str(found[-1])


def _runnable(exe: str) -> str:
    """Windows cannot start executables with very long paths: copy it to a short cache path."""
    try:
        subprocess.run([exe, "-version"], capture_output=True, check=True)
        return exe
    except OSError:
        cache = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "storyreel"
        cache.mkdir(parents=True, exist_ok=True)
        target = cache / Path(exe).name
        if not target.exists() or target.stat().st_size != Path(exe).stat().st_size:
            shutil.copy2(exe, target)
        return str(target)


def run(args: list[str], cwd: str | Path | None = None) -> None:
    cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *args]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise FFmpegError(f"ffmpeg failed ({p.returncode}):\n{p.stderr.strip()[-2000:]}")


def media_duration(path: str | Path) -> float:
    """Duration in seconds, read from ffmpeg's banner (imageio-ffmpeg ships no ffprobe)."""
    p = subprocess.run([find_ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        raise FFmpegError(f"Could not read the duration of {path}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)
