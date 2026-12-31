"""Render GitHub contributions and anime activity as profile SVGs.

contributions: an underwater calendar of daily GitHub activity.
anime: every MyAnimeList entry is a test case. Completed passes, watching runs, on hold is skipped,
  dropped fails, plan to watch is todo.

Usage:
  GITHUB_TOKEN=... GITHUB_USER=syharipf MAL_USER=Syharipf python3 scripts/test_report.py OUT_DIR
  python3 scripts/test_report.py --check    # run the self-check
"""
import base64
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date contributionCount contributionLevel } } } } } }"""

LEVELS = ["FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", bar="#161b22", text="#c9d1d9", muted="#8b949e",
                 pending="#161b22", skipped="#21262d", scanner="#58a6ff", ok="#3fb950", warn="#d29922", fail="#f85149",
                 run="#d29922", badge_text="#0d1117",
                 levels=["#0e4429", "#006d32", "#26a641", "#39d353"]),
    "light": dict(bg="#ffffff", border="#d0d7de", bar="#f6f8fa", text="#1f2328", muted="#656d76",
                  pending="#f6f8fa", skipped="#ebedf0", scanner="#0969da", ok="#1a7f37", warn="#9a6700", fail="#cf222e",
                  run="#bf8700", badge_text="#ffffff",
                  levels=["#9be9a8", "#40c463", "#30a14e", "#216e39"]),
}

CELL, GAP = 11, 3
STEP = CELL + GAP
WIDTH = 814
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
UA = {"User-Agent": "Mozilla/5.0 (profile test-report)"}

# MAL status code -> (test outcome, theme color, MAL label)
MAL_STATUS = {2: ("passed", "ok", "completed"), 1: ("running", "scanner", "watching"),
              3: ("skipped", "warn", "on hold"), 4: ("failed", "fail", "dropped"),
              6: ("todo", "muted", "plan to watch")}


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def fetch_anime(user):
    """Whole public anime list from MAL's list JSON (300 entries per page)."""
    items = []
    while True:
        url = f"https://myanimelist.net/animelist/{user}/load.json?status=7&offset={len(items)}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as resp:
            page = json.load(resp)
        items += page
        if len(page) < 300:
            return items


def cover(url):
    """Covers must be embedded: GitHub serves SVGs as images, which cannot load external files."""
    url = url.split("?")[0].replace("/r/192x272/", "/r/96x136/")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as resp:
        return "data:image/jpeg;base64," + base64.b64encode(resp.read()).decode()


def recent(items, n=3):
    return sorted(items, key=lambda a: a.get("updated_at") or 0, reverse=True)[:n]


