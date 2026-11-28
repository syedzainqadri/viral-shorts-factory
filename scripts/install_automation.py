#!/usr/bin/env python3
"""
Installs a daily scheduled automation into Antigravity's Automations tab
(~/.gemini/config/sidecars/<slug>/sidecar.json) from schedule_config.json.
"""

import os
import json
import urllib.parse
import argparse


def install(config_path: str, workspace: str, slug: str, display_name: str) -> str:
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    tz = cfg.get("timezone", "UTC")
    hh, mm = cfg.get("daily_generation_time_local", "09:00").split(":")
    cron = f"CRON_TZ={tz} {int(mm)} {int(hh)} * * *"

    ws_abs = os.path.abspath(workspace)
    ws_uri = "file://" + urllib.parse.quote(ws_abs)
    pipeline_script = os.path.join(ws_abs, ".agents", "skills", "viral-shorts-factory", "scripts", "daily_pipeline.py")
    social_script = os.path.join(ws_abs, ".agents", "skills", "viral-shorts-factory", "scripts", "social_manager.py")
    new_sh = os.path.join(ws_abs, ".agents", "skills", "faceless-shorts", "scripts", "new_video.sh")

    prompt = (
        f"Run today's Viral Shorts Factory batch in {ws_abs}: "
        f"1) Run `python3 \"{pipeline_script}\" --workspace \"{ws_abs}\" --config \"{os.path.abspath(config_path)}\" --init-date $(date +%F)` to initialize independent per-agent folders (`agents/agent_1` through `agents/agent_6`, 3 slots each = 18 videos). "
        f"2) Read {os.path.abspath(config_path)} and today's `daily_queue/$(date +%F)/manifest.json`. "
        f"3) Dispatch 6 parallel subagents (locked styles: Agent 1 & 2 = `paper-atlas`, Agent 3 & 4 = `inside-out`, Agent 5 & 6 = `tall-tale`), each writing fresh niche scripts with seamless 0.05s end-to-start viral loop hooks, running `voice.py`, `words.py`, `capture.mjs check`, `cues`, `mix.py`, and `capture.mjs sheet`, inspecting every `review/all.jpg`, and saving final MP4s + QA sheets into each agent's own `agents/agent_<N>/$(date +%F)/renders/` and `qa/` folders. "
        f"4) Run `python3 \"{social_script}\" --workspace \"{ws_abs}\" prepare-batch --manifest \"{ws_abs}/daily_queue/$(date +%F)/manifest.json\"` to generate cover thumbnails, platform-tailored SEO captions/hashtags, and auto-post/stage all 18 videos in **draft mode** at the researched platform posting slots (YouTube, Instagram, TikTok, Snapchat) for one-click publishing. "
        f"5) Present all 18 videos, thumbnails, captions, and QA sheets grouped by agent/channel."
    )

    sidecar = {
        "builtin": "schedule",
        "args": [cron, "agentapi", "new-conversation", "--", prompt],
        "restart_policy": "always",
        "display_name": display_name,
        "description": f"Every day at {hh}:{mm} ({tz}), generates 18 viral-loop shorts across 6 independent agent folders (3 styles: paper-atlas, inside-out, tall-tale) with thumbnails, captions, and draft-mode posting.",
        "workspace_uris": [ws_uri],
        "agent_permissions": {
            "access_grants": [
                f"command(python3 \"{pipeline_script}\")",
                f"command(python3 \"{social_script}\")",
                f"command(bash \"{new_sh}\")",
                "command(node tools/capture.mjs)"
            ]
        },
    }

    out_dir = os.path.join(os.path.expanduser("~"), ".gemini", "config", "sidecars", slug)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "sidecar.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(sidecar, f, indent=2)
    print(f"[✓] Installed '{display_name}' ({cron}) -> {out_path}")
    return out_path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Install Viral Shorts Factory automation")
    p.add_argument("--config", required=True, help="Path to schedule_config.json")
    p.add_argument("--workspace", default=os.getcwd(), help="Workspace root directory")
    p.add_argument("--slug", default="daily-viral-shorts", help="Sidecar kebab-case ID")
    p.add_argument("--name", default="Daily Viral Shorts Batch", help="Display name in Automations tab")
    args = p.parse_args()
    install(os.path.abspath(args.config), args.workspace, args.slug, args.name)
