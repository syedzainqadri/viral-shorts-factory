#!/usr/bin/env python3
"""
Publish private/draft YouTube videos to public.
Usage: python3 publish_drafts.py --video-ids ID1 ID2 ... --channel CHANNEL_SLUG
"""
import argparse
import json
import os
import sys
from pathlib import Path
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SESSIONS_DIR = Path.home() / ".viral_shorts_sessions"
CLIENT_SECRET = SESSIONS_DIR / "client_secret.json"

CHANNEL_TOKEN_MAP = {
    "the_laik": "yt_the_laik_token.json",
    "info_mania_world": "yt_info_mania_world_token.json",
    "myth_and_mischief": "yt_myth_and_mischief_token.json",
}


def get_youtube_service(channel_slug: str):
    token_file = SESSIONS_DIR / CHANNEL_TOKEN_MAP[channel_slug]
    if not token_file.exists():
        print(f"❌ Token not found: {token_file}")
        sys.exit(1)

    creds = Credentials.from_authorized_user_file(str(token_file), scopes=[
        "https://www.googleapis.com/auth/youtube",
        "https://www.googleapis.com/auth/youtube.upload",
    ])
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def publish_video(youtube, video_id: str) -> dict:
    response = youtube.videos().update(
        part="status",
        body={
            "id": video_id,
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
            }
        }
    ).execute()
    return response


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-ids", nargs="+", required=True, metavar="VIDEO_ID")
    parser.add_argument("--channel", required=True, choices=list(CHANNEL_TOKEN_MAP.keys()))
    args = parser.parse_args()

    print(f"🔑 Authenticating for channel: {args.channel}")
    youtube = get_youtube_service(args.channel)

    results = []
    for vid_id in args.video_ids:
        try:
            resp = publish_video(youtube, vid_id)
            status = resp.get("status", {}).get("privacyStatus", "?")
            print(f"✅ Published: https://www.youtube.com/watch?v={vid_id} [{status}]")
            results.append({"video_id": vid_id, "status": status, "url": f"https://www.youtube.com/watch?v={vid_id}"})
        except Exception as e:
            print(f"❌ Failed to publish {vid_id}: {e}")
            results.append({"video_id": vid_id, "status": "error", "error": str(e)})

    print("\n=== SUMMARY ===")
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    main()
