#!/usr/bin/env python3
"""Draw the year of contributions as one activity line.

Same idea as the activity-graph card, drawn here instead: it reads
data/contributions.json, so the curve is his real week-by-week output, and it
cannot break because a third-party service is down.

    python3 scripts/render_activity.py          # writes output/activity-*.svg
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 880, 230
LEFT, RIGHT, TOP, BOTTOM = 46, 20, 34, 44

THEMES = {
    "dark": dict(bg="#0B0F14", edge="#1E2630", grid="#1b1d22", line="#5b9dff",
                 text="#E6EDF3", muted="#8B98A5", fill="#5b9dff"),
    "light": dict(bg="#ffffff", edge="#D8DEE6", grid="#EEF1F5", line="#2F6FD0",
                  text="#1f2328", muted="#57606a", fill="#7FB3FF"),
}


def weekly():
    days = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))["days"]
    first = date.fromisoformat(days[0]["date"])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks, months = {}, {}
    for d in days:
        day = date.fromisoformat(d["date"])
        wk = (day - start).days // 7
        weeks[wk] = weeks.get(wk, 0) + d["count"]
        months.setdefault((day.year, day.month), wk)
    return [weeks.get(i, 0) for i in range(max(weeks) + 1)], months


def build(theme):
    t = THEMES[theme]
    vals, months = weekly()
    peak = max(vals) or 1
    iw, ih = W - LEFT - RIGHT, H - TOP - BOTTOM

    def px(i):
        return LEFT + iw * (i / max(len(vals) - 1, 1))

    def py(v):
        return TOP + ih - ih * (v / peak)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="Contributions across the year">',
           '<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{t["fill"]}" stop-opacity="0.45"/>'
           f'<stop offset="1" stop-color="{t["fill"]}" stop-opacity="0"/>'
           '</linearGradient></defs>',
           f'<rect width="{W}" height="{H}" rx="16" fill="{t["bg"]}"/>',
           f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{t["edge"]}"/>',
           f'<text x="{LEFT}" y="24" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
           f'font-size="12" letter-spacing="1.6" fill="{t["muted"]}">CONTRIBUTIONS, WEEK BY WEEK</text>']

    for frac in (0.25, 0.5, 0.75, 1.0):
        y = TOP + ih - ih * frac
        out.append(f'<line x1="{LEFT}" y1="{y:.1f}" x2="{W-RIGHT}" y2="{y:.1f}" stroke="{t["grid"]}"/>')
        out.append(f'<text x="{LEFT-8}" y="{y+4:.1f}" text-anchor="end" font-family="ui-monospace,monospace" '
                   f'font-size="10" fill="{t["muted"]}">{int(peak*frac)}</text>')

    pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(vals))
    out.append(f'<polygon points="{px(0):.1f},{TOP+ih} {pts} {px(len(vals)-1):.1f},{TOP+ih}" fill="url(#a)"/>')
    out.append(f'<polyline points="{pts}" fill="none" stroke="{t["line"]}" stroke-width="2.2" '
               f'stroke-linejoin="round" stroke-linecap="round"/>')

    for (year, month), wk in sorted(months.items()):
        if W < 700 and month % 2 == 0:
            continue
        x = px(min(wk, len(vals) - 1))
        out.append(f'<line x1="{x:.1f}" y1="{TOP+ih}" x2="{x:.1f}" y2="{TOP+ih+5}" stroke="{t["grid"]}"/>')
        out.append(f'<text x="{x:.1f}" y="{TOP+ih+20}" text-anchor="middle" font-family="ui-monospace,monospace" '
                   f'font-size="10" fill="{t["muted"]}">{date(year, month, 1).strftime("%b")}</text>')

    best = max(range(len(vals)), key=lambda i: vals[i])
    out.append(f'<circle cx="{px(best):.1f}" cy="{py(vals[best]):.1f}" r="3.4" fill="{t["line"]}"/>')
    out.append(f'<text x="{px(best)-8:.1f}" y="{py(vals[best])-10:.1f}" text-anchor="end" '
               f'font-family="ui-monospace,monospace" font-size="11" fill="{t["text"]}">'
               f'{vals[best]} in one week</text>')
    out.append("</svg>")
    return "".join(out)


def main():
    global W, H
    if "--width" in sys.argv:
        W = int(sys.argv[sys.argv.index("--width") + 1])
        H = int(round(W * 230 / 880))
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        path = out_dir / f"activity-{theme}.svg"
        path.write_text(build(theme), encoding="utf-8")
        print(f"wrote {path} ({W}x{H})")


if __name__ == "__main__":
    main()
