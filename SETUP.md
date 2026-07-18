# trend_clipper

Turns one long YouTube video into several ranked, vertical, caption-burned
short clips — the kind you'd post as YouTube Shorts / Reels / TikTok.

## How it works (4 steps)

1. **Download** — pulls the video with `yt-dlp`
2. **Transcribe** — converts speech to a timestamped transcript with `whisper`
3. **Analyze** — sends the transcript to Claude, which picks the 3-8 best
   moments (strong hooks, punchlines, emotional peaks) and gives each a
   title + score
4. **Clip** — cuts those moments out, crops them to vertical 9:16, and
   burns in captions automatically

## Setup (run this on your own machine, not in a sandbox)

You need Python 3.10+ and `ffmpeg` installed on your system.

```bash
# 1. Install ffmpeg (if you don't have it)
#    Windows: https://ffmpeg.org/download.html (add to PATH)
#    Mac:     brew install ffmpeg
#    Linux:   sudo apt install ffmpeg

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Get a FREE Gemini API key from https://aistudio.google.com/app/apikey
#    and set it as an environment variable:
export GEMINI_API_KEY=AIza...          # Mac/Linux
setx GEMINI_API_KEY "AIza..."          # Windows (restart terminal after)
```

## Run it

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

First run will download the Whisper model (a few hundred MB) — this only
happens once. Output clips land in `output/<video_id>/clip_01.mp4`, etc.,
alongside a `ranking.json` explaining why each clip was picked.

Optional: pick a bigger/more accurate Whisper model (slower):

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" small
```

Force a specific spoken language instead of relying on auto-detect
(useful for Indian languages, which Whisper's smaller models sometimes
confuse with each other):

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" small te
```
(language codes: `te` Telugu, `hi` Hindi, `ta` Tamil, `kn` Kannada,
`ml` Malayalam, `en` English, etc.)

## Auto-uploading to YouTube on a schedule

Add `--upload` to also schedule-publish the finished clips straight to
your YouTube channel:

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" small te --upload
```

**Scheduling strategy** (see `pipeline/schedule.py` to customize):
- 1 clip -> evening
- 2 clips -> morning + evening
- 3 clips -> morning + afternoon + evening
- 4+ clips -> spread evenly through the day, rolling onto following days

Clips upload immediately as **private**, and YouTube itself flips each
one to public at its scheduled time — you don't need to keep your
computer running for the actual publish moment.

### One-time YouTube API setup (required before first use of `--upload`)

1. Go to **console.cloud.google.com** → create a new project (any name)
2. In the search bar, find **"YouTube Data API v3"** → click **Enable**
3. Go to **APIs & Services -> Credentials** → **Create Credentials** ->
   **OAuth client ID**
4. If prompted, configure the consent screen first (choose "External",
   fill in an app name, your email — you can leave it in "Testing" mode)
5. For Application type, choose **Desktop app** → Create
6. Click **Download JSON** on the credential you just created
7. Rename the downloaded file to `client_secret.json` and place it in
   this project's root folder (next to `main.py`)

The first time you run with `--upload`, a browser window will open
asking you to log into the Google account that owns your YouTube
channel and approve access. After that, a `token.json` is saved so you
won't need to log in again.

(model sizes, fastest to most accurate: `tiny`, `base`, `small`, `medium`, `large`)

## Important things to know

- **Copyright**: Only run this on videos you own, have permission to
  reuse, or are clipping under fair use (e.g. commentary/reaction with
  your own added value). Re-uploading someone else's content as-is can
  get your channel copyright-struck or your monetization revoked.
- **No AI can guarantee virality.** This tool surfaces *likely* strong
  moments (hooks, punchlines, emotional peaks) — the rest (thumbnail,
  title, posting time, consistency) still matters a lot.
- **Cost**: Gemini's free tier covers this easily for testing — each run makes
  one API call per video (transcript in, clip list out). Whisper runs locally
  and is free, but uses your CPU/GPU. Check current free-tier limits at
  https://ai.google.dev/pricing since Google updates these over time.

## Where to go next

- Swap the vertical crop for **smart/face-tracking crop** (detect the
  speaker's face and keep it centered) — a common upgrade over the
  center-crop this version uses.
- Add a step that calls the YouTube Data API to auto-upload clips as
  unlisted drafts for you to review before publishing.
- Wrap `main.py` in a simple `Streamlit` UI so you (or others) can run it
  without touching the command line.
