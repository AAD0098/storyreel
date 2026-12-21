"""Optional YouTube upload through the official YouTube Data API v3.

Install with ``pip install "storyreel[youtube]"``. You need an OAuth client of type "Desktop app"
from Google Cloud Console (APIs & Services > Credentials) saved as ``client_secret.json``.
Uploads are **private** by default: check the video in YouTube Studio, then publish.
"""

from __future__ import annotations

from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN = Path.home() / ".storyreel" / "youtube-token.json"


def _credentials(client_secret: Path):  # type: ignore[no-untyped-def]
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError as e:
        raise RuntimeError('YouTube upload needs extra packages: pip install "storyreel[youtube]"') from e
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not client_secret.exists():
            raise RuntimeError(f"{client_secret} not found. Create a Desktop OAuth client in Google Cloud Console and download it.")
        creds = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES).run_local_server(port=0)
        TOKEN.parent.mkdir(parents=True, exist_ok=True)
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds


def upload(
    video: str | Path,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    privacy: str = "private",
    client_secret: str | Path = "client_secret.json",
    made_for_kids: bool = False,
    category_id: str = "24",  # Entertainment
) -> str:
    """Uploads the video and returns its URL."""
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    if privacy not in ("private", "unlisted", "public"):
        raise ValueError("privacy must be private, unlisted or public")
    yt = build("youtube", "v3", credentials=_credentials(Path(client_secret)))
    body = {
        "snippet": {"title": title[:100], "description": description[:5000], "tags": (tags or [])[:30], "categoryId": category_id},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": made_for_kids, "containsSyntheticMedia": True},
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = req.next_chunk()
    return f"https://youtube.com/shorts/{response['id']}"
