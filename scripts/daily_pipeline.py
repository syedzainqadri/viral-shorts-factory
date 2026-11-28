#!/usr/bin/env python3
"""
Portable Daily Viral Shorts Queue Initializer (Per-Agent Folder Architecture).
Reads schedule_config.json and initializes independent folders per agent:
  agents/<agent_id>/<YYYY-MM-DD>/
    slot_1/ ... slot_N/   (faceless-shorts project dirs)
    renders/              (slot_1.mp4 ... slot_N.mp4)
    thumbnails/           (slot_1_thumb.jpg ... slot_N_thumb.jpg)
    qa/                   (slot_1_sheet.jpg ... slot_N_sheet.jpg)
    metadata/             (slot_1_seo.json ... slot_N_seo.json)
And writes a master daily manifest at daily_queue/<YYYY-MM-DD>/manifest.json.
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
    if not os.path.isdir(skill_dir):
        # Fallback to parent workspace if running inside pipeline_faceless_shorts/
        parent_skill = os.path.join(os.path.dirname(workspace), ".agents", "skills", "faceless-shorts")
        if os.path.isdir(parent_skill):
            skill_dir = parent_skill
    new_sh = os.path.join(skill_dir, "scripts", "new_video.sh")
    if not os.path.isfile(new_sh):
        raise FileNotFoundError(f"faceless-shorts engine not found at {new_sh}")

    day_dir = os.path.join(workspace, "daily_queue", date_str)
    os.makedirs(day_dir, exist_ok=True)

    manifest_path = os.path.join(day_dir, "manifest.json")
    if os.path.exists(manifest_path):
        print(f"[i] Manifest already exists: {manifest_path}")
        return manifest_path

    n_videos = cfg.get("videos_per_channel_per_day", 3)
    platforms_cfg = cfg.get("platforms", {})
    entries = []

    for ch in cfg["channels"]:
        agent_id = ch["id"]
        agent_rel = ch.get("folder", os.path.join("agents", agent_id))
        agent_root = os.path.join(workspace, agent_rel)
        agent_day_dir = os.path.join(agent_root, date_str)

        for sub in ("renders", "thumbnails", "qa", "metadata"):
            os.makedirs(os.path.join(agent_day_dir, sub), exist_ok=True)

        # Persist channel routing metadata inside the agent's root folder
        channel_meta_path = os.path.join(agent_root, "channel.json")
        if not os.path.exists(channel_meta_path):
            with open(channel_meta_path, "w", encoding="utf-8") as cf:
                json.dump({
                    "agent_id": agent_id,
                    "channel_id": ch.get("channel_id", agent_id),
                    "channel_name": ch.get("channel_name", agent_id),
                    "handle": ch.get("handle", f"@{agent_id}"),
                    "source_agent_template": ch.get("source_agent_template", agent_id),
                    "style": ch["style"],
                    "voice": ch.get("voice", "am_michael"),
                    "niche": ch["niche"],
                    "platforms": ch.get("platforms", {}),
                }, cf, indent=2)

        for slot in range(1, n_videos + 1):
            slot_name = f"slot_{slot}"
            proj_dir = os.path.join(agent_day_dir, slot_name)
            if not os.path.exists(proj_dir):
                subprocess.run(["bash", new_sh, ch["style"], slot_name, "--dir", agent_day_dir], check=True)

            slot_idx = slot - 1
            posting_schedule = {}
            for plat_key, plat_info in platforms_cfg.items():
                slots_list = plat_info.get("slots_local") or plat_info.get("slots_local_pkt") or []
                if slot_idx < len(slots_list):
                    posting_schedule[plat_key] = slots_list[slot_idx]

            entries.append({
                "agent_id": agent_id,
                "channel_id": ch.get("channel_id", agent_id),
                "channel_name": ch.get("channel_name", agent_id),
                "handle": ch.get("handle", f"@{agent_id}"),
                "niche": ch["niche"],
                "style": ch["style"],
                "voice": ch.get("voice", "am_michael"),
                "slot": slot,
                "agent_dir": agent_day_dir,
                "project_dir": proj_dir,
                "mp4_path": os.path.join(agent_day_dir, "renders", f"{slot_name}.mp4"),
                "thumbnail_path": os.path.join(agent_day_dir, "thumbnails", f"{slot_name}_thumb.jpg"),
                "qa_sheet": os.path.join(agent_day_dir, "qa", f"{slot_name}_sheet.jpg"),
                "seo_path": os.path.join(agent_day_dir, "metadata", f"{slot_name}_seo.json"),
                "posting_schedule_local": posting_schedule,
                "post_mode": cfg.get("default_post_mode", "draft"),
                "status": "pending_generation",
                "approved": False,
            })

    manifest = {
        "date": date_str,
        "created_at": datetime.datetime.now().isoformat(),
        "timezone": cfg.get("timezone", "Asia/Karachi"),
        "default_post_mode": cfg.get("default_post_mode", "draft"),
        "platforms": platforms_cfg,
        "items": entries,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[✓] Initialized {len(entries)} per-agent slots for {date_str} at {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Initialize daily viral shorts batch")
    p.add_argument("--workspace", default=os.getcwd(), help="Workspace root directory")
    p.add_argument("--config", default="schedule_config.json", help="Path to schedule_config.json")
    p.add_argument("--init-date", default=datetime.date.today().isoformat(), help="Date YYYY-MM-DD")
    args = p.parse_args()
    cfg_path = args.config if os.path.isabs(args.config) else os.path.join(args.workspace, args.config)
    init_day(os.path.abspath(args.workspace), cfg_path, args.init_date)
