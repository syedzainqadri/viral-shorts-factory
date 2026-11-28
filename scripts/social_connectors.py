#!/usr/bin/env python3
"""
Zero-API-Key Social Media Connectors (Playwright Cookie/Session Automation).

Supports:
- One-time interactive browser login (`login`) that saves cookies/storage_state
  to ~/.viral_shorts_sessions/<platform>_state.json (outside git repos).
- Automated headless/headful video publishing for TikTok, Snapchat Spotlight,
  YouTube Studio (fallback for Zapier), and Instagram Web (fallback for Zapier).
"""

from __future__ import annotations

import os
import json
import time
import random
import asyncio
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

SESSION_DIR = Path.home() / ".viral_shorts_sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)

PLATFORM_URLS = {
    "tiktok": {
        "login": "https://www.tiktok.com/login",
        "upload": "https://www.tiktok.com/tiktokstudio/upload?from=webapp",
        "analytics": "https://www.tiktok.com/tiktokstudio/analytics",
    },
    "snapchat": {
        "login": "https://accounts.snapchat.com/accounts/login?continue=https%3A%2F%2Fmy.snapchat.com%2F",
        "upload": "https://my.snapchat.com/",
        "analytics": "https://my.snapchat.com/",
    },
    "youtube": {
        "login": "https://studio.youtube.com/",
        "upload": "https://studio.youtube.com/",
        "analytics": "https://studio.youtube.com/",
    },
    "instagram": {
        "login": "https://www.instagram.com/accounts/login/",
        "upload": "https://www.instagram.com/",
        "analytics": "https://www.instagram.com/",
    },
}


def session_path(platform: str) -> Path:
    return SESSION_DIR / f"{platform}_state.json"


def compress_for_social(video_path: str, max_mb: float = 18.0) -> str:
    """Compress video with H.264 +faststart if over max_mb so Meta/social APIs don't time out."""
    src = Path(video_path)
    if not src.exists():
        return video_path
    size_mb = src.stat().st_size / (1024 * 1024)
    if size_mb <= max_mb:
        return video_path
    out = src.with_name(f"{src.stem}_social.mp4")
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-c:v", "libx264", "-crf", "28", "-preset", "fast",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k",
        str(out), "-loglevel", "error",
    ]
    subprocess.run(cmd, check=True)
    return str(out)


def has_session(platform: str) -> bool:
    p = session_path(platform)
    return p.exists() and p.stat().st_size > 50


def list_sessions() -> Dict[str, Dict[str, Any]]:
    status = {}
    for plat in PLATFORM_URLS:
        p = session_path(plat)
        status[plat] = {
            "connected": has_session(plat),
            "session_file": str(p),
        }
    return status


async def _human_delay(min_s: float = 0.8, max_s: float = 2.2) -> None:
    await asyncio.sleep(random.uniform(min_s, max_s))


async def interactive_login(platform: str, timeout_seconds: int = 300) -> Dict[str, Any]:
    """Open a visible browser so the user can log in once; saves cookies locally."""
    if platform not in PLATFORM_URLS:
        raise ValueError(f"Unsupported platform: {platform}")

    from playwright.async_api import async_playwright

    url = PLATFORM_URLS[platform]["login"]
    out_file = session_path(platform)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 840},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        print(f"[*] Opened {platform} login at {url}")
        print("[*] Complete login in the browser window. Close the tab/window when finished...")

        start = time.time()
        while time.time() - start < timeout_seconds:
            if page.is_closed():
                break
            await context.storage_state(path=str(out_file))
            await asyncio.sleep(2.0)

        await context.storage_state(path=str(out_file))
        await browser.close()

    return {"platform": platform, "connected": has_session(platform), "session_file": str(out_file)}


