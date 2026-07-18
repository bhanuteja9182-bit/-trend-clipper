"""
Builds animated, word-by-word highlighted captions — the style you see in
polished YouTube Shorts / TikToks, where each word pops/changes color as
it's spoken, a few words on screen at a time.

We use the .ass subtitle format (not .srt) because .srt can only show
static blocks of text — .ass supports per-word color/karaoke timing,
which is what creates the "pop" effect.
"""

import os


def _ass_timestamp(seconds: float) -> str:
    """ASS format: H:MM:SS.cc (centiseconds, not milliseconds)"""
    cs = int(round((seconds - int(seconds)) * 100))
    s = int(seconds) % 60
    m = (int(seconds) // 60) % 60
    h = int(seconds) // 3600
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Arial,68,&H00FFFFFF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,2,60,60,140,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _group_words(words: list, max_words: int = 4, max_gap: float = 0.6) -> list:
    """
    Groups consecutive words into small on-screen "caption cards"
    (a few words at a time reads much better than a full sentence).
    Starts a new group on a long pause or once max_words is hit.
    """
    groups = []
    current = []
    for w in words:
        if current and (
            len(current) >= max_words or (w["start"] - current[-1]["end"]) > max_gap
        ):
            groups.append(current)
            current = []
        current.append(w)
    if current:
        groups.append(current)
    return groups


def build_ass(segments: list, clip_start: float, clip_end: float, ass_path: str):
    """
    Builds a .ass file covering only the [clip_start, clip_end] window,
    with timestamps re-based to 0, and the active word in each group
    highlighted (color change) exactly when it's spoken.
    """
    # Flatten all words that fall inside this clip's time range
    words = []
    for seg in segments:
        for w in seg.get("words", []):
            if w["end"] <= clip_start or w["start"] >= clip_end:
                continue
            words.append({
                "word": w["word"],
                "start": max(w["start"], clip_start) - clip_start,
                "end": min(w["end"], clip_end) - clip_start,
            })

    lines = [ASS_HEADER]

    if not words:
        with open(ass_path, "w", encoding="utf-8") as f:
            f.write("".join(lines))
        return

    for group in _group_words(words):
        group_start = group[0]["start"]
        group_end = group[-1]["end"]

        # One dialogue event per word within the group: same group of
        # words is shown the whole time, but the highlight color only
        # applies to whichever word is currently being spoken.
        for i, active in enumerate(group):
            parts = []
            for j, w in enumerate(group):
                text = w["word"]
                if j == i:
                    # highlighted (active) word: bold + accent color
                    parts.append(r"{\c&H00D7FF&\b1}" + text + r"{\c&HFFFFFF&\b0}")
                else:
                    parts.append(text)
            line_text = " ".join(parts)
            start = _ass_timestamp(active["start"])
            end = _ass_timestamp(active["end"])
            lines.append(
                f"Dialogue: 0,{start},{end},Caption,,0,0,0,,{line_text}\n"
            )

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write("".join(lines))
