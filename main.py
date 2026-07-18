"""
trend_clipper — turn one long YouTube video into a set of ranked,
ready-to-post vertical short clips, optionally auto-uploaded to YouTube
on a smart daily schedule.

Usage:
    export GEMINI_API_KEY=AIza...
    python main.py "https://www.youtube.com/watch?v=XXXXXXXX" [whisper_model] [language_code] [--upload]

Examples:
    python main.py "https://youtu.be/XXXX"                        # auto-detect language, no upload
    python main.py "https://youtu.be/XXXX" small te                # force Telugu, small model
    python main.py "https://youtu.be/XXXX" small te --upload       # also schedule-upload to YouTube

What it does, step by step:
    1. Downloads the video                        (pipeline/download.py)
    2. Transcribes it with timestamps              (pipeline/transcribe.py)
    3. Asks Gemini to pick the best moments        (pipeline/analyze.py)
    4. Cuts + crops to vertical + adds captions    (pipeline/clip.py)
    5. (optional) Schedules + uploads to YouTube   (pipeline/schedule.py, pipeline/upload.py)

Scheduling strategy for --upload (see pipeline/schedule.py to customize):
    1 clip  -> evening
    2 clips -> morning + evening
    3 clips -> morning + afternoon + evening
    4+ clips -> spread evenly through the day, rolling onto following days

Output lands in ./output/<video_id>/clip_01.mp4, clip_02.mp4, ...
plus a ranking.json explaining why each clip was chosen.
"""

import os
import sys
import json

from pipeline.download import download_video, extract_audio
from pipeline.transcribe import transcribe
from pipeline.analyze import find_best_clips
from pipeline.clip import make_vertical_clip


def run(url: str, whisper_model_size: str = "base", language: str | None = None, do_upload: bool = False):
    print(f"\n[1/4] Downloading: {url}")
    info = download_video(url)
    print(f"   -> {info['title']} ({info['duration']}s)")

    print("[1/4] Extracting audio...")
    audio_path = extract_audio(info["video_path"])

    lang_note = f", forced language={language}" if language else " (auto-detect)"
    print(f"[2/4] Transcribing (model={whisper_model_size}{lang_note})... this can take a while")
    transcript = transcribe(audio_path, model_size=whisper_model_size, language=language)
    print(f"   -> {len(transcript['segments'])} transcript segments, detected: {transcript['language']}")

    print("[3/4] Asking Gemini to find the best clips...")
    clips = find_best_clips(transcript["segments"])
    print(f"   -> {len(clips)} candidate clips found")

    out_dir = os.path.join("output", info["video_id"])
    os.makedirs(out_dir, exist_ok=True)

    print("[4/4] Cutting + formatting vertical clips with captions...")
    for c in clips:
        clip_name = f"clip_{c['rank']:02d}.mp4"
        out_path = os.path.join(out_dir, clip_name)
        make_vertical_clip(
            video_path=info["video_path"],
            start=c["start"],
            end=c["end"],
            segments=transcript["segments"],
            out_path=out_path,
        )
        c["file"] = clip_name
        print(f"   -> {clip_name}: \"{c['title']}\" (score {c['score']})")

    with open(os.path.join(out_dir, "ranking.json"), "w") as f:
        json.dump(clips, f, indent=2)

    print(f"\nDone! Clips + ranking.json are in: {out_dir}")

    if do_upload:
        from pipeline.schedule import build_schedule
        from pipeline.upload import upload_scheduled_short

        print(f"\n[5/5] Scheduling + uploading {len(clips)} clip(s) to YouTube...")
        schedule_times = build_schedule(len(clips))
        for c, when in zip(clips, schedule_times):
            clip_path = os.path.join(out_dir, c["file"])
            upload_scheduled_short(
                file_path=clip_path,
                title=c["title"],
                description=c.get("reason", ""),
                publish_at=when,
            )
        print("Done scheduling uploads.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <youtube_url> [whisper_model_size] [language_code] [--upload]")
        sys.exit(1)

    args = sys.argv[1:]
    do_upload = "--upload" in args
    if do_upload:
        args.remove("--upload")

    url = args[0]
    model_size = args[1] if len(args) > 1 else "base"
    language = args[2] if len(args) > 2 else None
    run(url, model_size, language, do_upload)
