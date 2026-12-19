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
    cols, rows = 4, 2
    cw = (W - 2 * PAD) / cols
    rh = 74.0
    top = 104.0
    h = top + rows * rh + 54

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h:.0f}" '
           f'viewBox="0 0 {W} {h:.0f}" role="img" aria-label="Profile stats">',
           f'<rect width="{W}" height="{h:.0f}" rx="14" fill="{t["bg"]}"/>',
           f'<rect x="0.5" y="0.5" width="{W-1}" height="{h-1:.0f}" rx="14" fill="none" '
           f'stroke="{t["edge"]}"/>',
           f'<text x="{PAD}" y="42" font-family="{FONT}" font-size="15" font-weight="700" '
           f'fill="{t["head"]}">GitHub profile stats</text>',
           f'<text x="{PAD}" y="64" font-family="{FONT}" font-size="11" '
           f'fill="{t["label"]}">{rng}</text>']

    for i, (num, label) in enumerate(cells):
        c, r = i % cols, i // cols
        cx = PAD + c * cw
        cy = top + r * rh
        out.append(f'<rect x="{cx:.0f}" y="{cy-26:.0f}" width="{cw-14:.0f}" height="{rh-16:.0f}" '
                   f'rx="10" fill="{t["chip"]}" stroke="{t["chip_edge"]}"/>')
        out.append(f'<text x="{cx+14:.0f}" y="{cy+2:.0f}" font-family="{MONO}" font-size="21" '
                   f'font-weight="700" fill="{t["num"]}">{num}</text>')
        out.append(f'<text x="{cx+14:.0f}" y="{cy+20:.0f}" font-family="{FONT}" font-size="10.5" '
                   f'fill="{t["label"]}">{label}</text>')

    gy = top + rows * rh + 6
    out.append(f'<text x="{PAD}" y="{gy:.0f}" font-family="{FONT}" font-size="10.5" '
               f'fill="{t["label"]}">grade from the rule in render_stats.py '
               f'(points {points})</text>')
    out.append(f'<circle cx="{W-PAD-26}" cy="{gy-10:.0f}" r="25" fill="none" '
               f'stroke="{t["grade"]}" stroke-width="2"/>')
    out.append(f'<text x="{W-PAD-26}" y="{gy-3:.0f}" text-anchor="middle" font-family="{MONO}" '
               f'font-size="26" font-weight="700" fill="{t["grade"]}">{letter}</text>')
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
