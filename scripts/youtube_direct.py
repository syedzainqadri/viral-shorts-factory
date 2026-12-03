#!/usr/bin/env python3
"""
Direct YouTube Data API v3 Uploader (Zero Zapier Limits — 100 uploads/day).
Stores per-channel OAuth refresh tokens in ~/.viral_shorts_sessions/yt_<channel_slug>_token.json
using a single Google Cloud Desktop OAuth client (~/.viral_shorts_sessions/client_secret.json).
"""

from __future__ import annotations

import os
import json
import argparse
from pathlib import Path
from typing import List, Optional

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]

SESSION_DIR = Path.home() / ".viral_shorts_sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_CLIENT_SECRET = SESSION_DIR / "client_secret.json"


def _load_dotenv() -> None:
    """Load key=value pairs from .env in CWD or ancestors without overwriting os.environ."""
    for base in [Path.cwd(), *Path.cwd().parents]:
        env_file = base / ".env"
        if env_file.is_file():
            for raw in env_file.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val
            break


def _creds_from_env(channel_slug: str) -> Optional[Credentials]:
    """Build OAuth Credentials from .env / environment variables if present."""
    slug_key = channel_slug.upper()
    token_json = os.environ.get(f"YT_{slug_key}_TOKEN_JSON")
    if token_json:
        return Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)

    refresh_token = os.environ.get(f"YT_{slug_key}_REFRESH_TOKEN")
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
    if refresh_token and client_id and client_secret:
        return Credentials(
            token=os.environ.get(f"YT_{slug_key}_ACCESS_TOKEN") or None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=SCOPES,
        )
    return None


def normalize_channel_slug(name_or_slug: str) -> str:
    """Normalize any channel name or slug into a consistent token slug."""
    import re
    cleaned = name_or_slug.strip().lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_")


def discover_connected_channels() -> List[str]:
    """Discover all connected YouTube channel slugs from session tokens and environment variables."""
    import re
    _load_dotenv()
    slugs = set()
    for p in SESSION_DIR.glob("yt_*_token.json"):
        m = re.match(r"^yt_(.+)_token\.json$", p.name)
        if m:
            slugs.add(m.group(1))
    for k in os.environ:
        m = re.match(r"^YT_([A-Z0-9_]+)_(?:REFRESH_TOKEN|TOKEN_JSON)$", k)
        if m:
            slugs.add(m.group(1).lower())
    return sorted(slugs)


def get_youtube_service(channel_slug: str, client_secret: Path = DEFAULT_CLIENT_SECRET):
    _load_dotenv()
    channel_slug = normalize_channel_slug(channel_slug)
    token_path = SESSION_DIR / f"yt_{channel_slug}_token.json"
    creds: Optional[Credentials] = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    else:
        creds = _creds_from_env(channel_slug)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif creds and creds.refresh_token and not creds.token:
            creds.refresh(Request())
        else:
            env_cid = os.environ.get("GOOGLE_CLIENT_ID")
            env_csec = os.environ.get("GOOGLE_CLIENT_SECRET")
            if client_secret.exists():
                flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
            elif env_cid and env_csec:
                flow = InstalledAppFlow.from_client_config(
                    {"installed": {"client_id": env_cid, "client_secret": env_csec,
                                   "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                                   "token_uri": "https://oauth2.googleapis.com/token",
                                   "redirect_uris": ["http://localhost"]}},
                    SCOPES,
                )
            else:
                raise FileNotFoundError(
                    f"Missing OAuth client_secret.json at {client_secret} and GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET in .env."
                )
            creds = flow.run_local_server(port=0, prompt="consent select_account")
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_video(
    channel_slug: str,
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    category_id: str = "27",
    privacy_status: str = "private",
    thumbnail_path: str = "",
    publish_at: str = "",
) -> dict:
    yt = get_youtube_service(channel_slug)
    status_obj = {
        "privacyStatus": "private" if publish_at else privacy_status,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status_obj["publishAt"] = publish_at
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": [t.lstrip("#") for t in tags][:30],
            "categoryId": str(category_id),
            "defaultLanguage": "en",
        },
        "status": status_obj,
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()

    vid = resp["id"]
    if thumbnail_path and os.path.exists(thumbnail_path):
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumbnail_path)).execute()
        except Exception as exc:
            print(f"[!] Thumbnail warning for {vid}: {exc}")

    return {"id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "privacyStatus": privacy_status}


def list_channel_videos(channel_slug: str, max_videos: int = 200) -> List[dict]:
    """Fetch existing videos (public, unlisted, private) for a channel via YouTube Data API v3."""
    yt = get_youtube_service(channel_slug)
    ch_resp = yt.channels().list(part="contentDetails", mine=True).execute()
    items = ch_resp.get("items", [])
    if not items:
        return []
    uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    videos: List[dict] = []
    next_page = None
    while len(videos) < max_videos:
        pl_resp = yt.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_pl,
            maxResults=min(50, max_videos - len(videos)),
            pageToken=next_page,
        ).execute()
        vid_ids = [it["contentDetails"]["videoId"] for it in pl_resp.get("items", [])]
        if vid_ids:
            v_resp = yt.videos().list(
                part="snippet,statistics,status",
                id=",".join(vid_ids),
            ).execute()
            for v in v_resp.get("items", []):
                sn = v.get("snippet", {})
                st = v.get("statistics", {})
                videos.append({
                    "id": v["id"],
                    "title": sn.get("title", ""),
                    "publishedAt": sn.get("publishedAt", ""),
                    "privacyStatus": v.get("status", {}).get("privacyStatus", ""),
                    "views": int(st.get("viewCount", 0)),
                    "likes": int(st.get("likeCount", 0)),
                })
        next_page = pl_resp.get("nextPageToken")
        if not next_page:
            break
    return videos


