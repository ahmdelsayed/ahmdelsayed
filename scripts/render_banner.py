#!/usr/bin/env python3
"""Draw the profile header ourselves.

One opaque SVG, no transparency anywhere, so it looks the same on GitHub's
light page and its dark page. A dark navy band with an ice-blue sweep at the
right edge, the name in solid white, the subtitle under it, and a waved bottom
edge drawn as a slightly lighter navy shape inside the band.

    python3 scripts/render_banner.py     # writes output/banner.svg
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 880, 190
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"

NAME = "Ahmed Elsayed"
SUB = "I build web apps, APIs, and the automation that connects them."

# the band runs navy to blue left to right, the sweep is the ice-blue highlight
# sitting over the right edge, the wave is a lighter navy at the bottom
STOPS = [(0.0, "#0A1A2E"), (0.60, "#0D2743"), (1.0, "#2A6BD0")]
SWEEP = "#3D82E6"
SWEEP_EDGE = "#79BAFF"
WAVE = "#123A66"


def build():
    stops = "".join(
        f'<stop offset="{o:.2f}" stop-color="{c}" stop-opacity="1"/>' for o, c in STOPS)
    # the wave: one clean crest across the bottom, filled, fully opaque
    wave = (f'M0 {H - 26:.0f} C 150 {H - 44:.0f}, 300 {H - 8:.0f}, 470 {H - 22:.0f} '
            f'S 760 {H - 40:.0f}, {W} {H - 24:.0f} L{W} {H} L0 {H} Z')
    crest = (f'M0 {H - 26:.0f} C 150 {H - 44:.0f}, 300 {H - 8:.0f}, 470 {H - 22:.0f} '
             f'S 760 {H - 40:.0f}, {W} {H - 24:.0f}')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{NAME}">
<defs>
<linearGradient id="band" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="{SWEEP}" stop-opacity="1"/>
<stop offset="1" stop-color="{SWEEP_EDGE}" stop-opacity="1"/>
</linearGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#band)"/>
<path d="M660 {H} L760 0 L{W} 0 L{W} {H} Z" fill="url(#sweep)"/>
<path d="M812 {H} L862 0 L{W} 0 L{W} {H} Z" fill="{SWEEP_EDGE}"/>
<path d="{wave}" fill="{WAVE}"/>
<path d="{crest}" fill="none" stroke="{SWEEP_EDGE}" stroke-width="2"/>
<text x="{W//2}" y="86" text-anchor="middle" font-family="{FONT}" font-size="54" font-weight="700" fill="#FFFFFF">{NAME}</text>
<text x="{W//2}" y="120" text-anchor="middle" font-family="{FONT}" font-size="17" font-weight="500" fill="#C6DAF2">{SUB}</text>
</svg>
'''


def main():
    out = ROOT / "output"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "banner.svg"
    p.write_text(build(), encoding="utf-8")
    print(f"wrote {p} ({len(p.read_text())} bytes)")


if __name__ == "__main__":
    main()
