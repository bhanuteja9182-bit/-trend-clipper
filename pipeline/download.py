"""
Step 1: Download a YouTube video and pull out its audio.

We keep the original video file (for cutting clips later) AND
a separate audio-only file (for faster transcription).
"""

import os
import yt_dlp


def download_video(url: str, out_dir: str = "downloads") -> dict:
    """
    Downloads the best quality mp4 for a given YouTube URL.
    Returns a dict with paths + metadata we'll need later.
    """
    os.makedirs(out_dir, exist_ok=True)

    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": os.path.join(out_dir, "%(id)s.%(ext)s"),
        "merge_output_format": "mp4",
        "quiet": False,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        video_path = ydl.prepare_filename(info)
        # after merge, extension is forced to mp4
        base, _ = os.path.splitext(video_path)
        video_path = base + ".mp4"

    return {
        "video_id": info.get("id"),
        "title": info.get("title"),
        "duration": info.get("duration"),  # seconds
        "video_path": video_path,
    }


def extract_audio(video_path: str, out_dir: str = "downloads") -> str:
    """
    Pulls a small .mp3 audio track out of the downloaded video,
    using ffmpeg (bundled via imageio-ffmpeg / moviepy install).
    """
    import subprocess

    audio_path = os.path.splitext(video_path)[0] + ".mp3"
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-vn", "-acodec", "libmp3lame", "-q:a", "4",
        audio_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return audio_path


if __name__ == "__main__":
    import sys
    url = sys.argv[1]
    info = download_video(url)
    print("Downloaded:", info)
    audio = extract_audio(info["video_path"])
    print("Audio extracted:", audio)
