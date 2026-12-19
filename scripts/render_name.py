#!/usr/bin/env python3
"""Draw the name plate: "Ahmed" in light text, "Elsayed" in the ice accent,
under a hairline rule and over a short accent bar.  Plain SVG, no animation,
no external font.

    python3 scripts/render_name.py      # writes output/name-{dark,light}.svg
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 300, 248

THEMES = {
    "dark":  dict(hi="#E6EDF3", accent="#5B9DFF", rule="#5B9DFF", rule_op="0.35"),
    "light": dict(hi="#1F2328", accent="#2F6FD0", rule="#2F6FD0", rule_op="0.35"),
}
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"


def build(theme_name):
    t = THEMES[theme_name]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Ahmed Elsayed">
<line x1="0" y1="6" x2="{W}" y2="6" stroke="{t["rule"]}" stroke-width="1" opacity="{t["rule_op"]}"/>
<text x="0" y="100" font-family="{FONT}" font-size="64" font-weight="700" letter-spacing="-2.4" fill="{t["hi"]}">Ahmed</text>
<text x="0" y="176" font-family="{FONT}" font-size="64" font-weight="700" letter-spacing="-2.4" fill="{t["accent"]}">Elsayed</text>
<rect x="0" y="198" width="56" height="3" fill="{t["accent"]}"/>
</svg>
'''


def main():
    out = ROOT / "output"
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"name-{theme}.svg"
        p.write_text(build(theme), encoding="utf-8")
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
