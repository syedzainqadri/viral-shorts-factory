#!/usr/bin/env python3
"""
Autonomous Social Media Manager CLI.

Ties together:
- Zero-API-key Playwright session connectors (TikTok, Snapchat, YouTube/IG fallbacks)
- Zapier MCP export payloads for YouTube & Instagram for Business (draft-mode default)
- Automatic high-contrast thumbnail extraction (ffmpeg)
- SEO & caption generation (seo_engine.py) with per-channel handles
- Researched platform posting schedules + analytics tracking (analytics_tracker.py)
"""

from __future__ import annotations

import os
import json
import asyncio
import argparse
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

from social_connectors import list_sessions, interactive_login, publish_via_browser
from seo_engine import generate_seo_package
from analytics_tracker import record_post, analyze_winners, ensure_analytics_dir


def generate_thumbnail(video_path: str, out_thumb: str) -> str:
    """Extract a crisp 1080x1920 cover thumbnail at ~25% of video duration."""
    src = Path(video_path)
    dst = Path(out_thumb)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not src.exists():
        return ""
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(src)],
            capture_output=True, text=True, check=True,
        )
        dur = float(probe.stdout.strip() or "10.0")
    except Exception:
        dur = 10.0
    ts = max(0.5, round(dur * 0.25, 2))
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(ts), "-i", str(src), "-frames:v", "1", "-q:v", "2", str(dst)],
        capture_output=True, check=True,
    )
    return str(dst)


def cmd_status(workspace: Path) -> None:
    sessions = list_sessions()
    analytics_dir = ensure_analytics_dir(workspace)
    out = {
        "workspace": str(workspace),
        "browser_sessions": sessions,
        "zapier_apps_configured": ["YouTube (YouTubeV4CLIAPI)", "Instagram for Business (InstagramBusinessCLIAPI)"],
        "analytics_dir": str(analytics_dir),
    }
    print(json.dumps(out, indent=2))


