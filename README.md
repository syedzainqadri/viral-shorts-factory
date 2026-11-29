# Viral Shorts Factory

**Autonomous Multi-Agent AI Video Skill for YouTube Shorts, TikTok, Instagram Reels & Snapchat Spotlight — $0 Local Rendering, Seamless Viral Loop Hooks, Visual QA & Daily Cron Automation.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Format: 9:16 Vertical](https://img.shields.io/badge/Format-1080x1920%209%3A16-blue.svg)](#)
[![Render Cost: $0](https://img.shields.io/badge/Cost-%240%20Local%20TTS%20%2B%20Render-brightgreen.svg)](#)
[![Agents: Multi-Channel](https://img.shields.io/badge/Orchestration-Parallel%20Subagents-purple.svg)](#)

Turn any set of niches into an automated **daily short-form video factory** powered by AI coding agents (Antigravity, Claude Code, Codex). Instead of generic slideshow clips or expensive cloud video APIs, **Viral Shorts Factory** dispatches parallel subagents that write retention-engineered scripts with **seamless end-to-start loop hooks**, render animated 2D/3D scenes in code, synthesize local voiceovers + word-synced captions, inspect every frame on a contact sheet, and stage daily batches for your review before peak algorithm windows.

---

## Why This Exists

Most AI-generated Shorts fail in the first 2 seconds: flat visuals, mismatched captions, clipped text, and awkward endings that kill watch-time retention.

**Viral Shorts Factory** solves this with four production-grade systems:
1. **Seamless Viral Loop Hooks (`0.05s` seam)**: Every script ends mid-thought and flows grammatically into the opening line so viewers watch 2–3 seconds into the replay before realizing it looped.
2. **Signature Visual Styles (100% Customizable)**: Ships with a proven **3-style × 2-clone** multi-channel roster (`paper-atlas`, `inside-out`, `tall-tale`), and lets you swap styles, palettes, voices, or niches in a single JSON config.
3. **Parallel Subagent Orchestration + Visual QA Gate**: Every video is rendered frame-deterministically via headless Chrome, mixed with procedural SFX and ducked background music, and **visually inspected** via a 1-fps contact sheet before delivery.
4. **Algorithm-Timed Daily Automation**: Schedules a daily morning batch (`CRON_TZ`-aware) so all videos and QA sheets are ready for your review window hours before peak **USA, UK, and European** traffic windows.

---

## Architecture

```text
schedule_config.json (Niches, Styles, Voices, Timezone, Platform Slots)
        │
        ▼
[Daily Cron Trigger — e.g. 9:00 AM Local]
        │
        ├──► Agent 1 (paper-atlas) ──► Ancient Engineering (3 slots/day)
        ├──► Agent 1 Clone          ──► Deep Space Mysteries (3 slots/day)
        ├──► Agent 4 (inside-out)   ──► AI & Tech (3 slots/day)
        ├──► Agent 4 Clone          ──► Survival & Physics (3 slots/day)
        ├──► Agent 5 (tall-tale)    ──► Historical Cons (3 slots/day)
        └──► Agent 5 Clone          ──► Unsolved Mysteries (3 slots/day)
                │
                ▼
     [Local Kokoro TTS + Whisper Word Sync + Headless Chrome Render + Audio Mix]
                │
                ▼
     [1-fps QA Contact Sheet Inspection -> daily_queue/YYYY-MM-DD/]
                │
                ▼
     [Daily Human Review & Approval Window] ──► Publish to YT Shorts / TikTok / Reels / Spotlight
```

---

## Default Style Roster (Easily Customizable)

| Style | Visual Aesthetic | Best For |
|---|---|---|
| **`paper-atlas`** | Tactile cut-paper dioramas, parchment maps, gold date ribbons, crimson routes, torn-paper captions | History, engineering, geography, space mysteries |
| **`inside-out`** | Bold flat 2D explainers, x-ray cutaways, progressive diagrams, high-contrast 1–3 word captions | Tech, AI, science mechanisms, survival physics |
| **`tall-tale`** | Expressive 2D bean-head cartoon characters inside a sunny 3D town/world with gliding cameras | True stories, historical cons, mysteries, comedy |

> **Want to change styles?** Edit `"style"` in `templates/schedule_config.template.json` (or `schedule_config.json`) to any `faceless-shorts` style (`paper-atlas`, `inside-out`, `tall-tale`, `deep-dive`, `stick-story`, `night-file`) or point to your own custom style directory.

---

## Researched Global Posting Windows (USA, UK & Europe)

Designed for **international English-speaking traffic** across US (EST/PST), UK (GMT), and Europe (CET), targeting early 30–180 minute velocity ahead of cross-continent overlap peaks:

| Platform | Algorithm Focus | Slot 1 (UK/EU + US Bridge) | Slot 2 (Peak Overlap) | Slot 3 (US Prime Evening) |
|---|---|---|---|---|
| **YouTube Shorts** | 1–3h test-pool swipe-through velocity | `10:30 EST` / `15:30 GMT` | `14:30 EST` / `19:30 GMT` | `18:30 EST` / `23:30 GMT` |
| **TikTok** | 60-min seed batch completion & shares | `08:00 EST` / `13:00 GMT` | `12:00 EST` / `17:00 GMT` | `19:00 EST` / `00:00 GMT` |
| **Instagram Reels** | 30-minute pre-peak indexing + sends | `11:30 EST` / `16:30 GMT` | `13:00 EST` / `18:00 GMT` | `18:00 EST` / `23:00 GMT` |
| **Snapchat Spotlight** | Test-cohort completion (15–30s) | `13:30 EST` / `18:30 GMT` | `16:00 EST` / `21:00 GMT` | `19:30 EST` / `00:30 GMT` |

---

## Quickstart

### 1. Prerequisites
- **Node.js 22+**, **Python 3.10+**, **ffmpeg / ffprobe**, **Google Chrome**
- An AI coding agent that supports skills & subagents (e.g., **Antigravity**, **Claude Code**)

### 2. Install as a Skill (or Standalone Starter Workspace)
Clone this repository into your workspace's `.agents/skills/` directory (or clone it directly as your starter workspace) and run `setup.sh`:
```bash
git clone https://github.com/syedzainqadri/viral-shorts-factory.git .agents/skills/viral-shorts-factory
bash .agents/skills/viral-shorts-factory/setup.sh
```
`setup.sh` automatically links the bundled `faceless-shorts` rendering engine (`engine/faceless-shorts/`), creates `schedule_config.json` from the template, and installs the local TTS/Whisper/Chrome capture dependencies.

### 3. Configure Your Channels, Styles & Timezone
Edit `schedule_config.json` in your workspace to customize your niches, styles, voices, and `timezone`.

### 4. Register the Daily Automation (Antigravity Automations Tab)
```bash
python3 .agents/skills/viral-shorts-factory/scripts/install_automation.py \
  --config schedule_config.json \
  --workspace "$PWD" \
  --slug daily-viral-shorts \
  --name "Daily Viral Shorts Batch"
```
Open the **Automations** tab in Antigravity and enable **Daily Viral Shorts Batch**.

### 5. Manual Batch Initialization & Optional Direct YouTube Upload
To initialize a daily queue manually for any date:
```bash
python3 .agents/skills/viral-shorts-factory/scripts/daily_pipeline.py \
  --workspace "$PWD" \
  --config schedule_config.json \
  --init-date 2026-11-28
```
To enable optional direct YouTube Data API v3 uploads (`scripts/youtube_direct.py`):
```bash
pip install -r .agents/skills/viral-shorts-factory/requirements.txt
# Place your Google Cloud Desktop OAuth client_secret.json in ~/.viral_shorts_sessions/client_secret.json
python3 .agents/skills/viral-shorts-factory/scripts/youtube_direct.py auth --channel channel_1
```

---

## Repository Structure

```text
viral-shorts-factory/
├── SKILL.md                               # Agent skill instructions (loop rules, subagent QA, automation)
├── README.md                              # Documentation & quickstart
├── setup.sh                               # One-command bootstrap for engine, config & dependencies
├── requirements.txt                       # Optional YouTube API & Playwright publishing dependencies
├── LICENSE                                # MIT License
├── engine/
│   └── faceless-shorts/                   # Bundled 2D/3D rendering engine, TTS, Whisper sync & 6 style packs
├── scripts/
│   ├── daily_pipeline.py                  # Portable daily queue & manifest initializer
│   ├── install_automation.py              # Registers CRON_TZ schedule in Antigravity Automations tab
│   ├── seo_engine.py                      # Platform-specific SEO titles, descriptions & hashtags
│   ├── social_connectors.py               # Browser-based social publishing connectors
│   ├── social_manager.py                  # Multi-platform draft/publish orchestrator
│   ├── youtube_direct.py                  # Direct YouTube Data API v3 uploader (OAuth2)
│   └── analytics_tracker.py               # Post-publish performance & pattern tracker
└── templates/
    └── schedule_config.template.json      # Customizable niches, styles, voices & posting slots
```

---

## Contributing & License

Pull requests for new style packs, caption templates, and platform uploaders are welcome. Released under the [MIT License](LICENSE).
