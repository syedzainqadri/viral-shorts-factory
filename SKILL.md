---
name: viral-shorts-factory
description: Multi-agent daily viral shorts factory with seamless end-to-start loop hooks, customizable visual styles (paper-atlas, inside-out, tall-tale, or custom), parallel subagent orchestration, visual QA contact-sheet verification, and Antigravity Automations tab scheduling.
version: 1.0.0
---

# Viral Shorts Factory

Build and automate a **multi-channel faceless shorts pipeline** where parallel subagents generate daily, algorithm-timed, seamlessly looping vertical videos (9:16, 1080×1920) with word-synced captions, sound effects, and visual QA verification before publishing.

> **First-time setup:** If `.agents/skills/faceless-shorts` or `schedule_config.json` is not yet present in the workspace, run `bash setup.sh` from this skill's directory to link the bundled `engine/faceless-shorts` engine and initialize `schedule_config.json`.

## 1. Locked 3-Style × 6-Agent Architecture (`schedule_config.json`)

Everything is driven by `schedule_config.json` (copy from `templates/schedule_config.template.json`):
- **Locked Styles (3 styles duplicated across 6 agents)**:
  - **Agents 1 & 2**: `paper-atlas` (Agent 1 style — Ancient Engineering / Deep Space)
  - **Agents 3 & 4**: `inside-out` (Agent 4 style — AI & Tech / Survival Physics)
  - **Agents 5 & 6**: `tall-tale` (Agent 5 style — Historical Cons / Unsolved Mysteries)
- **Independent Per-Agent Folders**: Each agent saves its own daily slots, renders, thumbnails, QA sheets, and SEO metadata under `agents/agent_<N>/YYYY-MM-DD/` (`renders/`, `thumbnails/`, `qa/`, `metadata/`), plus `agents/agent_<N>/channel.json` mapping it 1-to-1 to `channel_<N>` across YouTube, Instagram, TikTok, and Snapchat.
- **Cadence & Draft-Mode Posting**: `videos_per_channel_per_day: 3` (18 videos/day total), `default_post_mode: "draft"`, with researched `platforms` posting windows in `Asia/Karachi` (or any configured IANA timezone).

## 2. Seamless Viral Loop & Monetization Script Standard

Every generated `script.json` **must** follow these rules:
1. **Pre-Script YouTube API Deduplication Gate (Required for Any Connected Channel):** Before writing any new script for any channel configured in `schedule_config.json` (resolve the YouTube channel slug dynamically from `platforms.youtube.channel_slug` or slugified `platforms.youtube.account` / `channel_name`, or discover all connected channels via `list-connected`), query the YouTube Data API v3 to check all existing public and private uploads on that channel:
   ```bash
   python3 "viral-shorts-factory/scripts/youtube_direct.py" list-connected
   python3 "viral-shorts-factory/scripts/youtube_direct.py" list-videos --channel "<channel_name_or_slug>"
   python3 "viral-shorts-factory/scripts/youtube_direct.py" check-duplicate --channel "<channel_name_or_slug>" --topic "<proposed_topic>"
   ```
   Never write or render a topic that overlaps with an existing upload (`EXIT=1`). This same sequence applies identically to every connected channel.
2. **Target Length (28–36s):** Keep spoken scripts **70–90 words (~28–36s)** so completion rates stay high (avoid 43–50s scripts).
3. **1.5-Second Shock Hook:** Open frame 1 mid-action or with a bold contradiction/visual curiosity gap—no slow intros.
4. **Seamless End-to-Start Loop (`"lead": 0.05`, `"outro": 0.05`):** Write the final line so it flows grammatically and rhythmically straight back into the first line (target **95–105%+ AVP**).
5. **Comment-Bait CTA (Final 2–3s):** End with a quick debate/either-or question to drive comments, and pin a question comment immediately upon publishing. Split into 1.5–3.5s visual cuts with `*` highlighted caption keywords.

## 3. Subagent Spawning & Visual QA Gate

For each channel in `schedule_config.json`:
1. Initialize daily slots with `scripts/daily_pipeline.py --init-date YYYY-MM-DD --workspace <dir>`.
2. Launch **parallel subagents** (one per channel/slot). Each subagent must:
   - Read the assigned style's `STYLE.md` and `style-sheet.png`.
   - Write `script.json` (with the seamless loop seam) and `src/shots.js`.
   - Run `voice.py .` → `words.py .` (clear expired `HF_TOKEN` if needed: `env -u HF_TOKEN -u HUGGING_FACE_HUB_TOKEN HF_HUB_DISABLE_IMPLICIT_TOKEN=1`).
   - Run `node tools/capture.mjs check` (must print `CHECK OK`), `node tools/capture.mjs cues`, `py tools/mix.py .`.
   - Generate `node tools/capture.mjs sheet review/all.jpg 1 10` and **visually inspect `review/all.jpg`** (`read_file`) to fix any clipped labels, overlapping captions, or framing issues.
   - Render final MP4 with `node tools/capture.mjs video <out.mp4>`.
3. Present all rendered MP4s and QA contact sheets to the user for **daily review and approval** before any social posting.

## 4. Installing the Daily Automation (Antigravity Automations Tab)

To register the recurring schedule in Antigravity's **Automations** tab, run:
```bash
python3 scripts/install_automation.py \
  --config schedule_config.json \
  --workspace /path/to/workspace \
  --slug daily-viral-shorts \
  --name "Daily Viral Shorts Batch"
```
This writes `~/.gemini/config/sidecars/<slug>/sidecar.json` with `CRON_TZ=<timezone>` so the user can toggle, edit, or run it directly from the UI.
