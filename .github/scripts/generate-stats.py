#!/usr/bin/env python3
import json
import os
import urllib.request
from html import escape

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "m4rrec0s")
OUT = "profile/stats.svg"

def get_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "m4rrec0s-profile-stats",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)

user = get_json(f"https://api.github.com/users/{USERNAME}")
public_repos = user.get("public_repos", 0)
followers = user.get("followers", 0)
following = user.get("following", 0)
public_gists = user.get("public_gists", 0)

def fmt(value):
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}m".rstrip("0").rstrip(".")
    if value >= 1_000:
        return f"{value / 1_000:.1f}k".rstrip("0").rstrip(".")
    return str(value)

metrics = [
    ("Public Repos", fmt(public_repos)),
    ("Followers", fmt(followers)),
    ("Following", fmt(following)),
]

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="180" viewBox="0 0 495 180" role="img" aria-label="GitHub stats for {escape(USERNAME)}">
  <style>
    .label {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: #c9d1d9; }}
    .value {{ font: 700 28px 'Segoe UI', Ubuntu, Sans-Serif; fill: #0CF25D; }}
    .title {{ font: 700 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #0CF25D; }}
    .muted {{ font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: #8b949e; }}
  </style>
  <rect x="0.5" y="0.5" width="494" height="179" rx="6" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="34" class="title">GitHub Overview</text>
  <text x="24" y="54" class="muted">@{escape(USERNAME)} · public activity</text>

  <line x1="165" y1="76" x2="165" y2="146" stroke="#30363d"/>
  <line x1="330" y1="76" x2="330" y2="146" stroke="#30363d"/>

  <text x="82" y="106" text-anchor="middle" class="value">{metrics[0][1]}</text>
  <text x="82" y="130" text-anchor="middle" class="label">{metrics[0][0]}</text>

  <text x="247.5" y="106" text-anchor="middle" class="value">{metrics[1][1]}</text>
  <text x="247.5" y="130" text-anchor="middle" class="label">{metrics[1][0]}</text>

  <text x="413" y="106" text-anchor="middle" class="value">{metrics[2][1]}</text>
  <text x="413" y="130" text-anchor="middle" class="label">{metrics[2][0]}</text>
</svg>
"""

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)

print(f"Wrote {OUT}")
