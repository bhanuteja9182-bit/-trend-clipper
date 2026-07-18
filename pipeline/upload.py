"""
Uploads a finished clip to YouTube, scheduled to go public at a specific
time (using YouTube's native "scheduled publish" feature — the video
uploads now as private, then YouTube auto-publishes it at publish_at).

ONE-TIME SETUP (see README for the full walkthrough):
    1. Create a project in Google Cloud Console
    2. Enable the "YouTube Data API v3"
    3. Create OAuth 2.0 credentials (Desktop app) and download as
       client_secret.json, placed in this project's root folder
    4. First run will open a browser to authorize your YouTube channel —
       after that, a token.json is saved so you won't need to log in again
"""

import os
import datetime as dt

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS_FILE = "client_secret.json"
TOKEN_FILE = "token.json"


def _get_authenticated_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS_FILE):
                raise FileNotFoundError(
                    f"Missing {CLIENT_SECRETS_FILE}. See README for how to "
                    "create OAuth credentials in Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_scheduled_short(
    file_path: str,
    title: str,
    description: str,
    publish_at: dt.datetime,
    tags: list | None = None,
):
    """
    Uploads file_path to YouTube as a Short, scheduled to go public at
    publish_at (a local datetime — converted to the UTC/ISO format the
    API requires). The video is uploaded as 'private' immediately;
    YouTube itself flips it to 'public' at the scheduled time.
    """
    youtube = _get_authenticated_service()

    # YouTube requires publishAt in UTC, RFC3339 format
    publish_at_utc = publish_at.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")

    body = {
        "snippet": {
            "title": title[:100],  # YouTube title limit
            "description": (description or "") + "\n\n#Shorts",
            "tags": tags or [],
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at_utc,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(file_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"   uploading {file_path}: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"   -> uploaded as https://youtube.com/watch?v={video_id} "
          f"(scheduled for {publish_at.strftime('%a %Y-%m-%d %I:%M %p')})")
    return video_id


if __name__ == "__main__":
    import sys
    from schedule import build_schedule

    # Quick manual test: python upload.py path/to/clip.mp4 "My Title"
    file_path = sys.argv[1]
    title = sys.argv[2]
    when = build_schedule(1)[0]
    upload_scheduled_short(file_path, title, "", when)