async def _upload_tiktok(page, video_path: str, caption: str, dry_run: bool) -> Dict[str, Any]:
    await page.goto(PLATFORM_URLS["tiktok"]["upload"], wait_until="domcontentloaded")
    await _human_delay(2.5, 4.0)

    if "login" in page.url.lower():
        return {"platform": "tiktok", "status": "auth_required", "error": "Session expired. Run login --platform tiktok."}

    file_input = page.locator('input[type="file"]').first
    await file_input.wait_for(state="attached", timeout=20000)
    await file_input.set_input_files(video_path)
    await _human_delay(4.0, 6.0)

    # Fill caption box (TikTok Studio uses contenteditable div)
    caption_box = page.locator('[contenteditable="true"]').first
    if await caption_box.count() > 0:
        await caption_box.click()
        await page.keyboard.press("Meta+A")
        await page.keyboard.press("Backspace")
        await caption_box.type(caption[:2200], delay=25)
        await _human_delay(1.0, 2.0)

    if dry_run:
        draft_btn = page.locator('button:has-text("Save as draft"), button:has-text("Draft")').first
        if await draft_btn.count() > 0:
            await draft_btn.click()
            await _human_delay(2.0, 3.0)
            return {"platform": "tiktok", "status": "draft_saved", "url": page.url}
        return {"platform": "tiktok", "status": "dry_run_ready", "url": page.url}

    post_btn = page.locator('button:has-text("Post"), button[data-e2e="post_video_button"]').first
    await post_btn.wait_for(state="visible", timeout=60000)
    await post_btn.click()
    await _human_delay(4.0, 6.0)
    return {"platform": "tiktok", "status": "published", "url": page.url}


async def _upload_snapchat(page, video_path: str, caption: str, dry_run: bool) -> Dict[str, Any]:
    await page.goto(PLATFORM_URLS["snapchat"]["upload"], wait_until="domcontentloaded")
    await _human_delay(2.5, 4.0)

    if "accounts.snapchat.com" in page.url.lower() or "login" in page.url.lower():
        return {"platform": "snapchat", "status": "auth_required", "error": "Session expired. Run login --platform snapchat."}

    file_input = page.locator('input[type="file"]').first
    await file_input.wait_for(state="attached", timeout=20000)
    await file_input.set_input_files(video_path)
    await _human_delay(3.0, 5.0)

    caption_input = page.locator('textarea, input[placeholder*="caption" i], [contenteditable="true"]').first
    if await caption_input.count() > 0:
        await caption_input.click()
        await caption_input.fill(caption[:250])
        await _human_delay(1.0, 1.8)

    if dry_run:
        return {"platform": "snapchat", "status": "dry_run_ready", "url": page.url}

    submit_btn = page.locator('button:has-text("Post"), button:has-text("Submit"), button:has-text("Publish")').first
    await submit_btn.wait_for(state="visible", timeout=45000)
    await submit_btn.click()
    await _human_delay(4.0, 6.0)
    return {"platform": "snapchat", "status": "published", "url": page.url}


async def _upload_youtube_studio(page, video_path: str, title: str, description: str, dry_run: bool) -> Dict[str, Any]:
    await page.goto(PLATFORM_URLS["youtube"]["upload"], wait_until="domcontentloaded")
    await _human_delay(2.5, 4.0)

    if "accounts.google.com" in page.url.lower():
        return {"platform": "youtube", "status": "auth_required", "error": "Session expired. Run login --platform youtube or connect Zapier YouTube."}

    create_btn = page.locator('#create-icon, ytcp-button#create-icon, button[aria-label*="Create" i]').first
    await create_btn.wait_for(state="visible", timeout=20000)
    await create_btn.click()
    await _human_delay(0.8, 1.5)

    upload_item = page.locator('tp-yt-paper-item:has-text("Upload videos"), #text-item-0').first
    await upload_item.click()
    await _human_delay(1.0, 2.0)

    file_input = page.locator('input[type="file"]').first
    await file_input.set_input_files(video_path)
    await _human_delay(4.0, 6.0)

    title_box = page.locator('#textbox[aria-label*="title" i]').first
    if await title_box.count() > 0:
        await title_box.click()
        await page.keyboard.press("Meta+A")
        await title_box.type(title[:100], delay=20)

    desc_box = page.locator('#textbox[aria-label*="description" i]').first
    if await desc_box.count() > 0:
        await desc_box.click()
        await desc_box.type(description[:4500], delay=10)

    if dry_run:
        # Leave as YouTube Studio Draft (uploaded + title/desc filled, not published)
        return {"platform": "youtube", "status": "draft_saved", "url": page.url}

    # Not made for kids -> Next x3 -> Public -> Publish
    not_kids = page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]').first
    if await not_kids.count() > 0:
        await not_kids.click()
    for _ in range(3):
        next_btn = page.locator('#next-button').first
        if await next_btn.count() > 0:
            await next_btn.click()
            await _human_delay(1.0, 1.5)
    pub_radio = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]').first
    if await pub_radio.count() > 0:
        await pub_radio.click()
    done_btn = page.locator('#done-button').first
    await done_btn.click()
    await _human_delay(3.0, 5.0)
    return {"platform": "youtube", "status": "published", "url": page.url}


