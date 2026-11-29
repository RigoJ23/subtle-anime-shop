"""Small building blocks for house-style SVGs (frame, keyline, line textures, kanji + seal).
The artist writes one generator per design that imports these, so every piece shares the same frame and signature."""
import math
import random

CREAM = "#EDE3CF"; CREAM_SOFT = "#DCD7C3"; SEAL = "#A33B30"


def canvas(w, h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            f'<rect width="{w}" height="{h}" fill="{CREAM}"/>']


def panel(w, h):
    b = round(w * 0.0673)
    return b, b, w - 2 * b, h - 2 * b  # x, y, pw, ph


def clip(svg, x, y, pw, ph, cid="p"):
    svg.append(f'<defs><clipPath id="{cid}"><rect x="{x}" y="{y}" width="{pw}" height="{ph}"/></clipPath></defs>')
    svg.append(f'<g clip-path="url(#{cid})">')


def keyline(svg, x, y, pw, ph, color, w):
    svg.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" fill="none" stroke="{color}" stroke-width="{max(3, round(w*0.0012))}"/>')


def wavy_lines(svg, x0, x1, y0, y1, gap, amp, wl, color, sw, opacity=1.0, seed=1):
    rnd = random.Random(seed)
    y = y0
    while y < y1:
        ph = rnd.random() * 6.28
        a = amp * (0.6 + rnd.random() * 0.8)
        pts = [f"{x:.0f},{y + a * math.sin(ph + x / wl * 6.28):.1f}" for x in range(int(x0), int(x1) + 40, 40)]
        svg.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" opacity="{opacity}"/>')
        y += gap * (0.85 + rnd.random() * 0.3)


def contour_dunes(svg, x0, x1, base, height, n, color, fill, sw, seed=3):
    """Stacked contour bands: a dune / hill mass made from parallel lines."""
    rnd = random.Random(seed)
    freqs = [(rnd.uniform(0.6, 1.4), rnd.uniform(0, 6.28)) for _ in range(3)]

    def ridge(x, k):
        t = (x - x0) / (x1 - x0)
        v = sum(math.sin(f * t * 6.28 + p) / (i + 1) for i, (f, p) in enumerate(freqs))
        return base - height * (0.55 + 0.25 * v) * (1 - k / n * 0.9)

    top = [f"{x:.0f},{ridge(x, 0):.1f}" for x in range(int(x0), int(x1) + 30, 30)]
    svg.append(f'<polygon points="{x0},{base + 4000} {" ".join(top)} {x1},{base + 4000}" fill="{fill}"/>')
    for k in range(n):
        pts = [f"{x:.0f},{ridge(x, 0) + k * (height / n) * 0.9 + 12 * math.sin(x / 300 + k):.1f}" for x in range(int(x0), int(x1) + 30, 30)]
        svg.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')
    return ridge


def rings(svg, cx, cy, r0, r1, step, color, sw, opacity=1.0):
    r = r0
    while r <= r1:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" opacity="{opacity}"/>')
        r += step


def signature(svg, x, y, pw, kanji, color=CREAM):
    """Vertical kanji title + red seal, top-right of the panel."""
    fs = round(pw * 0.046)
    cx = x + pw - round(pw * 0.085)
    ty = y + round(pw * 0.09)
    for i, ch in enumerate(kanji):
        svg.append(f'<text x="{cx}" y="{ty + i * fs * 1.12}" font-family="Noto Serif CJK JP" font-size="{fs}" fill="{color}" text-anchor="middle" dominant-baseline="hanging">{ch}</text>')
    sy = ty + len(kanji) * fs * 1.12 + fs * 0.45
    s = round(fs * 0.62)
    svg.append(f'<rect x="{cx - s/2}" y="{sy}" width="{s}" height="{s}" fill="{SEAL}"/>')
    svg.append(f'<rect x="{cx - s*0.3}" y="{sy + s*0.2}" width="{s*0.6}" height="{s*0.6}" fill="none" stroke="{CREAM}" stroke-width="{max(3, s*0.06)}"/>')


def close(svg):
    svg.append("</svg>")
    return "\n".join(svg)
