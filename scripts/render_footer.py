#!/usr/bin/env python3
"""Draw the footer wave ourselves.

Same rule as the banner: one opaque SVG, no transparency anywhere, so it looks
the same on GitHub's light page and its dark page. A navy band that runs from
near-black to blue, with a wave crest cut across its top edge and an ice-blue
line along the crest. Nothing is drawn outside the rectangle, so the page
background never shows through.

    python3 scripts/render_footer.py     # writes output/footer.svg
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 880, 130

STOPS = [(0.0, "#0B0F14"), (0.55, "#123E7A"), (1.0, "#2F6FD0")]
CREST = "#5B9DFF"
WAVE = "#2F6FD0"
CREST_EDGE = "#79BAFF"


def build():
    stops = "".join(
        f'<stop offset="{o:.2f}" stop-color="{c}" stop-opacity="1"/>' for o, c in STOPS)
    # the crest sits at the top edge, so the wave reads as the bottom of the page
    crest = (f'M0 {28:.0f} C 150 {52:.0f}, 300 {6:.0f}, 470 {24:.0f} '
             f'S 760 {46:.0f}, {W} {18:.0f}')
    fill = crest + f' L{W} {H} L0 {H} Z'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="">
<defs><linearGradient id="foot" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#foot)"/>
<path d="{crest}" fill="none" stroke="{WAVE}" stroke-width="16"/>
<path d="{crest}" fill="none" stroke="{CREST_EDGE}" stroke-width="2"/>
</svg>
'''


def main():
    out = ROOT / "output"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "footer.svg"
    p.write_text(build(), encoding="utf-8")
    print(f"wrote {p} ({len(p.read_text())} bytes)")


if __name__ == "__main__":
    main()
