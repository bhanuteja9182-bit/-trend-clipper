"""
Step 3: The "AI brain" of the tool — now using Google Gemini
(has a free tier, good for learning/testing without paying).

We give Gemini the full timestamped transcript and ask it to find
segments that have the ingredients of a trending Short: a strong hook,
an emotional peak, a punchline, a surprising fact, or a cliffhanger.

Get a free API key at: https://aistudio.google.com/app/apikey
"""

import os
import json
import google.generativeai as genai

MODEL = "gemini-3.5-flash"  # current free-tier model as of mid-2026

SYSTEM_PROMPT = """You are an expert short-form video editor who has produced
hundreds of viral YouTube Shorts / Reels / TikToks. You are given a full
timestamped transcript of a long-form YouTube video.

Your job: identify the segments most likely to perform well as standalone
short vertical clips (15-60 seconds each). Look for:
- A strong hook in the first 1-2 seconds of the segment
- Emotional peaks (funny, shocking, inspiring, controversial)
- Self-contained stories or punchlines that make sense without extra context
- Quotable / surprising statements
- Natural cliffhangers or curiosity gaps

Rules:
- Only choose segments that make sense on their own, without needing the
  rest of the video for context.
- Prefer 15-60 second clips. Merge adjacent transcript segments if needed
  to hit a natural start/end point (start on a clean sentence, end on one).
- Return between 3 and 8 candidate clips, ranked best first.
- For each clip, give a punchy title (under 60 characters, YouTube Shorts
  style) and a one-line reason it could perform well.
- Respond ONLY with valid JSON, no other text, no markdown fences, matching
  this schema:

{
  "clips": [
    {
      "rank": 1,
      "start": 123.4,
      "end": 168.9,
      "title": "He didn't expect THIS reply",
      "reason": "Sharp punchline with a clean setup and payoff",
      "score": 9
    }
  ]
}
"""


def find_best_clips(transcript_segments: list, api_key: str | None = None) -> list:
    genai.configure(api_key=api_key or os.environ.get("GEMINI_API_KEY"))
    model = genai.GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    transcript_text = "\n".join(
        f"[{seg['start']:.1f}-{seg['end']:.1f}] {seg['text']}"
        for seg in transcript_segments
    )

    response = model.generate_content(
        transcript_text,
        generation_config={"response_mime_type": "application/json"},
    )

    raw = response.text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()

    data = json.loads(raw)
    return data["clips"]


if __name__ == "__main__":
    import sys

    transcript_path = sys.argv[1]
    with open(transcript_path) as f:
        transcript = json.load(f)

    clips = find_best_clips(transcript["segments"])
    out_path = transcript_path.rsplit("_transcript.json", 1)[0] + "_clips.json"
    with open(out_path, "w") as f:
        json.dump(clips, f, indent=2)

    print(f"Found {len(clips)} candidate clips. Saved to {out_path}")
    for c in clips:
        print(f"  #{c['rank']} [{c['start']}-{c['end']}] {c['title']} (score {c['score']})")
