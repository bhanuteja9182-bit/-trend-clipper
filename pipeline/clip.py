"""
Step 4: Turn a (start, end) timestamp pair into a finished vertical clip.

- Cuts the segment out of the original video
- Crops/pads it to 9:16 (vertical, the format Shorts/Reels/TikTok reward)
- Burns in animated, word-highlighted captions (pipeline/captions.py) —
  the "polished edited short" look, not just static subtitle text
"""

import os
import subprocess

from pipeline.captions import build_ass


def _escape_path_for_ffmpeg_filter(path: str) -> str:
    """
    ffmpeg's filtergraph syntax treats ':', '\\', and "'" as special
    characters. On Windows, paths like C:\\Users\\... break the subtitles
    filter unless BOTH the drive-letter colon and every backslash are
    escaped.
    """
    absolute = os.path.abspath(path)
    escaped = absolute.replace("\\", "\\\\")   # escape backslashes first
    escaped = escaped.replace(":", "\\:")      # then escape the drive colon
    escaped = escaped.replace("'", "\\'")      # then any stray quotes
    return escaped


def make_vertical_clip(
    video_path: str,
    start: float,
    end: float,
    segments: list,
    out_path: str,
    burn_captions: bool = True,
):
    """
    Cuts [start, end] out of video_path, crops/pads it to 9:16, and
    optionally burns in animated word-highlighted captions.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    duration = end - start

    ass_path = out_path.rsplit(".", 1)[0] + ".ass"
    build_ass(segments, start, end, ass_path)

    # Crop to 9:16 (centers the crop), then scale up using a high-quality
    # resampling filter (lanczos) instead of the default, which looks
    # noticeably softer/blurrier.
    vf_filters = [
        "crop='min(iw,ih*9/16)':'ih':'(iw-min(iw,ih*9/16))/2':'0'",
        "scale=1080:1920:flags=lanczos",
        "setsar=1",
    ]

    if burn_captions and os.path.exists(ass_path) and os.path.getsize(ass_path) > 0:
        escaped_ass = _escape_path_for_ffmpeg_filter(ass_path)
        vf_filters.append(f"ass='{escaped_ass}'")

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start), "-i", video_path, "-t", str(duration),
        "-vf", ",".join(vf_filters),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        out_path,
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        # Surface the real ffmpeg error instead of failing silently
        raise RuntimeError(
            f"ffmpeg failed on {out_path}:\n{result.stderr.decode(errors='ignore')}"
        )
    return out_path
