#!/usr/bin/env python3
"""
Portable Daily Viral Shorts Queue Initializer.
Reads schedule_config.json and initializes daily_queue/YYYY-MM-DD/manifest.json.
"""

import os
import json
import argparse
import datetime
import subprocess


def init_day(workspace: str, config_path: str, date_str: str) -> str:
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    skill_dir = os.path.join(workspace, ".agents", "skills", "faceless-shorts")
    new_sh = os.path.join(skill_dir, "scripts", "new_video.sh")
    if not os.path.isfile(new_sh):
        raise FileNotFoundError(f"faceless-shorts engine not found at {new_sh}")

    day_dir = os.path.join(workspace, "daily_queue", date_str)
    os.makedirs(day_dir, exist_ok=True)
    os.makedirs(os.path.join(day_dir, "renders"), exist_ok=True)
    os.makedirs(os.path.join(day_dir, "qa"), exist_ok=True)

    manifest_path = os.path.join(day_dir, "manifest.json")
    if os.path.exists(manifest_path):
        print(f"[i] Manifest already exists: {manifest_path}")
        return manifest_path

    n_videos = cfg.get("videos_per_channel_per_day", 3)
    entries = []
    for ch in cfg["channels"]:
        for slot in range(1, n_videos + 1):
            proj_name = f"{ch['id']}_slot{slot}"
            proj_dir = os.path.join(day_dir, proj_name)
            if not os.path.exists(proj_dir):
                subprocess.run(["bash", new_sh, ch["style"], proj_name, "--dir", day_dir], check=True)
            entries.append({
                "channel": ch["id"],
                "niche": ch["niche"],
                "style": ch["style"],
                "voice": ch.get("voice", "am_michael"),
                "slot": slot,
                "project_dir": proj_dir,
                "mp4_path": os.path.join(day_dir, "renders", f"{proj_name}.mp4"),
                "qa_sheet": os.path.join(day_dir, "qa", f"{proj_name}_sheet.jpg"),
                "status": "pending_generation",
                "approved": False,
            })

    manifest = {
        "date": date_str,
        "created_at": datetime.datetime.now().isoformat(),
        "platforms": cfg.get("platforms", {}),
        "items": entries,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[✓] Initialized {len(entries)} slots for {date_str} at {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Initialize daily viral shorts batch")
    p.add_argument("--workspace", default=os.getcwd(), help="Workspace root directory")
    p.add_argument("--config", default="schedule_config.json", help="Path to schedule_config.json")
    p.add_argument("--init-date", default=datetime.date.today().isoformat(), help="Date YYYY-MM-DD")
    args = p.parse_args()
    cfg_path = args.config if os.path.isabs(args.config) else os.path.join(args.workspace, args.config)
    init_day(os.path.abspath(args.workspace), cfg_path, args.init_date)
