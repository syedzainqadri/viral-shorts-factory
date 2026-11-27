---
name: viral-shorts-factory
description: Multi-agent daily viral shorts factory with seamless end-to-start loop hooks, customizable visual styles (paper-atlas, inside-out, tall-tale, or custom), parallel subagent orchestration, visual QA contact-sheet verification, and Antigravity Automations tab scheduling.
version: 1.0.0
---

# Viral Shorts Factory

Build and automate a **multi-channel faceless shorts pipeline** where parallel subagents generate daily, algorithm-timed, seamlessly looping vertical videos (9:16, 1080×1920) with word-synced captions, sound effects, and visual QA verification before publishing.

## 1. Customization First (`schedule_config.json`)

Everything is driven by `schedule_config.json` (copy from `templates/schedule_config.template.json`). Users can customize **any** of the following:
- **Styles per channel**: Defaults to the proven 3-style × 2-clone roster (`paper-atlas`, `inside-out`, `tall-tale`), or swap in `deep-dive`, `stick-story`, `night-file`, or any custom `faceless-shorts` style.
- **Niches & voices**: Edit `channels[]` (`id`, `niche`, `style`, `voice`).
- **Cadence & timezone**: Edit `timezone` (IANA, e.g. `Asia/Karachi`, `America/New_York`, `Europe/London`), `daily_generation_time_local`, `videos_per_channel_per_day`, and `platforms` posting windows.

## 2. Seamless Viral Loop Hook Standard

Every generated `script.json` **must** use a seamless end-to-start loop:
1. Set `"lead": 0.05` and `"outro": 0.05` (no dead silence at the loop boundary).
2. Write the **final line** so it ends mid-clause or mid-setup and flows **grammatically and rhythmically** straight into the **first line** (e.g., *"...which is how"* → *"one man in a dark suit hijacked a 727..."*).
3. Keep spoken scripts ~95–110 words (~32–46 s), split into 1.5–3.5 s visual cuts with `*` highlighted caption keywords.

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
