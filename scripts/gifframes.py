#!/usr/bin/env python3
"""Render the shooter panel as a short looping GIF.

Same drawing code and same geometry as scripts/render_shooter.py: the dark
strip, the blue contribution grid, AHMED in the bright level, the ship under
the grid, one bolt per shot leaving the nose and striking a cell of the name.
Difference from the live SVG: the loop is short (two shots), the name never
erodes (a struck cell flares and returns to bright), and each frame is a still
so no animation machinery is involved.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_shooter as rs

T = rs.THEMES["dark"]
W = rs.W
COLS, ROWS = rs.COLS, rs.ROWS
GAP, PAD, TOP, BAND = rs.GAP, rs.PAD, rs.TOP, rs.BAND
SHIP_SCALE, NOSE = rs.SHIP_SCALE, rs.NOSE

cell = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
pitch = cell + GAP
grid_w = COLS * pitch - GAP
grid_h = ROWS * pitch - GAP
gx = (W - grid_w) / 2
gy = TOP
H = gy + grid_h + BAND
ship_y = gy + grid_h + 54

lit = rs.name_cells()


def cx(c):
    return gx + c * pitch + cell / 2


def cy(r):
    return gy + r * pitch + cell / 2


# two targets, far apart in the word so the ship visibly travels, and both
# right of the score so the hull never covers the digits
T1 = (9, 6)   # left stem of the H, bottom row
T2 = (24, 3)  # right stem of the D
assert T1 in lit and T2 in lit, (T1 in lit, T2 in lit)

FLIGHT = 0.46
FIRE1 = 0.30
FIRE2 = 1.40
MOVE0, MOVE1 = 0.95, 1.32
LOOP = 2.60
BASE_SCORE = 21


def clamp(v, lo, hi):
    return min(max(v, lo), hi)


def ship_x(t):
    a = clamp(cx(T1[0]), gx + 42, gx + grid_w - 42)
    b = clamp(cx(T2[0]), gx + 42, gx + grid_w - 42)
    if t <= MOVE0:
        return a
    if t >= MOVE1:
        return b
    f = (t - MOVE0) / (MOVE1 - MOVE0)
    f = f * f * (3 - 2 * f)  # smoothstep
    return a + (b - a) * f


def stars():
    out = []
    seed = 20261127
    for i in range(rs.STARS):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = 10 + (seed % int(W - 20))
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = 8 + (seed % int(H - 16))
        r = 0.55 + (seed % 4) / 8.0
        op = 0.06 + ((seed >> 3) % 24) / 100.0
        out.append(f'<circle cx="{sx}" cy="{sy}" r="{r:.2f}" fill="#8FBBFF" opacity="{op:.2f}"/>')
    band_top = gy + grid_h
    band_h = H - band_top - 14
    SPARK = [(0.07, 0.32, 1.6), (0.14, 0.74, 1.1), (0.23, 0.18, 1.3),
             (0.31, 0.62, 1.0), (0.42, 0.28, 1.4), (0.55, 0.70, 1.1),
             (0.63, 0.24, 1.2), (0.72, 0.58, 1.5), (0.81, 0.30, 1.0),
             (0.88, 0.68, 1.3), (0.94, 0.22, 1.1), (0.97, 0.55, 1.4)]
    for fx, fy, r in SPARK:
        px, py = fx * W, band_top + fy * band_h
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.2f}" fill="#BFD9FF" opacity="0.34"/>')
    for fx, fy, sz in ((0.18, 0.5, 6.5), (0.5, 0.36, 5.0), (0.79, 0.55, 7.0)):
        px, py = fx * W, band_top + fy * band_h
        d = (f'M0,{-sz:.1f} L{sz*0.26:.1f},{-sz*0.26:.1f} L{sz:.1f},0 '
             f'L{sz*0.26:.1f},{sz*0.26:.1f} L0,{sz:.1f} L{-sz*0.26:.1f},{sz*0.26:.1f} '
             f'L{-sz:.1f},0 L{-sz*0.26:.1f},{-sz*0.26:.1f} Z')
        out.append(f'<path d="{d}" transform="translate({px:.1f},{py:.1f})" '
                   f'fill="#DCEBFF" opacity="0.55"/>')
    return "".join(out)


STARFIELD = stars()


def frame(t):
    els = [f'<rect x="0" y="0" width="{W}" height="{H:.1f}" fill="{T["bg"]}"/>',
           f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1:.1f}" fill="none" stroke="{T["edge"]}"/>',
           STARFIELD]

    # grid: base heatmap, the name always at the bright level
    hits = {}
    for (c, r), fire in ((T1, FIRE1), (T2, FIRE2)):
        hits[(c, r)] = fire + FLIGHT
    for c in range(COLS):
        for r in range(ROWS):
            x, y = gx + c * pitch, gy + r * pitch
            box = (f'x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="{cell:.2f}" '
                   f'rx="{cell*0.22:.2f}"')
            if (c, r) not in lit:
                els.append(f'<rect {box} fill="{T["levels"][rs.base_level(c, r)]}"/>')
                continue
            els.append(f'<rect {box} fill="{T["levels"][4]}"/>')

    # impact: flare on the struck cell plus a ring, the cell stays bright
    for (c, r), td in hits.items():
        x, y = gx + c * pitch, gy + r * pitch
        if td - 0.02 <= t <= td + 0.30:
            if t < td + 0.16:
                op = 1.0 - max(t - td, 0) / 0.16
                over = cell * 0.13
                els.append(f'<rect x="{x-over:.2f}" y="{y-over:.2f}" '
                           f'width="{cell+2*over:.2f}" height="{cell+2*over:.2f}" '
                           f'rx="{(cell+2*over)*0.22:.2f}" fill="{T["flash"]}" opacity="{op*0.9:.2f}"/>')
            f = (t - td) / 0.30
            rr = cell * (0.5 + 1.3 * f)
            els.append(f'<circle cx="{cx(c):.2f}" cy="{cy(r):.2f}" r="{rr:.2f}" fill="none" '
                       f'stroke="{T["flash"]}" stroke-width="2.2" opacity="{(1-f)*0.85:.2f}"/>')

    # bolt: leaves the nose, straight up into the cell
    for (c, r), fire in ((T1, FIRE1), (T2, FIRE2)):
        if fire <= t <= fire + FLIGHT:
            f = (t - fire) / FLIGHT
            sx0, sy0 = ship_x(fire), ship_y - NOSE
            tx, ty = cx(c), cy(r)
            px = sx0 + (tx - sx0) * f
            py = sy0 + (ty - sy0) * f
            tail = 48.0 * min(1.0, f * 1.6)
            y1 = min(py + tail, sy0)
            els.append(f'<line x1="{px:.2f}" y1="{y1:.2f}" x2="{px:.2f}" y2="{py:.2f}" '
                       f'stroke="{T["halo"]}" stroke-width="9" stroke-linecap="round" opacity="0.85"/>')
            els.append(f'<line x1="{px:.2f}" y1="{min(y1+4, py):.2f}" x2="{px:.2f}" y2="{py:.2f}" '
                       f'stroke="{T["bolt"]}" stroke-width="4.6" stroke-linecap="round"/>')
            els.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" fill="{T["bolt"]}"/>')

    # score
    done = sum(1 for fire in (FIRE1, FIRE2) if fire + FLIGHT <= t)
    hud_font = "'Courier New', monospace"
    els.append(f'<text x="24" y="{H-12:.0f}" font-family="{hud_font}" font-size="19" '
               f'letter-spacing="1.5" fill="{T["hud"]}" opacity="0.85">SCORE</text>')
    els.append(f'<text x="92" y="{H-12:.0f}" font-family="{hud_font}" font-size="19" '
               f'letter-spacing="2" fill="{T["hud"]}">{BASE_SCORE + done:05d}</text>')
    bx = 92 + 5 * 11 + 4
    if int(t * 2) % 2 == 0:
        els.append(f'<rect x="{bx}" y="{H-24:.0f}" width="7" height="13" fill="{T["hud"]}" opacity="0.7"/>')

    # ship
    sx = ship_x(t)
    ang = 0
    if MOVE0 - 0.18 <= t <= MOVE1:
        sign = 1 if cx(T2[0]) > cx(T1[0]) else -1
        k = 1 - abs((t - (MOVE0 + MOVE1) / 2) / ((MOVE1 - MOVE0) / 2 + 0.18))
        ang = 9 * sign * max(k, 0)
    recoil = 0.0
    for fire in (FIRE1, FIRE2):
        if fire <= t <= fire + 0.11:
            recoil = 5.5 * (1 - (t - fire) / 0.11)
    els.append(f'<g transform="translate({sx:.2f},{ship_y+recoil:.2f}) rotate({ang:.2f}) '
               f'scale({SHIP_SCALE})">{rs.sprite(T, 1.0)}</g>')

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" '
            f'viewBox="0 0 {W} {H:.1f}" role="img" '
            f'aria-label="A ship shooting the letters of my name out of a blue grid">'
            + "".join(els) + "</svg>")


def main():
    fps = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/gifframes")
    out.mkdir(parents=True, exist_ok=True)
    n = int(round(LOOP * fps))
    for i in range(n):
        t = i / fps
        (out / f"f{i:03d}.svg").write_text(frame(t), encoding="utf-8")
    print(f"{n} frames at {fps} fps, {LOOP}s loop, {W}x{H:.0f}, targets {T1} {T2}")


if __name__ == "__main__":
    main()