_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "for", "with",
    "by", "from", "how", "why", "what", "when", "who", "which", "that", "this",
    "is", "are", "was", "were", "your", "you", "its", "it", "into", "almost",
    "shorts", "short", "still", "even", "just", "ever", "never", "once",
}


def _topic_tokens(text: str) -> set[str]:
    import re
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def check_duplicate_topic(channel_slug: str, topic: str, threshold: float = 0.45) -> dict:
    """Check if a proposed topic/title overlaps with any already-uploaded video on the channel."""
    existing = list_channel_videos(channel_slug)
    cand_tokens = _topic_tokens(topic)
    matches = []
    for v in existing:
        ex_tokens = _topic_tokens(v["title"])
        if not cand_tokens or not ex_tokens:
            continue
        inter = cand_tokens & ex_tokens
        union = cand_tokens | ex_tokens
        jaccard = len(inter) / len(union)
        overlap_min = len(inter) / min(len(cand_tokens), len(ex_tokens))
        score = max(jaccard, overlap_min)
        if score >= threshold or len(inter) >= 3:
            matches.append({
                "id": v["id"],
                "title": v["title"],
                "privacyStatus": v["privacyStatus"],
                "views": v["views"],
                "similarity": round(score, 2),
                "shared_keywords": sorted(inter),
            })
    matches.sort(key=lambda x: x["similarity"], reverse=True)
    return {
        "channel": channel_slug,
        "proposed_topic": topic,
        "is_duplicate": len(matches) > 0,
        "total_existing_checked": len(existing),
        "matches": matches[:5],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Direct YouTube Data API v3 Uploader")
    sub = p.add_subparsers(dest="cmd", required=True)

    auth_p = sub.add_parser("auth", help="Authorize a YouTube channel via browser OAuth")
    auth_p.add_argument("--channel", required=True, help="Channel slug (e.g. channel_1 or lowercase_channel_name)")

    list_p = sub.add_parser("list-videos", help="List all uploaded videos (public + private) on any connected channel")
    list_p.add_argument("--channel", required=True, help="Channel name or slug (resolved dynamically)")
    list_p.add_argument("--max", type=int, default=200)

    conn_p = sub.add_parser("list-connected", help="List all dynamically connected YouTube channel slugs")

    dedup_p = sub.add_parser("check-duplicate", help="Check if a proposed topic overlaps with existing channel videos")
    dedup_p.add_argument("--channel", required=True, help="Channel name or slug (resolved dynamically)")
    dedup_p.add_argument("--topic", required=True)
    dedup_p.add_argument("--threshold", type=float, default=0.45)

    up_p = sub.add_parser("upload", help="Upload a single MP4 directly via YouTube API")
    up_p.add_argument("--channel", required=True)
    up_p.add_argument("--video", required=True)
    up_p.add_argument("--title", required=True)
    up_p.add_argument("--description", default="")
    up_p.add_argument("--tags", default="Shorts")
    up_p.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    up_p.add_argument("--publish-at", default="", help="ISO 8601 UTC timestamp to schedule publish (e.g. 2026-12-04T08:30:00Z)")
    up_p.add_argument("--thumbnail", default="")

    batch_p = sub.add_parser("upload-pending", help="Upload all items in pending_uploads.json in draft mode")
    batch_p.add_argument("--pending", required=True, help="Path to pending_uploads.json")
    batch_p.add_argument("--privacy", default="private")

    args = p.parse_args()
    if args.cmd == "auth":
        yt = get_youtube_service(args.channel)
        ch = yt.channels().list(part="snippet", mine=True).execute()
        print(json.dumps(ch.get("items", []), indent=2))
    elif args.cmd == "list-connected":
        print(json.dumps({"connected_channels": discover_connected_channels()}, indent=2))
    elif args.cmd == "list-videos":
        slug = normalize_channel_slug(args.channel)
        vids = list_channel_videos(slug, max_videos=args.max)
        print(json.dumps({"channel": slug, "count": len(vids), "videos": vids}, indent=2))
    elif args.cmd == "check-duplicate":
        slug = normalize_channel_slug(args.channel)
        res = check_duplicate_topic(slug, args.topic, threshold=args.threshold)
        print(json.dumps(res, indent=2))
        if res["is_duplicate"]:
            raise SystemExit(1)
    elif args.cmd == "upload":
        res = upload_video(
            channel_slug=args.channel,
            video_path=args.video,
            title=args.title,
            description=args.description,
            tags=[t.strip() for t in args.tags.split(",") if t.strip()],
            privacy_status=args.privacy,
            thumbnail_path=args.thumbnail,
            publish_at=args.publish_at,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "upload-pending":
        pending_path = Path(args.pending)
        items = json.loads(pending_path.read_text(encoding="utf-8"))
        import re
        results = []
        for item in items:
            slug = item.get("channel_slug") or re.sub(r"[^a-z0-9]+", "_", item["channel"].lower()).strip("_")
            res = upload_video(
                channel_slug=slug,
                video_path=item["mp4_path"],
                title=item["title"],
                description=item["description"],
                tags=item.get("tags", []),
                privacy_status=args.privacy,
            )
            results.append({**res, "channel": item["channel"], "title": item["title"]})
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