async def _upload_instagram_web(page, video_path: str, caption: str, dry_run: bool) -> Dict[str, Any]:
    await page.goto(PLATFORM_URLS["instagram"]["upload"], wait_until="domcontentloaded")
    await _human_delay(2.5, 4.0)

    if "login" in page.url.lower():
        return {"platform": "instagram", "status": "auth_required", "error": "Session expired. Run login --platform instagram or connect Zapier Instagram."}

    create_btn = page.locator('svg[aria-label="New post"], a:has-text("Create"), span:has-text("Create")').first
    await create_btn.wait_for(state="visible", timeout=20000)
    await create_btn.click()
    await _human_delay(1.0, 2.0)

    file_input = page.locator('input[type="file"]').first
    await file_input.set_input_files(video_path)
    await _human_delay(3.0, 5.0)

    for _ in range(2):
        next_btn = page.locator('button:has-text("Next"), div[role="button"]:has-text("Next")').first
        if await next_btn.count() > 0:
            await next_btn.click()
            await _human_delay(1.2, 2.0)

    caption_box = page.locator('div[aria-label*="Write a caption" i], textarea[aria-label*="caption" i]').first
    if await caption_box.count() > 0:
        await caption_box.click()
        await caption_box.type(caption[:2200], delay=15)

    if dry_run:
        return {"platform": "instagram", "status": "dry_run_ready", "url": page.url}

    share_btn = page.locator('button:has-text("Share"), div[role="button"]:has-text("Share")').first
    await share_btn.click()
    await _human_delay(5.0, 8.0)
    return {"platform": "instagram", "status": "published", "url": page.url}


async def publish_via_browser(
    platform: str,
    video_path: str,
    title: str,
    caption: str,
    headless: bool = True,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Publish a video using saved Playwright cookies (zero API keys)."""
    if not os.path.isfile(video_path):
        return {"platform": platform, "status": "error", "error": f"Video not found: {video_path}"}
    if not has_session(platform):
        return {
            "platform": platform,
            "status": "auth_required",
            "error": f"No saved session for {platform}. Run: python3 social_manager.py login --platform {platform}",
        }

    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            storage_state=str(session_path(platform)),
            viewport={"width": 1280, "height": 840},
        )
        page = await context.new_page()
        try:
            if platform == "tiktok":
                res = await _upload_tiktok(page, video_path, caption, dry_run)
            elif platform == "snapchat":
                res = await _upload_snapchat(page, video_path, caption, dry_run)
            elif platform == "youtube":
                res = await _upload_youtube_studio(page, video_path, title, caption, dry_run)
            elif platform == "instagram":
                res = await _upload_instagram_web(page, video_path, caption, dry_run)
            else:
                res = {"platform": platform, "status": "error", "error": f"Unknown platform: {platform}"}
            await context.storage_state(path=str(session_path(platform)))
            return res
        except Exception as exc:
            return {"platform": platform, "status": "error", "error": str(exc)}
        finally:
            await browser.close()
