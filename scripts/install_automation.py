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
    new_sh = os.path.join(ws_abs, ".agents", "skills", "faceless-shorts", "scripts", "new_video.sh")

    prompt = (
        f"Run today's Viral Shorts Factory batch in {ws_abs}: "
        f"1) Run `python3 \"{pipeline_script}\" --workspace \"{ws_abs}\" --config \"{os.path.abspath(config_path)}\" --init-date $(date +%F)`. "
        f"2) Read {os.path.abspath(config_path)} and today's manifest.json. "
        f"3) Dispatch parallel subagents for every channel/slot using its configured style and voice, "
        f"writing fresh niche scripts with seamless 0.05s end-to-start viral loop hooks, running voice.py, words.py, "
        f"capture.mjs check, cues, mix.py, and capture.mjs sheet, inspecting every review/all.jpg, and rendering final MP4s + QA sheets. "
        f"4) Present all videos and QA sheets for daily user review and wait for approval before any social posting."
    )

    sidecar = {
        "builtin": "schedule",
        "args": [cron, "agentapi", "new-conversation", "--", prompt],
        "restart_policy": "always",
        "display_name": display_name,
        "description": f"Every day at {hh}:{mm} ({tz}), generates daily viral-loop shorts across configured channels for review.",
        "workspace_uris": [ws_uri],
        "agent_permissions": {
            "access_grants": [
                f"command(python3 \"{pipeline_script}\")",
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
