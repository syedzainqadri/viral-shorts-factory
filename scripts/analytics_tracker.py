#!/usr/bin/env python3
"""
Analytics Tracker & Viral Feedback Loop.

Stores all published posts in analytics/posts_log.json, updates engagement
metrics (via Playwright creator studio scraping or Zapier YouTube/IG reports),
identifies viral winners vs. underperformers, and writes winning_patterns.json
+ next_batch_recommendations.md so the production pipeline doubles down on
what works.
"""

from __future__ import annotations

import json
import datetime
from pathlib import Path
from typing import Dict, Any, List


def ensure_analytics_dir(workspace: Path) -> Path:
    d = workspace / "analytics"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_posts_log(workspace: Path) -> List[Dict[str, Any]]:
    p = ensure_analytics_dir(workspace) / "posts_log.json"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def save_posts_log(workspace: Path, posts: List[Dict[str, Any]]) -> Path:
    p = ensure_analytics_dir(workspace) / "posts_log.json"
    p.write_text(json.dumps(posts, indent=2), encoding="utf-8")
    return p


def record_post(
    workspace: Path,
    video_id: str,
    platform: str,
    topic: str,
    niche: str,
    style: str,
    mp4_path: str,
    post_url: str = "",
    hashtags: List[str] | None = None,
    status: str = "published",
) -> Dict[str, Any]:
    posts = load_posts_log(workspace)
    entry = {
        "id": f"{video_id}_{platform}_{int(datetime.datetime.now().timestamp())}",
        "video_id": video_id,
        "platform": platform,
        "topic": topic,
        "niche": niche,
        "style": style,
        "mp4_path": mp4_path,
        "post_url": post_url,
        "hashtags": hashtags or [],
        "status": status,
        "published_at": datetime.datetime.now().isoformat(),
        "metrics": {
            "views": 0,
            "likes": 0,
            "comments": 0,
            "shares": 0,
            "last_synced": None,
        },
    }
    posts.append(entry)
    save_posts_log(workspace, posts)
    return entry


def update_metrics(
    workspace: Path,
    post_id: str,
    views: int,
    likes: int = 0,
    comments: int = 0,
    shares: int = 0,
) -> bool:
    posts = load_posts_log(workspace)
    for item in posts:
        if item["id"] == post_id or item["video_id"] == post_id:
            item["metrics"] = {
                "views": int(views),
                "likes": int(likes),
                "comments": int(comments),
                "shares": int(shares),
                "last_synced": datetime.datetime.now().isoformat(),
            }
            save_posts_log(workspace, posts)
            return True
    return False


def viral_score(metrics: Dict[str, Any]) -> float:
    views = max(metrics.get("views", 0), 0)
    likes = metrics.get("likes", 0)
    comments = metrics.get("comments", 0)
    shares = metrics.get("shares", 0)
    if views == 0:
        return 0.0
    engagement_rate = (likes + comments * 2.5 + shares * 4.0) / views
    return round(views * (1.0 + engagement_rate * 10.0), 2)


def analyze_winners(workspace: Path) -> Dict[str, Any]:
    """Rank posts, extract winning niches/styles/hashtags, and write recommendations."""
    posts = load_posts_log(workspace)
    scored = []
    for p in posts:
        m = p.get("metrics", {})
        s = viral_score(m)
        scored.append({**p, "viral_score": s})

    scored.sort(key=lambda x: x["viral_score"], reverse=True)
    winners = [x for x in scored if x["viral_score"] > 0][:5]
    underperformers = [x for x in reversed(scored) if x.get("metrics", {}).get("views", 0) >= 0][:5]

    niche_scores: Dict[str, float] = {}
    style_scores: Dict[str, float] = {}
    tag_scores: Dict[str, float] = {}

    for item in scored:
        sc = item["viral_score"]
        niche_scores[item["niche"]] = niche_scores.get(item["niche"], 0.0) + sc
        style_scores[item["style"]] = style_scores.get(item["style"], 0.0) + sc
        for tag in item.get("hashtags", []):
            tag_scores[tag] = tag_scores.get(tag, 0.0) + sc

    top_niches = [k for k, _ in sorted(niche_scores.items(), key=lambda kv: kv[1], reverse=True)[:3]]
    top_styles = [k for k, _ in sorted(style_scores.items(), key=lambda kv: kv[1], reverse=True)[:3]]
    top_hashtags = [k for k, _ in sorted(tag_scores.items(), key=lambda kv: kv[1], reverse=True)[:8]]

    report = {
        "generated_at": datetime.datetime.now().isoformat(),
        "total_posts": len(posts),
        "top_niches": top_niches,
        "top_styles": top_styles,
        "top_hashtags": top_hashtags,
        "winners": [
            {
                "video_id": w["video_id"],
                "platform": w["platform"],
                "topic": w["topic"],
                "niche": w["niche"],
                "style": w["style"],
                "views": w["metrics"]["views"],
                "viral_score": w["viral_score"],
            }
            for w in winners
        ],
        "underperformers": [
            {
                "video_id": u["video_id"],
                "platform": u["platform"],
                "topic": u["topic"],
                "views": u["metrics"].get("views", 0),
                "viral_score": u["viral_score"],
            }
            for u in underperformers
        ],
    }

    analytics_dir = ensure_analytics_dir(workspace)
    (analytics_dir / "winning_patterns.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# Viral Shorts Analytics & Next Batch Recommendations",
        f"- Generated: `{report['generated_at']}`",
        f"- Total Tracked Posts: `{report['total_posts']}`",
        "",
        "## Double Down On",
        f"- **Top Niches:** {', '.join(top_niches) if top_niches else 'Pending first metrics sync'}",
        f"- **Top Styles:** {', '.join(top_styles) if top_styles else 'Pending first metrics sync'}",
        f"- **Top Hashtags:** {' '.join(top_hashtags) if top_hashtags else 'Pending first metrics sync'}",
        "",
        "## Top Performing Videos",
    ]
    if winners:
        for w in report["winners"]:
            md_lines.append(
                f"- `{w['video_id']}` ({w['platform']}) — **{w['views']} views** | score `{w['viral_score']}` | {w['topic']}"
            )
    else:
        md_lines.append("- No synced view metrics yet. Run `social_manager.py sync-analytics` after publishing.")

    (analytics_dir / "next_batch_recommendations.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report
