"""
Step 2: Turn audio into a timestamped transcript using Whisper.

Whisper gives us "segments" — chunks of speech with start/end times.
That's exactly what we need to later say "clip from 124.5s to 158.2s".
"""

import whisper


_model_cache = {}


def get_model(size: str = "base"):
    """
    Whisper model sizes (speed vs accuracy tradeoff):
      tiny   - fastest, least accurate
      base   - good default for a first working version
      small / medium / large - better accuracy, slower, more RAM/GPU needed
    """
    if size not in _model_cache:
        _model_cache[size] = whisper.load_model(size)
    return _model_cache[size]


def transcribe(audio_path: str, model_size: str = "base", language: str | None = None) -> dict:
    model = get_model(model_size)
    # word_timestamps=True gives per-word start/end times, which is what
    # lets us build TikTok/Shorts-style word-by-word highlighted captions
    # instead of one static block of text per sentence.
    #
    # language: pass an ISO code (e.g. "te" for Telugu, "hi" for Hindi,
    # "ta" for Tamil) to force it. Whisper's auto-detect can confuse
    # under-resourced Indian languages with each other (e.g. transcribing
    # Telugu audio as Tamil script) — forcing the language fixes this.
    result = model.transcribe(
        audio_path, verbose=False, word_timestamps=True, language=language
    )

    segments = []
    for seg in result["segments"]:
        words = [
            {
                "word": w["word"].strip(),
                "start": round(w["start"], 2),
                "end": round(w["end"], 2),
            }
            for w in seg.get("words", [])
        ]
        segments.append({
            "start": round(seg["start"], 2),
            "end": round(seg["end"], 2),
            "text": seg["text"].strip(),
            "words": words,
        })

    return {
        "language": result.get("language"),
        "full_text": result["text"].strip(),
        "segments": segments,
    }


if __name__ == "__main__":
    import sys
    import json

    audio_path = sys.argv[1]
    data = transcribe(audio_path)
    out_path = audio_path.rsplit(".", 1)[0] + "_transcript.json"
    with open(out_path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Transcript saved to {out_path} ({len(data['segments'])} segments)")
