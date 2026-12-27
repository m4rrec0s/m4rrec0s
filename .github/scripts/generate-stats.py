#!/usr/bin/env python3
"""Gera profile/cards.svg: radar e ranking de linguagens + números do perfil."""
import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "m4rrec0s")
OUT = "profile/cards.svg"
HIDE = {"HTML", "CSS", "Shell", "Kotlin"}  # linguagens fora do ranking
TOP = 6

ACCENT, BG, CARD, LINE = "#1DE9B6", "#000000", "#0B0B10", "#E6EDF3"
COLORS = {
    "TypeScript": "#A259FF", "Python": "#4B8BF5", "JavaScript": "#F1E05A",
    "Go": "#00ADD8", "Blade": "#F7523F", "PHP": "#7A86D1", "Java": "#E08A2E",
}
FALLBACK = ["#FF5FBF", "#FF8A5B", "#7CE38B", "#C9D1D9"]


def request(url, body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{USERNAME}-profile"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def fetch():
    """Lê só dados públicos: repositórios próprios, sem forks."""
    query = """
    query($login: String!, $cursor: String) {
      user(login: $login) {
        pullRequests { totalCount }
        contributionsCollection { totalCommitContributions }
        repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC) {
          totalCount
          pageInfo { hasNextPage endCursor }
          nodes {
            isFork
            stargazerCount
            languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name } }
            }
          }
        }
      }
    }"""
    langs, stars, cursor = {}, 0, None
    while True:
        result = request("https://api.github.com/graphql",
                         {"query": query, "variables": {"login": USERNAME, "cursor": cursor}})
        if result.get("errors"):
            raise SystemExit(f"GraphQL: {result['errors']}")
        user = result["data"]["user"]
        repos = user["repositories"]
        for repo in repos["nodes"]:
            if repo["isFork"]:
                continue
            stars += repo["stargazerCount"]
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                if name not in HIDE:
                    langs[name] = langs.get(name, 0) + edge["size"]
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]
    metrics = [
        ("Repositórios", repos["totalCount"]),
        ("Commits no último ano", user["contributionsCollection"]["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Estrelas recebidas", stars),
    ]
    return langs, metrics


def pct(value):
    return f"{value:.0f}%" if value >= 10 else f"{value:.1f}%".replace(".", ",")


def render(langs, metrics, date):
    top = sorted(langs.items(), key=lambda item: -item[1])[:TOP]
    total = sum(size for _, size in top) or 1
    spare = iter(FALLBACK * 2)
    data = [(name, 100 * size / total, COLORS.get(name) or next(spare)) for name, size in top]

    # Radar (precisa de pelo menos 3 eixos)
    cx, cy, radius = 217, 212, 108
    count = max(len(data), 3)

    def point(index, scale):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        return cx + radius * scale * math.cos(angle), cy + radius * scale * math.sin(angle)

    def polygon(scales):
        return " ".join("%.1f,%.1f" % point(i, s) for i, s in enumerate(scales))

    radar = [f'<polygon points="{polygon([s] * count)}" class="grid"/>' for s in (.25, .5, .75, 1)]
    for i in range(count):
        x, y = point(i, 1)
        radar.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" class="grid"/>')
    peak = max((share for _, share, _ in data), default=1)
    scales = [math.sqrt(share / peak) for _, share, _ in data] + [0] * (count - len(data))
    radar.append(f'<polygon points="{polygon(scales)}" fill="{ACCENT}" fill-opacity=".3" '
                 f'stroke="{ACCENT}" stroke-width="2" stroke-linejoin="round"/>')
    for i, (name, _, _) in enumerate(data):
        x, y = point(i, scales[i])
        radar.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{ACCENT}"/>')
        x, y = point(i, 1.12)
        side = x - cx
        anchor = "middle" if abs(side) < 5 else ("start" if side > 0 else "end")
        shift = 5 if abs(side) >= 5 else (0 if y < cy else 10)
        radar.append(f'<text x="{x:.1f}" y="{y + shift:.1f}" text-anchor="{anchor}" class="text">{escape(name)}</text>')

    # Ranking
    left, width = 454, 376
    bars, x = [], left
    for name, share, color in data:
        size = width * share / 100
        bars.append(f'<rect x="{x:.1f}" y="66" width="{size:.1f}" height="10" fill="{color}" clip-path="url(#pill)"/>')
        x += size
    for i, (name, share, color) in enumerate(data):
        y = 108 + i * 41
        bars.append(
            f'<circle cx="{left + 6}" cy="{y - 5}" r="6" fill="{color}"/>'
            f'<text x="{left + 22}" y="{y}" class="text big">{escape(name)}</text>'
            f'<text x="{left + width}" y="{y}" text-anchor="end" class="accent big">{pct(share)}</text>'
            f'<rect x="{left}" y="{y + 9}" width="{width}" height="4" rx="2" fill="#1F2027"/>'
            f'<rect x="{left}" y="{y + 9}" width="{max(4, width * share / peak):.1f}" height="4" rx="2" fill="{color}"/>')

    # Números
    cells = []
    for i, (label, value) in enumerate(metrics):
        x = 36 + i * 207
        shown = "—" if value is None else f"{value:,}".replace(",", ".")
        if i:
            cells.append(f'<line x1="{x - 20}" y1="424" x2="{x - 20}" y2="484" stroke="#2A2B33"/>')
        cells.append(f'<text x="{x}" y="440" class="text">{escape(label)}</text>'
                     f'<text x="{x}" y="478" class="accent number">{shown}</text>')

    summary = ", ".join(f"{name} {pct(share)}" for name, share, _ in data)
    nl = "\n  "
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="514" viewBox="0 0 860 514" role="img" aria-label="Linguagens de {escape(USERNAME)}: {escape(summary)}">
  <style>
    text {{ font-family: 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; font-size: 15px; }}
    .text {{ fill: #F0F6FC; }}
    .accent {{ fill: {ACCENT}; }}
    .big {{ font-size: 17px; }}
    .number {{ font-size: 28px; }}
    .note {{ fill: #B1BAC4; font-size: 13px; }}
    .grid {{ fill: none; stroke: #33343D; }}
    .card {{ fill: {CARD}; stroke: {LINE}; stroke-width: 1.5; }}
  </style>
  <clipPath id="pill"><rect x="{left}" y="66" width="{width}" height="10" rx="5"/></clipPath>
  <rect width="860" height="514" rx="6" fill="{BG}"/>
  <rect x="12" y="12" width="410" height="376" rx="8" class="card"/>
  <rect x="434" y="12" width="414" height="376" rx="8" class="card"/>
  <rect x="12" y="400" width="836" height="102" rx="8" class="card"/>
  <text x="34" y="46" class="accent big">Radar de linguagens</text>
  <text x="{left}" y="46" class="accent big">Principais linguagens</text>
  {nl.join(radar)}
  <text x="34" y="372" class="note">Proporção de código por linguagem, escala raiz quadrada</text>
  {nl.join(bars)}
  <text x="{left}" y="372" class="note">atualizado em {date}</text>
  {nl.join(cells)}
</svg>
"""


def main():
    langs, metrics = fetch()
    date = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as file:
        file.write(render(langs, metrics, date))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
