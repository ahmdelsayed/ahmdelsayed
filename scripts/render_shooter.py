#!/usr/bin/env python3
"""The name game: a ship shoots my name out of a blue contribution grid.

The grid is a GitHub-style contribution heatmap recoloured blue: most cells sit
at the dim base level, and the bright levels spell AHMED ELSAYED in block
letters. A ship patrols under the grid, flies to a lit cell, banks into the
turn, levels out, kicks back as it fires, and the bolt leaves its nose straight
up into that cell. The cell drops back to the dim level, the score ticks, and
the next cell is next. When the name is gone the run holds for a beat, the name
redraws itself, and the run starts over. All motion is CSS keyframes plus SMIL
inside the file, so it plays anywhere an image plays, GitHub included.

    python3 scripts/render_shooter.py           # writes output/shooter-*.svg
    python3 scripts/render_shooter.py --at 6.4  # one still frame, for previews
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 800             # the game strip is narrower than the charts above it
COLS, ROWS = 27, 9
GAP = 2.0
PAD = 24.0          # keeps the name clear of the card edge at phone width
TOP = 14.0
BAND = 104.0          # the empty band under the grid that the ship patrols
SHIP_SCALE = 1.7      # the sprite is drawn about 40px wide, then scaled up
NOSE = 21 * SHIP_SCALE  # nose offset above the sprite centre
LEAD = 1.0            # the name draws itself in before the first shot
TAIL = 1.7            # hold with the name gone, then the loop starts over
FLIGHT = 0.46         # bolt travel time from nose to cell
STARS = 80

THEMES = {
    "dark": dict(bg="#0B0F14", edge="#1E2630",
                 levels=["#12202E", "#17395C", "#22619F", "#3B8AE8", "#93CCFF"],
                 hull="#2E7BE0", nose="#9CC6FF", cockpit="#EAF4FF",
                 bolt="#FFFFFF", halo="#5B9DFF", halo_op=0.72, glow="#4E9BFF", hud="#7FB6FF",
                 flash="#EAF4FF", nameedge="#EAF4FF"),
    "light": dict(bg="#ffffff", edge="#9FB0C4",
                  levels=["#E9F0F8", "#CFE1F4", "#9CC1E9", "#3E7CC9", "#1B4F9C"],
                  hull="#1F5BB8", nose="#3C7FE0", cockpit="#0A2C57",
                  bolt="#FFFFFF", halo="#0B2F66", halo_op=0.92, glow="#2f6fd0", hud="#1F5BB8",
                  flash="#5B9DFF", nameedge="#FFFFFF"),
}

# five-row block letters, three columns wide
GLYPHS = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "M": ["#.#", "###", "###", "#.#", "#.#"],
    "E": ["###", "#..", "###", "#..", "###"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "S": ["###", "#..", "###", "..#", "###"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
}
LETTER_GAP = 2      # blank columns between letters, so AHMED spans the grid
LINES = (("AHMED", 2),)


def name_cells():
    """The grid cells that spell the name, as {(col, row): 1}."""
    lit = {}
    for text, row0 in LINES:
        width = len(text) * 3 + (len(text) - 1) * LETTER_GAP
        x = (COLS - width) // 2
        for ch in text:
            for ry, row in enumerate(GLYPHS[ch]):
                for rx, mark in enumerate(row):
                    if mark == "#":
                        lit[(x + rx, row0 + ry)] = 1
            x += 3 + LETTER_GAP
    return lit


def base_level(c, r):
    """The dim background level of a cell that is not part of the name."""
    seed = (c * 7919 + r * 104729 + 20261127) % (2 ** 31)
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    v = (seed >> 8) % 100
    if v < 70:
        return 0
    if v < 89:
        return 1
    if v < 97:
        return 2
    return 3


def schedule(lit, geom):
    """Fire times, one per lit cell, walked column by column from the bottom up
    so a bolt never passes through a cell that is still lit."""
    targets = sorted(lit, key=lambda cr: (cr[0], -cr[1]))
    cx, cy = geom["cx"], geom["cy"]
    times, prev = [], None
    t = LEAD
    for c, r in targets:
        if prev is None:
            t += 0.16
        else:
            dc = abs(c - prev)
            t += 0.58 + (0.08 * min(dc, 4) if dc else 0.0)
        times.append(t)
        prev = c
    cycle = t + FLIGHT + 0.9 + TAIL
    shots = [(t, c, r) for t, (c, r) in zip(times, targets)]
    hit = {(c, r): t + FLIGHT for t, c, r in shots}
    return shots, hit, cycle


def interp(stops, at):
    if at <= stops[0][0]:
        return stops[0][1]
    for (t0, v0), (t1, v1) in zip(stops, stops[1:]):
        if t0 <= at <= t1:
            f = 0.0 if t1 == t0 else (at - t0) / (t1 - t0)
            return v0 + (v1 - v0) * f
    return stops[-1][1]


def sprite(t, scale=1.0):
    """A heavy winged fighter, nose pointing up, centred on (0,0)."""
    return (
        f'<g transform="scale({scale})">'
        f'<ellipse cx="0" cy="2" rx="22" ry="24" fill="url(#halo)"/>'
        f'<path d="M0,-8 L-21,9 L-15,15 L-3,8 L3,8 L15,15 L21,9 Z" fill="{t["hull"]}"/>'
        f'<path d="M0,-8 L-21,9 L-16,10 L0,1 Z" fill="{t["nose"]}" opacity="0.35"/>'
        f'<path d="M0,-21 L3,2 L0,10 L-3,2 Z" fill="{t["cockpit"]}" opacity="0.55"/>'
        f'<circle cx="0" cy="-4" r="3.1" fill="{t["cockpit"]}"/>'
        f'<rect x="-6" y="8" width="12" height="5" rx="2" fill="{t["hull"]}"/>'
        f'<path d="M-4,13 L0,27 L4,13 Z" fill="{t["glow"]}" opacity="0.9">'
        f'<animate attributeName="opacity" dur="0.42s" repeatCount="indefinite" '
        f'values="0.9;0.3;0.9"/></path>'
        f'</g>')


def animate(attr, pairs, dur, indent="        "):
    ks = ";".join(f"{min(max(t / dur, 0.0), 1.0):.5f}" for t, _ in pairs)
    vs = ";".join(str(v) for _, v in pairs)
    return (f'<animate attributeName="{attr}" values="{vs}" keyTimes="{ks}" '
            f'dur="{dur:.3f}s" repeatCount="indefinite"/>')


def build(theme_name, at=None):
    t = THEMES[theme_name]
    lit = name_cells()
    cell = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
    pitch = cell + GAP
    grid_w = COLS * pitch - GAP
    grid_h = ROWS * pitch - GAP
    gx = (W - grid_w) / 2
    gy = TOP
    h = gy + grid_h + BAND
    ship_y = gy + grid_h + 54
    geom = dict(cx=lambda c: gx + c * pitch + cell / 2,
                cy=lambda r: gy + r * pitch + cell / 2)
    shots, hit, cycle = schedule(lit, geom)
    cx, cy = geom["cx"], geom["cy"]
    x0, x1 = gx + 42, gx + grid_w - 42   # keep the whole hull inside the card

    def ship_x(time):
        # the ship holds under the cell it just fired at until the bolt is most
        # of the way there, then slides to the next column, so every bolt
        # leaves a nose that is standing still
        stops = [(0, cx(shots[0][1]))]
        for t0, c, r in shots:
            here = min(max(cx(c), x0), x1)
            stops.append((t0, here))
            stops.append((t0 + FLIGHT * 0.62, here))
        return min(max(interp(stops, time), x0), x1)

    els = []
    els.append(f'<rect width="{W}" height="{h:.0f}" rx="16" fill="{t["bg"]}"/>')
    els.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{h-1:.0f}" rx="16" '
               f'fill="none" stroke="{t["edge"]}"/>')

    # starfield, dim behind the grid and denser in the empty band
    seed = 20261127
    for i in range(STARS):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = 10 + (seed % int(W - 20))
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = 8 + (seed % int(h - 16))
        r = 0.55 + (seed % 4) / 8.0
        base = 0.06 + ((seed >> 3) % 24) / 100.0
        ph = (i % 9) / 9.0 * cycle
        tw = "" if at is not None else (f'<animate attributeName="opacity" dur="{cycle:.2f}s" repeatCount="indefinite" '
              f'keyTimes="0;{(ph+1.4)/cycle:.4f};{(ph+2.9)/cycle:.4f};1" '
              f'values="{base:.2f};{min(base+0.3, 0.55):.2f};{base:.2f};{base:.2f}"/>')
        els.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.2f}" fill="{t["hud"]}" '
                   f'opacity="{base:.2f}">{tw}</circle>')

    # classic arcade sparkle field in the band the ship flies through: a few
    # small dots and three four-point stars, kept sparse so it never reads busy
    band_top = gy + grid_h
    band_h = h - band_top - 14
    SPARK = [(0.07, 0.32, 1.6), (0.14, 0.74, 1.1), (0.23, 0.18, 1.3),
             (0.31, 0.62, 1.0), (0.42, 0.28, 1.4), (0.55, 0.70, 1.1),
             (0.63, 0.24, 1.2), (0.72, 0.58, 1.5), (0.81, 0.30, 1.0),
             (0.88, 0.68, 1.3), (0.94, 0.22, 1.1), (0.97, 0.55, 1.4)]
    for i, (fx, fy, r) in enumerate(SPARK):
        px, py = fx * W, band_top + fy * band_h
        ph = (i % 6) / 6.0 * cycle
        tw = "" if at is not None else (
            f'<animate attributeName="opacity" dur="{cycle:.2f}s" repeatCount="indefinite" '
            f'keyTimes="0;{(ph + 0.9) / cycle:.4f};{(ph + 2.2) / cycle:.4f};1" '
            f'values="0.22;0.7;0.22;0.22"/>')
        els.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.2f}" fill="{t["hud"]}" '
                   f'opacity="0.22">{tw}</circle>')
    for i, (fx, fy, sz) in enumerate(((0.18, 0.5, 6.5), (0.5, 0.36, 5.0), (0.79, 0.55, 7.0))):
        px, py = fx * W, band_top + fy * band_h
        d = (f'M0,{-sz:.1f} L{sz*0.26:.1f},{-sz*0.26:.1f} L{sz:.1f},0 '
             f'L{sz*0.26:.1f},{sz*0.26:.1f} L0,{sz:.1f} L{-sz*0.26:.1f},{sz*0.26:.1f} '
             f'L{-sz:.1f},0 L{-sz*0.26:.1f},{-sz*0.26:.1f} Z')
        ph = (i / 3.0) * cycle
        tw = "" if at is not None else (
            f'<animate attributeName="opacity" dur="{cycle:.2f}s" repeatCount="indefinite" '
            f'keyTimes="0;{(ph + 1.1) / cycle:.4f};{(ph + 2.6) / cycle:.4f};1" '
            f'values="0.30;0.85;0.30;0.30"/>')
        els.append(f'<path d="{d}" transform="translate({px:.1f},{py:.1f})" '
                   f'fill="{t["hud"]}" opacity="0.30">{tw}</path>')

    # the grid: dim base everywhere, the name in the bright levels
    for c in range(COLS):
        for r in range(ROWS):
            x, y = gx + c * pitch, gy + r * pitch
            box = (f'x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="{cell:.2f}" '
                   f'rx="{cell*0.22:.2f}"')
            if (c, r) not in lit:
                els.append(f'<rect {box} fill="{t["levels"][base_level(c, r)]}"/>')
                continue
            bright = t["levels"][4]
            draw = LEAD * 0.5 + 0.018 * c
            td = hit[(c, r)]
            els.append(f'<rect {box} fill="{t["levels"][0]}"/>')
            if at is None:
                pairs = [(0, 0), (draw, 0), (draw + 0.10, 1), (td, 1),
                         (td + 0.12, 0), (cycle, 0)]
                els.append(f'<g opacity="0">{animate("opacity", pairs, cycle)}'
                           f'<rect {box} fill="{bright}"/></g>')
            elif draw + 0.10 <= at < td:
                els.append(f'<rect {box} fill="{bright}"/>')

    # every bolt leaves the nose and lands on the cell it was aimed at. The
    # whole bolt is one group: an animated translate carries it from the nose
    # to the cell in STEPS positions, so the eye follows it the whole way
    # instead of seeing a dot appear at the target. The group is rotated onto
    # the shot's line, so the trail always hangs behind the head along the path
    # it is flying, and the launch point is the nose at the instant it fires.
    STEPS = 24
    bolt_kf = []
    score_kf = []
    TAIL = 48.0         # how far the trail hangs behind the head

    def path_keys(t0, sx0, sy0, tx, ty):
        vals = []
        for i in range(STEPS + 1):
            f = i / STEPS
            vals.append((t0 + FLIGHT * f,
                         f"{sx0 + (tx - sx0) * f:.1f},{sy0 + (ty - sy0) * f:.1f}"))
        vals.append((t0 + FLIGHT + 0.04, f"{tx:.1f},{ty:.1f}"))
        return vals

    for k, (t0, c, r) in enumerate(shots):
        sx0, sy0 = ship_x(t0), ship_y - NOSE
        tx, ty = cx(c), cy(r)
        ang = math.degrees(math.atan2(tx - sx0, sy0 - ty))
        body = (
            f'<line x1="0" y1="{TAIL:.1f}" x2="0" y2="0" stroke="{t["halo"]}" '
            f'stroke-width="16" stroke-linecap="round" opacity="0.22"/>'
            f'<line x1="0" y1="{TAIL:.1f}" x2="0" y2="0" stroke="{t["halo"]}" '
            f'stroke-width="9" stroke-linecap="round" opacity="{t["halo_op"]}"/>'
            f'<line x1="0" y1="{TAIL:.1f}" x2="0" y2="0" stroke="{t["bolt"]}" '
            f'stroke-width="4.6" stroke-linecap="round"/>'
            f'<circle cx="0" cy="0" r="8" fill="{t["halo"]}" opacity="0.8"/>'
            f'<circle cx="0" cy="0" r="4.6" fill="{t["bolt"]}"/>'
        )
        if at is not None:
            if t0 <= at <= t0 + FLIGHT + 0.04:
                f = min(max((at - t0) / FLIGHT, 0.0), 1.0)
                px = sx0 + (tx - sx0) * f
                py = sy0 + (ty - sy0) * f
                els.append(f'<g transform="translate({px:.1f},{py:.1f}) '
                           f'rotate({ang:.2f})">{body}</g>')
            continue
        # the bolt is drawn by moving its own y coordinates, the one mechanism
        # that is proven to run inside the <img> GitHub shows: the ring and the
        # grid already use it. Only y is animated, because the ship holds under
        # the cell it fires at, so every shot is vertical and the bolt leaves
        # the nose at the instant it fires. The trail starts at zero length and
        # grows behind the head, so nothing ever hangs below the ship.
        # the bolt is parked off the card by its y, not by its opacity: moving
        # geometry is the one animation the page runs, so hiding by position
        # means a bolt can never linger or pile up
        park = -120.0
        yh = [(0, f"{park:.1f}"), (max(t0 - 0.01, 0.0), f"{park:.1f}"),
              (t0, f"{sy0:.1f}"), (t0 + FLIGHT, f"{ty:.1f}"),
              (t0 + FLIGHT + 0.01, f"{park:.1f}"), (cycle, f"{park:.1f}")]
        yt = [(0, f"{park:.1f}"), (max(t0 - 0.01, 0.0), f"{park:.1f}"),
              (t0, f"{sy0:.1f}"),
              (t0 + FLIGHT, f"{min(ty + TAIL, sy0):.1f}"),
              (t0 + FLIGHT + 0.01, f"{park:.1f}"), (cycle, f"{park:.1f}")]
        on_off = [(0, 0), (t0, 0), (t0 + 0.01, 1), (t0 + FLIGHT, 1),
                  (t0 + FLIGHT + 0.02, 0), (cycle, 0)]
        for width, op, col in ((9.0, 0.85, t["halo"]), (4.6, 1.0, t["bolt"])):
            els.append(
                f'<line x1="{sx0:.1f}" y1="{sy0:.1f}" x2="{sx0:.1f}" y2="{sy0:.1f}" '
                f'stroke="{col}" stroke-width="{width}" stroke-linecap="round" opacity="0">'
                f'{animate("y2", yh, cycle)}{animate("y1", yt, cycle)}'
                f'{animate("opacity", [(0,0),(t0,0),(t0+0.01,op),(t0+FLIGHT,op),(t0+FLIGHT+0.02,0),(cycle,0)], cycle)}</line>')
        els.append(f'<circle cx="{sx0:.1f}" cy="{sy0:.1f}" r="4.6" fill="{t["bolt"]}" opacity="0">'
                   f'{animate("cy", yh, cycle)}{animate("opacity", on_off, cycle)}</circle>')
        els.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="2" fill="{t["bolt"]}" opacity="0">'
                   f'{animate("r", [(0,2),(t0,2),(t0+0.02,7.5),(t0+0.13,11),(cycle,11)], cycle)}'
                   f'{animate("opacity", [(0,0),(t0,0),(t0+0.02,0.9),(t0+0.13,0),(cycle,0)], cycle)}</circle>')

    # the hit: the bolt reaches the square, the square flares white for a beat
    # and a ring bursts out of it, then the square drops to the dim level. This
    # is the frame the eye lands on, so it gets its own, brighter moment.
    for (c, r), td in sorted(hit.items(), key=lambda kv: kv[1]):
        tx, ty = cx(c), cy(r)
        over = cell * 0.13
        box = (f'x="{gx + c * pitch - over:.2f}" y="{gy + r * pitch - over:.2f}" '
               f'width="{cell + 2 * over:.2f}" height="{cell + 2 * over:.2f}" '
               f'rx="{(cell + 2 * over) * 0.22:.2f}"')
        if at is None:
            els.append(f'<rect {box} fill="{t["flash"]}" opacity="0">'
                       f'{animate("opacity", [(0,0),(td-0.06,0),(td-0.01,1),(td+0.06,0.9),(td+0.18,0),(cycle,0)], cycle)}</rect>')
            els.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="2" fill="none" '
                       f'stroke="{t["glow"]}" stroke-width="2.2" opacity="0">'
                       f'{animate("r", [(0,cell*0.5),(td,cell*0.5),(td+0.26,cell*1.75),(cycle,cell*1.75)], cycle)}'
                       f'{animate("opacity", [(0,0),(td,0),(td+0.02,0.85),(td+0.26,0),(cycle,0)], cycle)}</circle>')
        elif td - 0.01 <= at <= td + 0.20:
            els.append(f'<rect {box} fill="{t["flash"]}"/>')
            f = (at - td) / 0.26
            els.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="{cell*(0.5+1.25*max(f,0)):.1f}" '
                       f'fill="none" stroke="{t["glow"]}" stroke-width="2.2" '
                       f'opacity="{max(0.0, 0.9*(1-f)):.2f}"/>')

    # progress bar: fills across the run, snaps back when the name returns
    bar_y = h - 7
    els.append(f'<rect x="{gx:.1f}" y="{bar_y:.1f}" width="{grid_w:.1f}" height="3.5" '
               f'rx="1.75" fill="{t["edge"]}" opacity="0.9"/>')
    if at is None:
        els.append(f'<rect x="{gx:.1f}" y="{bar_y:.1f}" width="{grid_w:.1f}" height="3.5" '
                   f'rx="1.75" fill="{t["hud"]}" opacity="0.95" '
                   f'style="transform-box:fill-box;transform-origin:left center;'
                   f'animation:prog {cycle:.2f}s linear infinite"/>')
    else:
        els.append(f'<rect x="{gx:.1f}" y="{bar_y:.1f}" width="{grid_w:.1f}" height="3.5" '
                   f'rx="1.75" fill="{t["hud"]}" opacity="0.95" '
                   f'style="transform-box:fill-box;transform-origin:left center;'
                   f'transform:scaleX({min(at/cycle,1):.4f})"/>')

    # score, bottom left: one tick per cell shot out
    total = len(shots)
    hud_font = "\'Courier New\', monospace"
    els.append(f'<text x="22" y="{h-13:.0f}" fill="{t["hud"]}" opacity="0.6" '
               f'font-family="{hud_font}" font-size="12" font-weight="700" '
               f'letter-spacing="2.4">SCORE</text>')
    if at is not None:
        done = sum(1 for t0, c, r in shots if t0 + FLIGHT <= at)
        els.append(f'<text x="92" y="{h-12:.0f}" fill="{t["hud"]}" '
                   f'font-family="{hud_font}" font-size="16" font-weight="700" '
                   f'letter-spacing="1.6">{done:05d}</text>')
    for k, (t0, c, r) in enumerate([] if at is not None else shots):
        # the score is a column of numbers parked above the card, and each one
        # is dropped onto the score line only while its own shot is the latest.
        # It moves by y, like the bolt, so it uses the mechanism that renders.
        sy = h - 12
        start = 0.0 if k == 0 else t0 + FLIGHT
        last = k == len(shots) - 1
        end = cycle if last else shots[k + 1][0] + FLIGHT
        if k == 0:
            pairs = [(0, f"{sy:.0f}"), (end - 0.01, f"{sy:.0f}"),
                     (end, "-60"), (cycle, "-60")]
        elif last:
            pairs = [(0, "-60"), (start - 0.01, "-60"), (start, f"{sy:.0f}"),
                     (cycle, f"{sy:.0f}")]
        else:
            pairs = [(0, "-60"), (start - 0.01, "-60"), (start, f"{sy:.0f}"),
                     (end - 0.01, f"{sy:.0f}"), (end, "-60"), (cycle, "-60")]
        els.append(
            f'<text x="92" y="-60" fill="{t["hud"]}" '
            f'font-family="{hud_font}" font-size="16" font-weight="700" '
            f'letter-spacing="1.6">{animate("y", pairs, cycle)}'
            f'{k+1:05d}</text>')
    caret_x = 92 + 5 * 11 + 4
    blink = ('' if at is not None else
             f' style="animation:blink 1.1s steps(1) infinite"')
    els.append(f'<rect x="{caret_x}" y="{h-22:.0f}" width="8" height="2.6" '
               f'fill="{t["hud"]}" opacity="0.9"{blink}/>')

    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h:.0f}" '
            f'viewBox="0 0 {W} {h:.0f}" role="img" '
            f'aria-label="A ship shooting my name out of a blue contribution grid">'
            f'<defs><radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">'
            f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity="0.45"/>'
            f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient></defs>')

    if at is None:
        # CSS keyframes, not SMIL: animateTransform on a group is ignored when
        # the SVG is loaded through an <img>, which leaves the ship parked in
        # the corner. CSS transforms do run there.
        patrol = [(0, f"translate({cx(shots[0][1]):.1f}px,{ship_y:.1f}px)")]
        for t0, c, r in shots:
            patrol.append((t0, f"translate({min(max(cx(c), x0), x1):.1f}px,{ship_y:.1f}px)"))
        pk = "".join(f'{min(t/cycle,1)*100:.3f}%{{transform:{v};'
                     f'animation-timing-function:ease-in-out}}' for t, v in patrol)
        bank = [(0, "rotate(0deg)")]
        prev_c = shots[0][1]
        for i, (t0, c, r) in enumerate(shots):
            if c == prev_c:
                continue
            sign = 9 if c > prev_c else -9
            nxt = shots[i + 1][0] if i + 1 < len(shots) else cycle
            bank.append((t0 - min(0.30, (t0 - shots[i - 1][0]) * 0.6),
                         f"rotate({sign}deg)"))
            bank.append((t0, "rotate(0deg)"))
            prev_c = c
        bank = sorted(bank)
        bk = "".join(f'{min(t/cycle,1)*100:.3f}%{{transform:{v}}}' for t, v in bank)
        rec = [(0, "translateY(0)")]
        for t0, c, r in shots:
            rec.append((t0, "translateY(5.5px)"))
            rec.append((t0 + 0.11, "translateY(0)"))
        rec = sorted(rec)
        rk = "".join(f'{min(t/cycle,1)*100:.3f}%{{transform:{v}}}' for t, v in rec)
        head += (f'<style>{"".join(bolt_kf)}{"".join(score_kf)}@keyframes patrol{{{pk}}}'
                 f'@keyframes bank{{{bk}}}'
                 f'@keyframes recoil{{{rk}}}'
                 f'@keyframes prog{{0%{{transform:scaleX(0)}}100%{{transform:scaleX(1)}}}}'
                 f'@keyframes blink{{0%,55%{{opacity:0.9}}56%,100%{{opacity:0}}}}</style>')
        ship = (f'<g style="animation:patrol {cycle:.2f}s linear infinite">'
                f'<g style="transform-box:fill-box;transform-origin:center;'
                f'animation:bank {cycle:.2f}s linear infinite">'
                f'<g style="animation:recoil {cycle:.2f}s linear infinite">'
                f'{sprite(t, SHIP_SCALE)}</g></g></g>')
    else:
        x = ship_x(at)
        ang = 0
        prev_c = shots[0][1]
        for t0, c, r in shots:
            if c != prev_c and t0 - 0.30 <= at <= t0:
                ang = 9 if c > prev_c else -9
            prev_c = c
        ship = (f'<g transform="translate({x:.1f},{ship_y:.1f}) rotate({ang})">'
                f'{sprite(t, SHIP_SCALE)}</g>')

    return ("".join(head) + "".join(els) + ship + "</svg>", W, h, cycle, len(shots))


def main():
    at = None
    if "--at" in sys.argv:
        at = float(sys.argv[sys.argv.index("--at") + 1])
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        svg, w, h, cycle, shots = build(theme, at)
        name = f"shooter-{theme}.svg" if at is None else f"frame-{theme}.svg"
        path = out_dir / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path} ({w}x{h:.0f}, {len(svg)//1024} KB, "
              f"cycle {cycle:.2f}s, {shots} cells)")


if __name__ == "__main__":
    main()
