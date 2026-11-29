"""Desert Wish: a single glowing orb half-buried in night dunes. (DRY-RUN sample made by the artist)"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from scripts.art.svgkit import *

NAVY, NAVY2, DUNE, DUNE_LINE, GOLD, GOLD2 = "#1E2A40", "#263149", "#433D46", "#72675F", "#D8B567", "#ECC887"

def make(w, h):
    s = canvas(w, h); x, y, pw, ph = panel(w, h); u = pw / 2856
    clip(s, x, y, pw, ph)
    s.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" fill="{NAVY}"/>')
    # night sky: straight fine lines
    yy = y + 40 * u
    while yy < y + ph * 0.62:
        s.append(f'<line x1="{x}" y1="{yy:.0f}" x2="{x+pw}" y2="{yy:.0f}" stroke="{NAVY2}" stroke-width="{4*u:.1f}"/>'); yy += 34 * u
    # far dunes then near dune, all contour lines
    contour_dunes(s, x, x + pw, y + ph * 0.66, ph * 0.14, 10, "#3A3A4C", "#2C3046", 4 * u, seed=7)
    ridge = contour_dunes(s, x, x + pw, y + ph * 0.86, ph * 0.22, 26, DUNE_LINE, DUNE, 4 * u, seed=11)
    # the orb, lower-left third, half sunk in the near dune
    ox = x + pw * 0.36; oy = ridge(ox, 0) + 40 * u; r = 120 * u
    s.append(f'<defs><radialGradient id="g"><stop offset="0" stop-color="{GOLD2}" stop-opacity="0.25"/><stop offset="1" stop-color="{GOLD2}" stop-opacity="0"/></radialGradient></defs>')
    s.append(f'<circle cx="{ox}" cy="{oy}" r="{r*4.2}" fill="url(#g)"/>')
    rings(s, ox, oy, r * 1.6, r * 3.4, 46 * u, GOLD2, 3 * u, opacity=0.18)
    s.append(f'<clipPath id="above"><rect x="{x}" y="{y}" width="{pw}" height="{oy - y + r*0.15}"/></clipPath>')
    s.append(f'<g clip-path="url(#above)"><circle cx="{ox}" cy="{oy}" r="{r}" fill="{GOLD}"/>'
             f'<circle cx="{ox - r*0.3}" cy="{oy - r*0.35}" r="{r*0.28}" fill="{GOLD2}" opacity="0.7"/>')
    for i, (dx, dy) in enumerate([(-0.25, -0.05), (0.2, -0.2), (0.05, -0.55)]):  # 3 tiny stars inside
        cx, cy, rs = ox + dx * r, oy + dy * r, r * 0.11
        pts = " ".join(f"{cx + rs*(1 if k%2==0 else 0.45)*math.cos(math.pi/2 + k*math.pi/5):.1f},{cy - rs*(1 if k%2==0 else 0.45)*math.sin(math.pi/2 + k*math.pi/5):.1f}" for k in range(10))
        s.append(f'<polygon points="{pts}" fill="{SEAL}"/>')
    s.append('</g>')
    s.append(f'<line x1="{ox - r*1.3}" y1="{oy + r*0.15}" x2="{ox + r*1.3}" y2="{oy + r*0.15}" stroke="{DUNE_LINE}" stroke-width="{5*u:.1f}" stroke-linecap="round"/>')
    s.append('</g>')
    keyline(s, x, y, pw, ph, "#151D2E", w)
    signature(s, x, y, pw, "砂丘")
    return close(s)

here = pathlib.Path(__file__).parent
for size, (w, h) in {"11x14": (3300, 4200), "16x20": (4800, 6000)}.items():
    (here / f"DesertWish_{size}.svg").write_text(make(w, h))
