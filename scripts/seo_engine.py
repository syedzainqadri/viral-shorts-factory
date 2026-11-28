#!/usr/bin/env python3
"""
Zero-API-Key SEO & Caption Engine for Short-Form Video.

Generates platform-tailored titles, descriptions, hooks, and hashtag sets
for YouTube Shorts, Instagram Reels, TikTok, and Snapchat Spotlight,
and incorporates winning patterns from analytics/winning_patterns.json.
"""

from __future__ import annotations

import re
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

NICHE_KEYWORDS = {
    "ancient": ["ancienthistory", "engineering", "lostcivilization", "historyfacts", "architecture"],
    "space": ["deepspace", "astronomy", "universe", "spacemysteries", "cosmos"],
    "ai": ["artificialintelligence", "tech", "machinelearning", "futuretech", "aitools"],
    "survival": ["survival", "physics", "sciencefacts", "whatif", "lifehacks"],
    "cons": ["truestory", "history", "storytime", "conartist", "crazyhistory"],
    "mysteries": ["unsolvedmysteries", "mystery", "truecrime", "creepyfacts", "unexplained"],
}

PLATFORM_LIMITS = {
    "youtube": {"title_max": 95, "caption_max": 4500, "hashtag_count": 4, "required_tag": "#Shorts"},
    "tiktok": {"title_max": 90, "caption_max": 2000, "hashtag_count": 5, "required_tag": "#fyp"},
    "instagram": {"title_max": 90, "caption_max": 2100, "hashtag_count": 7, "required_tag": "#reels"},
    "snapchat": {"title_max": 80, "caption_max": 240, "hashtag_count": 4, "required_tag": "#spotlight"},
}


def _extract_keywords(text: str, niche: str, limit: int = 6) -> List[str]:
    tags: List[str] = []
    niche_l = niche.lower()
    for key, preset in NICHE_KEYWORDS.items():
        if key in niche_l:
            tags.extend(preset)
    words = re.findall(r"[a-zA-Z]{4,16}", f"{niche} {text}".lower())
    stop = {"this", "that", "with", "from", "they", "have", "what", "when", "your", "about", "there", "which"}
    for w in words:
        if w not in stop and w not in tags:
            tags.append(w)
    return tags[:limit]


def load_winning_hints(analytics_dir: Optional[Path] = None) -> Dict[str, Any]:
    if not analytics_dir:
        return {}
    p = analytics_dir / "winning_patterns.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def generate_seo_package(
    topic: str,
    niche: str,
    style: str,
    script_text: str = "",
    analytics_dir: Optional[Path] = None,
    channel_handle: str = "@channel_1",
) -> Dict[str, Dict[str, Any]]:
    """Return platform-optimized title, caption, hashtags, and keywords for all 4 platforms."""
    clean_topic = topic.strip().rstrip(".")
    first_sentence = script_text.strip().split(".")[0].strip() if script_text.strip() else clean_topic
    if len(first_sentence) > 140:
        hook = first_sentence[:140].rsplit(" ", 1)[0]
    else:
        hook = first_sentence or clean_topic

    hints = load_winning_hints(analytics_dir)
    top_tags = hints.get("top_hashtags", [])
    base_keywords = _extract_keywords(f"{topic} {script_text}", niche, limit=8)
    merged_keywords = list(dict.fromkeys([t.lstrip("#") for t in top_tags] + base_keywords))

    package: Dict[str, Dict[str, Any]] = {}
    for plat, cfg in PLATFORM_LIMITS.items():
        hashtags = [f"#{kw}" for kw in merged_keywords[: cfg["hashtag_count"] - 1]]
        if cfg["required_tag"] not in hashtags:
            hashtags.append(cfg["required_tag"])
        tag_str = " ".join(hashtags)

        if plat == "youtube":
            title = f"{clean_topic[: cfg['title_max'] - 8]} #Shorts"
            caption = (
                f"{hook}.\n\n"
                f"Watch till the end to see how this actually happened.\n"
                f"Niche: {niche} | Style: {style}\n\n"
                f"{tag_str}"
            )[: cfg["caption_max"]]
        elif plat == "tiktok":
            title = clean_topic[: cfg["title_max"]]
            caption = (
                f"{hook} — wait for the twist.\n"
                f"Full breakdown & part 2 on YouTube ({channel_handle}) 👆\n"
                f"{tag_str}"
            )[: cfg["caption_max"]]
        elif plat == "instagram":
            title = clean_topic[: cfg["title_max"]]
            caption = (
                f"{hook}\n\n"
                f"Full deep-dive & series on YouTube 👉 {channel_handle} (link in bio)\n"
                f"Save this & send it to someone who needs to see it.\n\n"
                f"{tag_str}"
            )[: cfg["caption_max"]]
        else:  # snapchat
            title = clean_topic[: cfg["title_max"]]
            caption = f"{hook} | More on YT: {channel_handle} {tag_str}"[: cfg["caption_max"]]

        package[plat] = {
            "title": title,
            "caption": caption,
            "hashtags": hashtags,
            "keywords": merged_keywords[:6],
        }

    return package
