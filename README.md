# trend_clipper

**An end-to-end AI pipeline that turns a long YouTube video into ranked, ready-to-post vertical Shorts — fully automated, from source video to scheduled publish.**

Built as a learning project by a final-year CS student — first real end-to-end system combining local ML (Whisper), an LLM API (Gemini), and a third-party API (YouTube Data API v3) into one working pipeline.

## What it does

```
YouTube URL
    │
    ▼
[1] Download video + audio         (yt-dlp)
    │
    ▼
[2] Transcribe with word timestamps (OpenAI Whisper, local)
    │
    ▼
[3] AI picks the best moments       (Gemini API — hooks, punchlines, emotional peaks)
    │
    ▼
[4] Crop to 9:16 + burn in          (ffmpeg — animated word-highlighted captions)
    animated captions
    │
    ▼
[5] Schedule + auto-upload          (YouTube Data API — spread across the day)
    to YouTube
```

## Features

- 🎯 **AI-picked highlights** — an LLM reads the full transcript and identifies the segments most likely to work as standalone short-form clips, with a title and reasoning for each
- 🎬 **Auto vertical formatting** — center-crop to 9:16 with high-quality (lanczos) upscaling
- 💬 **Animated word-by-word captions** — the current spoken word highlights in real time (the style used by most professional Shorts/Reels editors), generated from Whisper's word-level timestamps
- 🌍 **Multi-language support** — auto-detects spoken language, or force a specific one (tested on English + Telugu)
- 📅 **Smart upload scheduling** — spreads multiple clips across the day (morning/afternoon/evening) rather than dumping them all at once, rolling onto following days automatically for larger batches
- 🔁 **Resilient by design** — retries on network drops, surfaces real ffmpeg errors instead of failing silently, escapes Windows file paths correctly for subtitle burning

## Tech stack

`Python` · `OpenAI Whisper` · `ffmpeg` · `Google Gemini API` · `YouTube Data API v3 (OAuth2)` · `yt-dlp`

## Setup

See [SETUP.md](./SETUP.md) for full installation and configuration instructions (ffmpeg, API keys, OAuth).

## Usage

```bash
# Basic — auto-detect language, no upload
python main.py "https://youtube.com/watch?v=VIDEO_ID"

# Force language + bigger model for better accuracy
python main.py "https://youtube.com/watch?v=VIDEO_ID" small te

# Also schedule-upload the clips to YouTube
python main.py "https://youtube.com/watch?v=VIDEO_ID" small en --upload
```

## Important: content rights

This tool is built for content you own or have explicit rights to reuse (your own recordings, or properly licensed Creative Commons video). YouTube's Content ID system actively detects and blocks unauthorized use of copyrighted footage — this project does not, and should not be used to, circumvent that.

## What I learned building this

The real learning wasn't the happy path — it was debugging real production-style issues: silent `ffmpeg` failures caused by unescaped Windows file paths, Whisper misidentifying under-resourced languages, API models being deprecated mid-project (three times), OAuth consent flows, and how YouTube's Content ID system actually behaves in practice.

## License

MIT — feel free to fork and adapt, but respect content copyright when you use it.