def cmd_publish_video(
    workspace: Path,
    video_path: str,
    topic: str,
    niche: str,
    style: str,
    platforms: List[str],
    script_text: str,
    channel_handle: str,
    thumbnail_path: str,
    posting_schedule: Optional[Dict[str, str]],
    seo_out_path: Optional[str],
    use_browser_all: bool,
    draft_mode: bool,
) -> None:
    analytics_dir = ensure_analytics_dir(workspace)
    if not thumbnail_path:
        thumb_default = str(Path(video_path).with_name(f"{Path(video_path).stem}_thumb.jpg"))
        thumbnail_path = generate_thumbnail(video_path, thumb_default)
    elif not os.path.exists(thumbnail_path) and os.path.exists(video_path):
        thumbnail_path = generate_thumbnail(video_path, thumbnail_path)

    seo = generate_seo_package(
        topic=topic,
        niche=niche,
        style=style,
        script_text=script_text,
        analytics_dir=analytics_dir,
        channel_handle=channel_handle,
    )
    video_id = Path(video_path).stem

    if seo_out_path:
        Path(seo_out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(seo_out_path).write_text(json.dumps({
            "topic": topic,
            "niche": niche,
            "style": style,
            "channel_handle": channel_handle,
            "post_mode": "draft" if draft_mode else "public",
            "thumbnail_path": thumbnail_path,
            "posting_schedule_local": posting_schedule or {},
            "seo": seo,
        }, indent=2), encoding="utf-8")

    results: List[Dict[str, Any]] = []
    zapier_queue: List[Dict[str, Any]] = []

    for plat in platforms:
        pkg = seo[plat]
        if plat in ("youtube", "instagram") and not use_browser_all:
            zapier_queue.append({
                "platform": plat,
                "channel_handle": channel_handle,
                "video_path": os.path.abspath(video_path),
                "thumbnail_path": os.path.abspath(thumbnail_path) if thumbnail_path else "",
                "title": pkg["title"],
                "caption": pkg["caption"],
                "hashtags": pkg["hashtags"],
                "privacy_status": "private" if draft_mode else "public",
                "post_mode": "draft" if draft_mode else "public",
                "scheduled_local_time": (posting_schedule or {}).get(
                    "youtube_shorts" if plat == "youtube" else "instagram_reels", ""
                ),
                "zapier_api": "YouTubeV4CLIAPI" if plat == "youtube" else "InstagramBusinessCLIAPI",
            })
            results.append({"platform": plat, "status": "queued_for_zapier_draft" if draft_mode else "queued_for_zapier", "seo": pkg})
            continue

        res = asyncio.run(
            publish_via_browser(
                platform=plat,
                video_path=os.path.abspath(video_path),
                title=pkg["title"],
                caption=pkg["caption"],
                headless=True,
                dry_run=draft_mode,
            )
        )
        results.append(res)
        if res.get("status") in ("published", "draft_saved", "dry_run_ready"):
            record_post(
                workspace=workspace,
                video_id=video_id,
                platform=plat,
                topic=topic,
                niche=niche,
                style=style,
                mp4_path=os.path.abspath(video_path),
                post_url=res.get("url", ""),
                hashtags=pkg["hashtags"],
                status=res["status"],
            )

    if zapier_queue:
        q_file = analytics_dir / "zapier_publish_queue.json"
        existing = []
        if q_file.exists():
            try:
                existing = json.loads(q_file.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        q_file.write_text(json.dumps(existing + zapier_queue, indent=2), encoding="utf-8")

    print(json.dumps({
        "video_id": video_id,
        "thumbnail_path": thumbnail_path,
        "post_mode": "draft" if draft_mode else "public",
        "seo": seo,
        "results": results,
        "zapier_queue_count": len(zapier_queue),
    }, indent=2))


def cmd_prepare_batch(workspace: Path, manifest_path: Path, draft_mode: bool) -> None:
    """Generate thumbnails, SEO metadata, and draft-mode Zapier/browser queues for a daily manifest."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    prepared = 0
    for item in manifest.get("items", []):
        mp4 = item.get("mp4_path", "")
        if not mp4 or not os.path.exists(mp4):
            continue
        proj_dir = Path(item.get("project_dir", ""))
        script_file = proj_dir / "script.json"
        topic = item.get("niche", "Shorts")
        script_text = ""
        if script_file.exists():
            try:
                sdata = json.loads(script_file.read_text(encoding="utf-8"))
                topic = sdata.get("title") or sdata.get("topic") or topic
                lines = sdata.get("lines") or []
                if isinstance(lines, list):
                    script_text = " ".join(str(x.get("text", x) if isinstance(x, dict) else x) for x in lines)
            except Exception:
                pass
        cmd_publish_video(
            workspace=workspace,
            video_path=mp4,
            topic=topic,
            niche=item.get("niche", "General"),
            style=item.get("style", "paper-atlas"),
            platforms=["youtube", "instagram", "tiktok", "snapchat"],
            script_text=script_text,
            channel_handle=item.get("handle", "@channel_1"),
            thumbnail_path=item.get("thumbnail_path", ""),
            posting_schedule=item.get("posting_schedule_local", {}),
            seo_out_path=item.get("seo_path", ""),
            use_browser_all=False,
            draft_mode=draft_mode,
        )
        prepared += 1
    print(json.dumps({"prepared_videos": prepared, "post_mode": "draft" if draft_mode else "public"}))


def main() -> None:
    p = argparse.ArgumentParser(description="Autonomous Social Media Manager (Zero-API-Key + Zapier)")
    p.add_argument("--workspace", default=os.getcwd(), help="Workspace root")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show browser session and Zapier readiness")

    login_p = sub.add_parser("login", help="One-time browser login to save cookies (no API keys)")
    login_p.add_argument("--platform", required=True, choices=["tiktok", "snapchat", "youtube", "instagram"])

    pub_p = sub.add_parser("publish", help="Generate thumbnail, SEO captions, and publish/stage video")
    pub_p.add_argument("--video", required=True, help="Path to MP4 file")
    pub_p.add_argument("--topic", required=True, help="Video topic/title")
    pub_p.add_argument("--niche", default="General", help="Channel niche")
    pub_p.add_argument("--style", default="paper-atlas", help="Visual style")
    pub_p.add_argument("--script", default="", help="Optional narration script for better SEO")
    pub_p.add_argument("--handle", default="@channel_1", help="Channel handle for cross-platform captions")
    pub_p.add_argument("--thumbnail", default="", help="Optional output path for generated cover thumbnail")
    pub_p.add_argument("--seo-out", default="", help="Optional output path for SEO JSON metadata")
    pub_p.add_argument("--platforms", default="youtube,instagram,tiktok,snapchat", help="Comma-separated platforms")
    pub_p.add_argument("--browser-only", action="store_true", help="Force Playwright browser upload for all platforms")
    pub_p.add_argument("--draft", action="store_true", default=True, help="Post/stage in draft mode (default: True)")
    pub_p.add_argument("--public", action="store_true", help="Override draft mode and publish publicly")

    batch_p = sub.add_parser("prepare-batch", help="Generate thumbnails, captions & draft queues for all rendered items in manifest.json")
    batch_p.add_argument("--manifest", required=True, help="Path to daily_queue/YYYY-MM-DD/manifest.json")
    batch_p.add_argument("--public", action="store_true", help="Publish publicly instead of draft mode")

    sub.add_parser("analyze", help="Analyze tracked metrics and generate winning_patterns.json")

    args = p.parse_args()
    ws = Path(os.path.abspath(args.workspace))

    if args.command == "status":
        cmd_status(ws)
    elif args.command == "login":
        res = asyncio.run(interactive_login(args.platform))
        print(json.dumps(res, indent=2))
    elif args.command == "publish":
        plats = [x.strip().lower() for x in args.platforms.split(",") if x.strip()]
        cmd_publish_video(
            workspace=ws,
            video_path=args.video,
            topic=args.topic,
            niche=args.niche,
            style=args.style,
            platforms=plats,
            script_text=args.script,
            channel_handle=args.handle,
            thumbnail_path=args.thumbnail,
            posting_schedule=None,
            seo_out_path=args.seo_out or None,
            use_browser_all=args.browser_only,
            draft_mode=not args.public,
        )
    elif args.command == "prepare-batch":
        cmd_prepare_batch(ws, Path(os.path.abspath(args.manifest)), draft_mode=not args.public)
    elif args.command == "analyze":
        report = analyze_winners(ws)
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