def frame(width, height, title, command, t):
    """Terminal window: background, title bar, and the command line."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="{FONT}" font-size="12">',
           f'<title>{html.escape(title)}</title>',
           f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="8" fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<path d="M.5 32.5V8.5a8 8 0 0 1 8-8h{width - 17}a8 8 0 0 1 8 8v24z" fill="{t["bar"]}" stroke="{t["border"]}"/>']
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        out.append(f'<circle cx="{20 + i * 16}" cy="16.5" r="5" fill="{c}"/>')
    out.append(f'<text x="{width / 2}" y="21" text-anchor="middle" fill="{t["muted"]}">{html.escape(title)}</text>')
    out.append(f'<text x="20" y="58" fill="{t["text"]}"><tspan fill="{t["ok"]}">$</tspan> {html.escape(command)}</text>')
    return out


def fade_in(delay, dur=0.5):
    """One-shot fade that keeps the element hidden until `delay` seconds."""
    total = delay + dur
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{delay / total:.3f};1" '
            f'dur="{total}s" fill="freeze"/>')


def render(login, weeks, t):
    x0, y0 = 102, 112
    width = x0 + max(53, len(weeks)) * STEP + 92
    dark = t is THEMES["dark"]
    surface, deep, ink, muted, current = (
        ("#0c0d10", "#08182b", "#f3f2fa", "#b9c9df", "#4baebc") if dark else
        ("#f6f8ff", "#dceef8", "#222344", "#495672", "#397f96")
    )
    palette = (["#10263a", "#35234f", "#50326f", "#6c4894", "#9066b6"] if dark else
               ["#c9dfec", "#c4b0df", "#aa8dcf", "#8054ab", "#66359a"])
    glyphs = ("·", ".", "+", "*", "#")
    counts = [d["contributionCount"] for week in weeks for d in week["contributionDays"]]
    summary = f"{sum(counts):,} contributions across {sum(map(bool, counts))} active days"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="280" '
        f'viewBox="0 0 {width} 280" role="img" aria-labelledby="heading summary">',
        f'<title id="heading">GitHub contributions · {html.escape(login)}</title>',
        f'<desc id="summary">{summary}</desc>',
        '<defs><linearGradient id="water" x2="0" y2="100%">',
        f'<stop stop-color="{surface}"/><stop offset="55%" stop-color="{deep}"/>'
        f'<stop offset="100%" stop-color="{surface}"/></linearGradient></defs>',
        f'<rect width="{width}" height="280" rx="10" fill="url(#water)"/>',
        f'<path d="M24 44H{width - 24} M24 241H{width - 24}" stroke="{muted}" opacity=".22"/>',
        f'<g font-family="system-ui,sans-serif" fill="{ink}">',
        '<text x="24" y="29" font-size="17" font-weight="600">GitHub contributions</text>',
        f'<text x="{width - 24}" y="29" text-anchor="end" fill="{muted}" font-size="12">'
        f'{html.escape(login)}</text>',
        f'<text x="24" y="264" font-size="13">{summary}</text>',
        '</g>',
    ]

    # The reef frames the grid, leaving every calendar tile unobstructed.
    out.append(f'<g aria-hidden="true" fill="none" stroke="{current}" opacity=".45">')
    for edge in (0, width):
        direction = 1 if edge == 0 else -1
        for offset in (0, 15, 29):
            out.append(f'<path transform="translate({edge} {offset}) scale({direction} 1)" '
                       'd="M0 197C88 178 4 123 44 87S102 69 92 57" '
                       'stroke-width="2" stroke-dasharray="1 4" stroke-linecap="round"/>')
    out.append('</g>')
    creatures = [
        (.24, 59, (" .---. ", "(@@@@)", " :|:| ", " .: . "), "#a67bd1"),
        (.53, 62, ("      _..----.._       /", "  _.-'::++++:::`---._/ ", "<(o)::::::::::---.___/ ", "  `---.___.---'        "), current),
        (.72, 217, ("    .-+++-.    ", " <==(@#@)==>   ", "    `-+++-'    "), "#a67bd1"),
        (.35, 221, (" o O o O o O o O o O o O o O o O o O ", "  .|  :|  .|  :|  .|  :|  .|  :|  .| "), current),
    ]
    out.append(f'<g aria-hidden="true" font-family="{FONT}" font-size="9" text-anchor="middle" xml:space="preserve">')
    for position, top, lines, color in creatures:
        for row, line in enumerate(lines):
            out.append(f'<text x="{width * position:.1f}" y="{top + row * 6}" '
                       f'fill="{color}">{html.escape(line)}</text>')
    out.append('</g>')

    out.append(f'<g font-family="system-ui,sans-serif" font-size="10" fill="{muted}">')
    last_col, previous_month = -3, None
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            month = day["date"][:7]
            if month != previous_month and col - last_col >= 3:
                label = datetime.strptime(month, "%Y-%m").strftime("%b")
                out.append(f'<text x="{x0 + col * STEP}" y="104">{label}</text>')
                last_col = col
            previous_month = month
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{x0 - 29}" y="{y0 + row * STEP + 9}">{label}</text>')
    lx = width - 142
    out.append(f'<text x="{lx - 7}" y="263" text-anchor="end">Less</text>')
    out.append(f'<text x="{lx + 5 * STEP + 3}" y="263">More</text></g>')

    out.append(f'<g font-family="{FONT}" font-size="9" font-weight="700" text-anchor="middle">')
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = (datetime.strptime(day["date"], "%Y-%m-%d").weekday() + 1) % 7
            x, y = x0 + col * STEP, y0 + row * STEP
            level = day["contributionLevel"]
            index = LEVELS.index(level) + 1 if level in LEVELS else 0
            foreground = "#faf4ff" if dark or index >= 3 else "#34234b"
            out.append(f'<g><title>{day["date"]}: {day["contributionCount"]} contributions</title>'
                       f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{palette[index]}" '
                       f'stroke="{muted}" stroke-opacity=".3" stroke-width=".6"/>'
                       f'<text x="{x + CELL / 2}" y="{y + 8}" fill="{foreground}">{glyphs[index]}</text></g>')
    out.append('</g>')
    for i, color in enumerate(palette):
        out.append(f'<rect x="{lx + i * STEP}" y="254" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')
    out.append("</svg>")
    return "\n".join(out)


def render_anime(user, items, covers, t):
    width, height = WIDTH, 382
    counts = {code: sum(1 for a in items if a["status"] == code) for code in MAL_STATUS}
    failed = counts[4]
    out = frame(width, height, f"anime.spec.ts — {user} @ MyAnimeList",
                "qa run --suite anime --source myanimelist", t)
    badge, color = ("FAIL", t["fail"]) if failed else ("PASS", t["ok"])
    out.append(f'<rect x="20" y="68" width="44" height="18" rx="3" fill="{color}"/>'
               f'<text x="42" y="81" text-anchor="middle" font-weight="700" fill="{t["badge_text"]}">{badge}</text>'
               f'<text x="74" y="81" fill="{t["text"]}">profile/<tspan font-weight="700">anime.spec.ts</tspan></text>')
    out.append(f'<text x="20" y="112" font-size="10" fill="{t["muted"]}">RECENTLY UPDATED</text>')

    # one card per recently updated entry
    card_w = (width - 40 - 32) // 3
    for i, (a, img) in enumerate(zip(recent(items), covers)):
        x, y = 20 + i * (card_w + 16), 122
        title = a["anime_title_eng"] or a["anime_title"]
        short = title if len(title) <= 22 else title[:21] + "…"
        outcome, key, label = MAL_STATUS.get(a["status"], ("todo", "muted", "?"))
        mark = {"passed": "✓", "running": "▶", "skipped": "○", "failed": "✗"}.get(outcome, "·")
        seen, total = a["num_watched_episodes"], a["anime_num_episodes"]
        bar = 136 * min(seen / total, 1) if total else 0
        score = f'★ {a["score"]}' if a["score"] else "★ –"
        tx = x + 77
        out.append(f'<g>{fade_in(0.2 + 0.25 * i)}<title>{html.escape(title)}</title>'
                   f'<rect x="{x}" y="{y}" width="{card_w}" height="100" rx="6" fill="{t["bar"]}" stroke="{t["border"]}"/>'
                   f'<image href="{img}" x="{x + 10}" y="{y + 10}" width="57" height="80" preserveAspectRatio="xMidYMid slice"/>'
                   f'<text x="{tx}" y="{y + 26}" font-weight="700" fill="{t["text"]}">{html.escape(short)}</text>'
                   f'<text x="{tx}" y="{y + 46}" fill="{t[key]}">{mark} {label}</text>'
                   f'<rect x="{tx}" y="{y + 56}" width="136" height="6" rx="3" fill="{t["skipped"]}"/>'
                   f'<rect x="{tx}" y="{y + 56}" width="{bar:.1f}" height="6" rx="3" fill="{t[key]}"/>'
                   f'<text x="{tx}" y="{y + 82}" fill="{t["muted"]}">ep {seen}/{total or "?"}  {score}</text></g>')

    # stacked outcome bar, grows once
    bar_w, y = width - 40, 246
    out.append(f'<clipPath id="grow"><rect x="20" y="{y}" width="{bar_w}" height="10" rx="5">'
               f'<animate attributeName="width" values="0;0;{bar_w}" keyTimes="0;0.5;1" dur="2s" fill="freeze"/>'
               f'</rect></clipPath><g clip-path="url(#grow)"><rect x="20" y="{y}" width="{bar_w}" height="10" fill="{t["skipped"]}"/>')
    x = 20
    for code, (_, key, _) in MAL_STATUS.items():
        w = bar_w * counts[code] / len(items) if items else 0
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="10" fill="{t[key]}"/>')
        x += w
    out.append("</g>")
    legend = " · ".join(f"{o} = {label}" for o, _, label in MAL_STATUS.values())
    out.append(f'<text x="20" y="{y + 26}" font-size="10" fill="{t["muted"]}">{legend}</text>')

    # jest-style summary
    scores = [a["score"] for a in items if a["score"]]
    tests = ", ".join(f'<tspan fill="{t[key]}"{" font-weight=\"700\"" if code == 2 else ""}>{counts[code]} {o}</tspan>'
                      for code, (o, key, _) in MAL_STATUS.items())
    rows = [
        ("Tests:", f"{tests}, {len(items)} total"),
        ("Assertions:", f'{sum(a["num_watched_episodes"] for a in items):,} episodes watched'),
        ("Mean score:", f"{sum(scores) / len(scores):.2f} / 10 ({len(scores)} rated)" if scores else "–"),
        ("Ran at:", f'<tspan fill="{t["muted"]}">{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC</tspan>'),
    ]
    out.append(f"<g>{fade_in(1.2)}")
    for i, (label, value) in enumerate(rows):
        out.append(f'<text x="20" y="{y + 56 + i * 19}" fill="{t["text"]}"><tspan font-weight="700">{label}</tspan>'
                   f'<tspan x="120">{value}</tspan></text>')
    out.append("</g></svg>")
    return "\n".join(out)


def check():
    weeks = [{"contributionDays": [{"date": f"2026-01-0{d}", "contributionCount": d % 2,
                                    "contributionLevel": "FIRST_QUARTILE" if d % 2 else "NONE"}
                                   for d in range(4, 8)]}]
    for theme in THEMES.values():
        svg = render("demo", weeks, theme)
        assert "2 contributions across 2 active days" in svg
        assert "2026-01-05: 1 contributions" in svg
    anime = [{"status": st, "score": sc, "num_watched_episodes": 3, "anime_num_episodes": 0,
              "anime_title": "A" * 30, "anime_title_eng": "", "updated_at": i}
             for i, (st, sc) in enumerate([(2, 8), (2, 6), (1, 0), (4, 3)])]
    assert [a["updated_at"] for a in recent(anime)] == [3, 2, 1]
    svg = render_anime("demo", anime, ["data:,"] * 3, THEMES["light"])
    assert "2 passed" in svg and "1 failed" in svg and ">FAIL<" in svg and "5.67 / 10" in svg
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit()
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "dist"
    login, mal_user = os.environ["GITHUB_USER"], os.environ["MAL_USER"]
    weeks = fetch(login, os.environ["GITHUB_TOKEN"])
    anime = fetch_anime(mal_user)
    covers = [cover(a["anime_image_path"]) for a in recent(anime)]
    os.makedirs(out_dir, exist_ok=True)
    if os.environ.get("RENDER_CONTRIBUTIONS_ANIMATION") == "1":
        calendar = [
            {"column": col, "row": (datetime.fromisoformat(day["date"]).weekday() + 1) % 7,
             "date": day["date"], "count": day["contributionCount"]}
            for col, week in enumerate(weeks) for day in week["contributionDays"]
        ]
        with open(os.path.join(out_dir, "contributions.json"), "w") as f:
            json.dump(calendar, f)
    for name, theme in THEMES.items():
        with open(os.path.join(out_dir, f"test-report-{name}.svg"), "w") as f:
            f.write(render(login, weeks, theme))
        with open(os.path.join(out_dir, f"anime-{name}.svg"), "w") as f:
            f.write(render_anime(mal_user, anime, covers, theme))
