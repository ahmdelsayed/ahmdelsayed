#!/usr/bin/env python3
"""Draw the profile stats card from the same data file as the totals panel.

Nothing here is typed by hand and nothing is fetched here: fetch_contributions.py
puts every number in data/contributions.json on the same run, so the card can
never disagree with the contribution totals above it.

The grade is computed, not chosen. The rule, stated once:

    points = min(4, total contributions // 100)      # up to 4 for the year
           + min(3, stars // 2)                      # up to 3 for stars
           + min(2, pull_requests // 5)              # up to 2 for PRs
           + min(2, contributed_to // 4)             # up to 2 for other repos
           + (1 if longest_streak >= 7 else 0)       # one for a real streak

    A >= 10, B >= 7, C >= 4, D below that.

So the letter moves with the real numbers and cannot flatter the page.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 860
PAD = 26.0
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES = {
    "dark": dict(bg="#0B0F14", edge="#1E2630", head="#5B9DFF", num="#E6EDF3",
                 label="#8B98A5", chip="#101A26", chip_edge="#22405F", grade="#5B9DFF"),
    "light": dict(bg="#FFFFFF", edge="#D8DEE6", head="#2F6FD0", num="#1F2328",
                  label="#57606A", chip="#F3F7FC", chip_edge="#C9D8EA", grade="#2F6FD0"),
}


def grade(total, stars, prs, contributed, longest):
    points = min(4, total // 100) + min(3, stars // 2) + min(2, prs // 5) \
        + min(2, contributed // 4) + (1 if longest >= 7 else 0)
    letter = "A" if points >= 10 else "B" if points >= 7 else "C" if points >= 4 else "D"
    return letter, points


def build(theme_name):
    d = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    x = d.get("extras") or {}
    stars = int(x.get("stars") or 0)
    prs = int(x.get("pull_requests") or 0)
    issues = int(x.get("issues") or 0)
    contributed = int(x.get("contributed_to") or 0)
    total = int(d["total"])
    longest = int(d["longest_streak"])
    current = int(d["current_streak"])
    rng = "%s to %s" % (d["range"]["from"], d["range"]["to"])
    letter, points = grade(total, stars, prs, contributed, longest)
    t = THEMES[theme_name]

    cells = [
        (f"{stars:,}", "stars earned"),
        (f"{total:,}", "contributions this year"),
        (f"{prs:,}", "pull requests"),
        (f"{issues:,}", "issues opened"),
        (f"{contributed:,}", "repos contributed to"),
        (f"{current:,}", "day current streak"),
        (f"{longest:,}", "day longest streak"),
    ]
    rows = [
        ("Total Stars Earned", f"{stars:,}"),
        ("Total Commits", f"{total:,}"),
        ("Total Pull Requests", f"{prs:,}"),
        ("Total Issues Opened", f"{issues:,}"),
        ("Contributed To", f"{contributed:,} repos"),
        ("Current Streak", f"{current:,} days"),
        ("Longest Streak", f"{longest:,} days"),
    ]
    top = 96.0
    rh = 30.0
    h = top + len(rows) * rh + 34
    mark = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 "
            "0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13"
            "-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66"
            ".07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15"
            "-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 "
            "1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 "
            "1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 "
            "1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")
    name = d.get("username") or "ahmdelsayed"
    title = f"{name}'s GitHub Stats" if False else "Ahmed Elsayed's GitHub Stats"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h:.0f}" '
           f'viewBox="0 0 {W} {h:.0f}" role="img" aria-label="{title}">',
           f'<rect width="{W}" height="{h:.0f}" rx="14" fill="{t["bg"]}"/>',
           f'<rect x="0.5" y="0.5" width="{W-1}" height="{h-1:.0f}" rx="14" fill="none" '
           f'stroke="{t["edge"]}"/>',
           # the mark and the title, the way a stats widget opens
           f'<g transform="translate({PAD},{PAD+2}) scale(1.5)"><path d="{mark}" fill="{t["head"]}"/></g>',
           f'<text x="{PAD+34}" y="{PAD+22}" font-family="{FONT}" font-size="19" font-weight="700" '
           f'fill="{t["head"]}">{title}</text>',
           f'<text x="{PAD+34}" y="{PAD+42}" font-family="{MONO}" font-size="11" '
           f'fill="{t["label"]}">{rng}</text>',
           f'<line x1="{PAD}" y1="{top-22:.0f}" x2="{W-PAD}" y2="{top-22:.0f}" '
           f'stroke="{t["edge"]}" stroke-width="1"/>']

    label_x, value_x = PAD, 470.0
    for i, (label, value) in enumerate(rows):
        y = top + i * rh + 6
        out.append(f'<text x="{label_x}" y="{y:.0f}" font-family="{FONT}" font-size="14.5" '
                   f'fill="{t["label"]}">{label}</text>')
        out.append(f'<text x="{value_x}" y="{y:.0f}" text-anchor="end" font-family="{MONO}" '
                   f'font-size="16" font-weight="700" fill="{t["num"]}">{value}</text>')

    # the grade, ringed on the right where the reference puts the rank
    cy = top + (len(rows) * rh) / 2 - 4
    cxx = W - PAD - 72
    out.append(f'<circle cx="{cxx:.0f}" cy="{cy:.0f}" r="52" fill="none" stroke="{t["edge"]}" '
               f'stroke-width="1"/>')
    out.append(f'<circle cx="{cxx:.0f}" cy="{cy:.0f}" r="52" fill="none" stroke="{t["grade"]}" '
               f'stroke-width="3" stroke-dasharray="{points/12*326.7:.0f} 327"/>')
    out.append(f'<text x="{cxx:.0f}" y="{cy+14:.0f}" text-anchor="middle" font-family="{MONO}" '
               f'font-size="44" font-weight="700" fill="{t["grade"]}">{letter}</text>')
    out.append(f'<text x="{cxx:.0f}" y="{cy+76:.0f}" text-anchor="middle" font-family="{FONT}" '
               f'font-size="10.5" fill="{t["label"]}">grade {points}/12</text>')
    out.append("</svg>")
    return "".join(out)


def main():
    out = ROOT / "output"
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"stats-{theme}.svg"
        p.write_text(build(theme), encoding="utf-8")
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
