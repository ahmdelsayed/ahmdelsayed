#!/usr/bin/env python3
"""Draw the sidebar facts straight from data/contributions.json.

Every number on this panel is computed by fetch_contributions.py from the live
calendar and the public API on the same run, so nothing here is typed by hand
and nothing goes stale.

    python3 scripts/fetch_contributions.py      # refresh data/contributions.json
    python3 scripts/render_facts.py             # writes output/facts-*.svg
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 264
ROW = 28.0
TOP = 14.0

THEMES = {
    "dark": dict(num="#E6EDF3", label="#8B98A5"),
    "light": dict(num="#1F2328", label="#57606A"),
}
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"


def rows():
    d = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    busiest = d.get("busiest") or {}
    return [
        (f"{d['total']:,}", "contributions this year"),
        (f"{d['public_repos']:,}", "public repositories"),
        (f"{d['active_days']:,}", "active days"),
        (f"{d['longest_streak']:,}", "day longest streak"),
        (f"{busiest.get('count', 0):,}", "commits on the best day"),
    ]


def build(theme_name):
    t = THEMES[theme_name]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
           f'height="{TOP + ROW * len(rows()) + 4:.0f}" '
           f'viewBox="0 0 {W} {TOP + ROW * len(rows()) + 4:.0f}" role="img" '
           f'aria-label="Contribution totals">']
    for i, (num, label) in enumerate(rows()):
        y = TOP + i * ROW + 16
        out.append(f'<text x="34" y="{y:.0f}" text-anchor="end" font-family="{FONT}" '
                   f'font-size="16" font-weight="700" fill="{t["num"]}">{num}</text>')
        out.append(f'<text x="44" y="{y:.0f}" font-family="{FONT}" font-size="12" '
                   f'fill="{t["label"]}">{label}</text>')
    out.append("</svg>")
    return "".join(out)


def main():
    out = ROOT / "output"
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"facts-{theme}.svg"
        p.write_text(build(theme), encoding="utf-8")
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
