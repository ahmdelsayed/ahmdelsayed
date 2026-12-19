#!/usr/bin/env python3
"""Draw the contribution calendar as a space shooter.

The grid is the real contribution calendar from data/contributions.json, so a
cell is bright only on a day that actually had commits.  A winged ship patrols
the band underneath the grid and fires up at the busiest days; a hit flashes the
cell white, throws a ring and sparks.  All motion is plain SVG (SMIL) inside the
file, so it plays anywhere an image plays, GitHub included, no JavaScript.

    python3 scripts/fetch_contributions.py      # refresh data/contributions.json
    python3 scripts/render_shooter.py           # writes output/shooter-*.svg
    python3 scripts/render_shooter.py --at 2.6  # one still frame, for previews
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 880
COLS, ROWS = 53, 7
GAP = 2.0
PAD = 8.0
TOP = 14.0
BAND = 112.0         # the empty space under the grid that the ship patrols
SHIP_SCALE = 1.75    # the sprite is drawn about 40px wide, then scaled up
CYCLE = 12.0
SHOTS = 18
STARS = 90

THEMES = {
    "dark": dict(bg="#0B0F14", edge="#1E2630",
                 ramp=["#16375E", "#1D5AA6", "#2B7BD9", "#4194F7", "#79BAFF"],
                 hull="#2E7BE0", nose="#9CC6FF", cockpit="#EAF4FF",
                 bolt="#DCEBFF", glow="#4E9BFF", hit="#ffffff", hud="#7FB6FF"),
    "light": dict(bg="#ffffff", edge="#9FB0C4",
                  ramp=["#9DBBE0", "#6E9BDD", "#3B76C8", "#1E56A8", "#0E2E63"],
                  hull="#1F5BB8", nose="#3C7FE0", cockpit="#0A2C57",
                  bolt="#0E3E7E", glow="#2f6fd0", hit="#06213F", hud="#1F5BB8"),
}


class El:
    """One SVG element, either animated or frozen at a given time."""

    def __init__(self, tag, attrs, anims=None, raw=None):
        self.tag = tag
        self.attrs = dict(attrs)
        self.anims = anims or []
        self.raw = raw

    def render(self, at=None):
        attrs = dict(self.attrs)
        inner = ""
        for name, keys in self.anims:
            if at is None:
                ks, vs = [0.0], [keys[0][1]]
                for t, v in keys:
                    t = min(max(t / CYCLE, 0.0), 1.0)
                    if t <= ks[-1]:
                        t = ks[-1] + 0.0008
                    if t >= 1.0:
                        t = 0.9999
                    ks.append(t)
                    vs.append(v)
                if ks[-1] < 1.0:
                    ks.append(1.0)
                    vs.append(vs[-1])
                if name == "transform":
                    # Chrome needs animateTransform with an explicit type; a
                    # plain <animate> on transform leaves the ship at 0,0.
                    inner += (f'<animateTransform attributeName="transform" type="translate" '
                              f'dur="{CYCLE}s" repeatCount="indefinite" calcMode="linear" '
                              f'keyTimes="{";".join(f"{k:.5f}" for k in ks)}" '
                              f'values="{";".join(str(v) for v in vs)}"/>')
                else:
                    inner += (f'<animate attributeName="{name}" dur="{CYCLE}s" '
                              f'repeatCount="indefinite" calcMode="linear" '
                              f'keyTimes="{";".join(f"{k:.5f}" for k in ks)}" '
                              f'values="{";".join(str(v) for v in vs)}"/>')
            else:
                v = interp(keys, at)
                attrs[name] = f"translate({v})" if name == "transform" else v
        body = "".join(f' {k}="{v}"' for k, v in attrs.items())
        inner = inner + (self.raw or "")
        return f'<{self.tag}{body}>{inner}</{self.tag}>'


def interp(keys, t):
    pts = [(0.0, keys[0][1])] + list(keys)
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            if t1 == t0:
                return v1
            f = (t - t0) / (t1 - t0)
            if isinstance(v0, (int, float)) and isinstance(v1, (int, float)):
                return round(v0 + (v1 - v0) * f, 2)
            return v1 if f > 0.5 else v0
    return pts[-1][1]


def load_days():
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    return data["days"]


def grid(days):
    """Place the calendar on a 53x7 grid, one column per week, Sunday on top."""
    first = date.fromisoformat(days[0]["date"])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    cells = {}
    for d in days:
        day = date.fromisoformat(d["date"])
        col = (day - start).days // 7
        row = (day - start).days % 7
        if 0 <= col < COLS:
            cells[(col, row)] = d
    return cells


def ship_sprite(t, scale=1.0):
    """A heavy winged fighter, nose pointing up, centred on (0,0)."""
    return (
        f'<g transform="scale({scale})">'
        f'<ellipse cx="0" cy="2" rx="22" ry="24" fill="url(#halo)"/>'
        # swept wings
        f'<path d="M0,-8 L-21,9 L-15,15 L-3,8 L3,8 L15,15 L21,9 Z" fill="{t["hull"]}"/>'
        # wing edge highlight so the hull reads as a solid shape
        f'<path d="M-21,9 L-15,15 L-3,8 L0,8 L3,8 L15,15 L21,9 L14,6 L-14,6 Z" '
        f'fill="{t["nose"]}" opacity="0.35"/>'
        # fuselage and nose
        f'<path d="M0,-21 L7,2 L5,10 L-5,10 L-7,2 Z" fill="{t["nose"]}"/>'
        f'<path d="M0,-21 L3,2 L0,10 L-3,2 Z" fill="{t["cockpit"]}" opacity="0.55"/>'
        f'<circle cx="0" cy="-4" r="3.1" fill="{t["cockpit"]}"/>'
        # engine block and flame
        f'<rect x="-6" y="8" width="12" height="5" rx="2" fill="{t["hull"]}"/>'
        f'<path d="M-4,13 L0,27 L4,13 Z" fill="{t["glow"]}" opacity="0.9">'
        f'<animate attributeName="opacity" dur="0.42s" repeatCount="indefinite" '
        f'values="0.9;0.3;0.9"/></path>'
        f'</g>')


def build(theme_name, at=None):
    t = THEMES[theme_name]
    cells = grid(load_days())
    cell = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
    pitch = cell + GAP
    grid_w = COLS * pitch - GAP
    grid_h = ROWS * pitch - GAP
    gx = (W - grid_w) / 2
    gy = TOP
    h = gy + grid_h + BAND
    ship_y = gy + grid_h + 52
    els = []

    def cx(c):
        return gx + c * pitch + cell / 2

    def cy(r):
        return gy + r * pitch + cell / 2

    els.append(El("rect", dict(width=W, height=f"{h:.0f}", rx=16, fill=t["bg"])))
    els.append(El("rect", dict(x=0.5, y=0.5, width=W - 1, height=f"{h-1:.0f}", rx=16,
                               fill="none", stroke=t["edge"])))

    # starfield behind everything, denser in the empty band under the grid
    seed = 20261127
    for i in range(STARS):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx_s = 10 + (seed % int(W - 20))
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy_s = 8 + (seed % int(h - 16))
        r = 0.55 + (seed % 4) / 8.0
        base = 0.07 + ((seed >> 3) % 26) / 100.0
        ph = (i % 9) / 9.0 * CYCLE
        els.append(El("circle", dict(cx=f"{sx_s:.1f}", cy=f"{sy_s:.1f}", r=f"{r:.2f}",
                                     fill=t["hud"], opacity=f"{base:.2f}"),
                      [("opacity", [(0, f"{base:.2f}"),
                                    (ph + 1.4, f"{min(base + 0.30, 0.6):.2f}"),
                                    (ph + 2.9, f"{base:.2f}"), (CYCLE, f"{base:.2f}")])]))

    scored = sorted([(d["count"], d["level"], c, r) for (c, r), d in cells.items() if d["count"] > 0],
                    reverse=True)
    if not scored:
        scored = [(1, 1, c, r) for (c, r) in cells]

    x0, x1 = gx + 26, gx + grid_w - 26

    def ship_x(time):
        f = (time / CYCLE) * 2
        return x0 + (x1 - x0) * (f if f <= 1 else 2 - f)

    # every shot has a launch time; the brick it hits dies at t0 + 0.24 and
    # stays gone until the patrol loop starts over. Each shot picks the brick
    # nearest to where the ship actually is at that moment, preferring the
    # busiest days, so the bolt flies almost straight up and lands on a brick.
    used = set()
    shots = []
    pool = [(c, r) for (c, r) in cells]
    for k in range(SHOTS):
        t0 = 0.2 + k * (CYCLE - 0.7) / SHOTS
        sx = ship_x(t0)
        best = None
        for c, r in pool:
            if (c, r) in used:
                continue
            d = cells[(c, r)]
            cost = abs(cx(c) - sx) - 1.6 * min(d["count"], 12)
            if best is None or cost < best[0]:
                best = (cost, c, r)
        if best is None:
            continue
        _, c, r = best
        used.add((c, r))
        shots.append((k, t0, c, r))
    death = {}
    for k, t0, c, r in shots:
        death.setdefault((c, r), t0 + 0.24)

    # the calendar itself: this is what the ship shoots at. Every cell of the
    # 53x7 grid is drawn as a brick so the wall is always full and dense; the
    # real contribution level only decides how bright the brick is.
    for c in range(COLS):
        for r in range(ROWS):
            d = cells.get((c, r))
            level = min(d["level"], 4) if d else 0
            attrs = dict(x=f"{gx + c*pitch:.2f}", y=f"{gy + r*pitch:.2f}",
                         width=f"{cell:.2f}", height=f"{cell:.2f}",
                         rx=f"{cell*0.22:.2f}", fill=t["ramp"][level])
            td = death.get((c, r))
            if td is None:
                els.append(El("rect", attrs))
            else:
                els.append(El("rect", attrs,
                              [("opacity", [(0, 1), (td - 0.01, 1), (td + 0.01, 0), (CYCLE, 0)])]))

    for k, t0, c, r in shots:
        sx = ship_x(t0)
        nose = ship_y - 21 * SHIP_SCALE
        tx, ty = cx(c), cy(r)
        # muzzle flash
        els.append(El("circle", dict(cx=f"{sx:.1f}", cy=f"{nose:.1f}", r=4.6,
                                     fill=t["bolt"], opacity=0),
                      [("opacity", [(0, 0), (t0, 0), (t0 + 0.03, 0.95), (t0 + 0.12, 0)])]))
        # the bolt: a faint wide trail plus a bright core. It leaves the nose and
        # lands exactly on the centre of the brick it breaks, so a bolt never
        # travels through empty space and no brick breaks without a bolt.
        length = 22.0
        for width, op in ((8, 0.20), (3.0, 1)):
            els.append(El("line", dict(x1=f"{sx:.1f}", y1=f"{nose + length:.1f}", x2=f"{sx:.1f}",
                                       y2=f"{nose:.1f}", stroke=t["bolt"],
                                       **{"stroke-width": width, "stroke-linecap": "round",
                                          "opacity": 0}),
                          [("x1", [(0, f"{sx:.1f}"), (t0, f"{sx:.1f}"),
                                   (t0 + 0.24, f"{tx:.1f}"), (t0 + 0.25, f"{tx:.1f}")]),
                           ("y1", [(0, f"{nose + length:.1f}"), (t0, f"{nose + length:.1f}"),
                                   (t0 + 0.24, f"{ty + length:.1f}"),
                                   (t0 + 0.25, f"{ty + length:.1f}")]),
                           ("x2", [(0, f"{sx:.1f}"), (t0, f"{sx:.1f}"),
                                   (t0 + 0.24, f"{tx:.1f}"), (t0 + 0.25, f"{tx:.1f}")]),
                           ("y2", [(0, f"{nose:.1f}"), (t0, f"{nose:.1f}"),
                                   (t0 + 0.24, f"{ty:.1f}"), (t0 + 0.25, f"{ty:.1f}")]),
                           ("opacity", [(0, 0), (t0, 0), (t0 + 0.02, op),
                                        (t0 + 0.24, op), (t0 + 0.26, 0)])]))
        # the impact: a bright burst that blooms and dies in a quarter second
        els.append(El("circle", dict(cx=f"{tx:.1f}", cy=f"{ty:.1f}", r=2.0, fill=t["hit"],
                                     opacity=0, style="filter:blur(0.4px)"),
                      [("r", [(0, 2.0), (t0 + 0.24, 2.0), (t0 + 0.40, 13)]),
                       ("opacity", [(0, 0), (t0 + 0.23, 0), (t0 + 0.27, 0.95),
                                    (t0 + 0.44, 0)])]))
        # the hit: white flash on the cell, a ring, four sparks
        els.append(El("rect", dict(x=f"{gx + c*pitch:.2f}", y=f"{gy + r*pitch:.2f}",
                                   width=f"{cell:.2f}", height=f"{cell:.2f}",
                                   rx=f"{cell*0.22:.2f}", fill=t["hit"], opacity=0),
                      [("opacity", [(0, 0), (t0 + 0.23, 0), (t0 + 0.27, 1), (t0 + 0.75, 0)])]))
        els.append(El("circle", dict(cx=f"{tx:.1f}", cy=f"{ty:.1f}", r=1.5, fill="none",
                                     stroke=t["hit"], opacity=0, **{"stroke-width": 1.4}),
                      [("r", [(0, 1.5), (t0 + 0.24, 1.5), (t0 + 0.72, 16)]),
                       ("opacity", [(0, 0), (t0 + 0.23, 0), (t0 + 0.28, 0.85), (t0 + 0.72, 0)])]))
        els.append(El("rect", dict(x=f"{gx + c*pitch:.2f}", y=f"{gy + r*pitch:.2f}",
                                   width=f"{cell:.2f}", height=f"{cell:.2f}",
                                   rx=f"{cell*0.22:.2f}", fill="none", stroke=t["edge"],
                                   **{"stroke-width": 1, "stroke-dasharray": "2 2"},
                                   opacity=0),
                      [("opacity", [(0, 0), (td_ := t0 + 0.40, 0), (t0 + 0.42, 0.75),
                                    (CYCLE, 0.75)])]))
        # the brick itself breaks apart: six shards fly out and fade
        for i, (dx, dy, rot) in enumerate([(9, -11, 40), (-9, -12, -35), (12, 6, 25),
                                           (-11, 7, -30), (5, -14, 15), (-6, 12, -20)]):
            els.append(El("rect", dict(x=f"{tx - 3.0:.1f}", y=f"{ty - 3.0:.1f}",
                                       width="6.0", height="6.0", rx="1.4",
                                       fill=t["ramp"][min(level + 1, 4)], opacity=0),
                          [("x", [(0, f"{tx - 3.0:.1f}"), (t0 + 0.24, f"{tx - 3.0:.1f}"),
                                  (t0 + 0.78, f"{tx - 3.0 + dx:.1f}")]),
                           ("y", [(0, f"{ty - 3.0:.1f}"), (t0 + 0.24, f"{ty - 3.0:.1f}"),
                                  (t0 + 0.78, f"{ty - 3.0 + dy:.1f}")]),
                           ("opacity", [(0, 0), (t0 + 0.23, 0), (t0 + 0.26, 1),
                                        (t0 + 0.78, 0)])]))
        for dx, dy in [(11, -10), (-10, -12), (14, 5), (-13, 4)]:
            els.append(El("circle", dict(cx=f"{tx:.1f}", cy=f"{ty:.1f}", r=1.9,
                                         fill=t["hud"], opacity=0),
                          [("cx", [(0, f"{tx:.1f}"), (t0 + 0.24, f"{tx:.1f}"),
                                   (t0 + 0.62, f"{tx + dx:.1f}")]),
                           ("cy", [(0, f"{ty:.1f}"), (t0 + 0.24, f"{ty:.1f}"),
                                   (t0 + 0.62, f"{ty + dy:.1f}")]),
                           ("opacity", [(0, 0), (t0 + 0.23, 0), (t0 + 0.25, 0.95),
                                        (t0 + 0.62, 0)])]))

    # the run timer: a bar along the bottom that fills as the cycle advances,
    # then snaps back to empty when the patrol starts over
    bar_y = h - 7
    els.append(El("rect", dict(x=f"{gx:.1f}", y=f"{bar_y:.1f}", width=f"{grid_w:.1f}",
                               height="3.5", rx="1.75", fill=t["edge"], opacity="0.9")))
    els.append(El("rect", dict(x=f"{gx:.1f}", y=f"{bar_y:.1f}", width=f"{grid_w:.1f}",
                               height="3.5", rx="1.75", fill=t["hud"], opacity="0.95",
                               style=f"transform-box:fill-box;transform-origin:left center;"
                                     f"animation:prog {CYCLE}s linear infinite" if at is None
                                     else f"transform-box:fill-box;transform-origin:left center;"
                                          f"transform:scaleX({at/CYCLE:.4f})")))

    # score, bottom left, kept small so it reads as a game HUD and not a label
    total = sum(d["count"] for d in cells.values())
    hud_parts = []
    step = max(1, total // SHOTS)
    for idx, (k, t0, c, r) in enumerate(shots):
        val = min(total, step * (k + 1))
        start = 0.0 if k == 0 else t0 + 0.27
        end = CYCLE if idx == len(shots) - 1 else shots[idx + 1][1] + 0.245
        hud_parts.append(El("text", dict(x="22", y=f"{h-13:.0f}", fill=t["hud"], opacity=0,
                                         **{"font-family": "'Courier New', monospace",
                                            "font-size": 11, "letter-spacing": "1.6"}),
                                [("opacity", [(0, 0), (start, 0.55), (end, 0.55),
                                              (min(end + 0.02, CYCLE), 0), (CYCLE, 0)])],
                                raw=f"SCORE {val:05d}"))
    hud = El("g", dict(), raw="".join(x.render(at) for x in hud_parts))

    head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h:.0f}" '
            f'viewBox="0 0 {W} {h:.0f}" role="img" aria-label="A ship shooting through my contribution graph">',
            "<defs>",
            f'<radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">'
            f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity="0.42"/>'
            f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>',
            "</defs>"]
    body = "".join(e.render(at) for e in els)
    if at is None:
        # CSS keyframes, not SMIL: animateTransform on the group is ignored by
        # Chrome when the SVG is loaded through an <img>, which leaves the ship
        # parked in the top-left corner. CSS transforms do run there.
        head.append(
            f'<style>@keyframes patrol{{'
            f'0%{{transform:translate({x0:.1f}px,{ship_y:.1f}px)}}'
            f'50%{{transform:translate({x1:.1f}px,{ship_y:.1f}px)}}'
            f'100%{{transform:translate({x0:.1f}px,{ship_y:.1f}px)}}}}'
            f'@keyframes prog{{0%{{transform:scaleX(0)}}100%{{transform:scaleX(1)}}}}</style>')
        ship = f'<g style="animation:patrol {CYCLE}s linear infinite">{ship_sprite(t, SHIP_SCALE)}</g>'
    else:
        ship = (f'<g transform="translate({ship_x(at):.1f},{ship_y:.1f})">'
                f'{ship_sprite(t, SHIP_SCALE)}</g>')
    return "".join(head) + body + hud.render(at) + ship + "</svg>", W, h


def main():
    at = None
    if "--at" in sys.argv:
        at = float(sys.argv[sys.argv.index("--at") + 1])
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        svg, w, h = build(theme, at)
        name = f"shooter-{theme}.svg" if at is None else f"frame-{theme}.svg"
        path = out_dir / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path} ({w}x{h:.0f}, {len(svg)//1024} KB)")


if __name__ == "__main__":
    main()
