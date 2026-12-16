"""The Paschen curve as a standalone SVG: measured points with error bars,
the fitted curve and Chen's minimum. No plotting library."""

import math
from xml.sax.saxutils import escape

from . import paschen

W, H = 760, 480
L, R, T, B = 70, 20, 40, 55
POINT, CURVE, REF, GRID, TEXT = "#0072B2", "#D55E00", "#009E73", "#d9d9d9", "#222222"


def _decades(lo, hi):
    return [10.0 ** e for e in range(math.floor(math.log10(lo)), math.ceil(math.log10(hi)) + 1)]


def svg(result, title=None):
    """result: analysis.analyse() output."""
    pts = [p for p in result["points"] if p["pd"] > 0]
    gas = result["gas"]
    fit = result["fit"]
    if not pts:
        raise ValueError("no breakdown points to plot")
    chen_v, chen_pd = paschen.GASES[gas][3], paschen.GASES[gas][4]
    pds = [p["pd"] for p in pts] + [chen_pd]
    lo = 10 ** math.floor(math.log10(min(pds) / 1.5))
    hi = 10 ** math.ceil(math.log10(max(pds) * 1.5))
    vmax = max(2200.0, max(p["vb"] + p["sd"] for p in pts) * 1.05)

    def X(pd):
        return L + (math.log10(pd) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (W - L - R)

    def Y(v):
        return H - B - v / vmax * (H - T - B)

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
         f'width="{W}" height="{H}" font-family="sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for d in _decades(lo, hi):
        x = X(d)
        o.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H - B}" stroke="{GRID}"/>')
        o.append(f'<text x="{x:.1f}" y="{H - B + 18}" text-anchor="middle" fill="{TEXT}">{d:g}</text>')
    v = 0
    while v <= vmax:
        y = Y(v)
        o.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" stroke="{GRID}"/>')
        o.append(f'<text x="{L - 8}" y="{y + 4:.1f}" text-anchor="end" fill="{TEXT}">{v:.0f}</text>')
        v += 500
    o.append(f'<line x1="{L}" y1="{Y(2000):.1f}" x2="{W - R}" y2="{Y(2000):.1f}" '
             f'stroke="{TEXT}" stroke-dasharray="5 4"/>')
    o.append(f'<text x="{W - R - 4}" y="{Y(2000) - 5:.1f}" text-anchor="end" fill="{TEXT}">'
             f'module limit 2 kV</text>')
    o.append(f'<text x="{(L + W - R) / 2}" y="{H - 12}" text-anchor="middle" fill="{TEXT}">'
             f'pd (Torr cm)</text>')
    o.append(f'<text x="16" y="{(T + H - B) / 2}" text-anchor="middle" fill="{TEXT}" '
             f'transform="rotate(-90 16 {(T + H - B) / 2})">breakdown voltage (V)</text>')
    name = title or f"{paschen.GAS_NAMES[gas]}, {result['gap_mm']:g} mm gap"
    o.append(f'<text x="{L}" y="24" fill="{TEXT}" font-size="15" font-weight="bold">'
             f'{escape(name)}</text>')

    if fit:
        path = []
        n = 200
        for i in range(n + 1):
            pd = lo * (hi / lo) ** (i / n)
            vv = paschen.vb_pd(pd, fit["A"], fit["B"], fit["gamma"])
            if vv is None or vv > vmax:
                continue
            path.append(f"{X(pd):.1f},{Y(vv):.1f}")
        if path:
            o.append(f'<polyline points="{" ".join(path)}" fill="none" stroke="{CURVE}" '
                     f'stroke-width="2"/>')

    o.append(f'<path d="M{X(chen_pd):.1f},{Y(chen_v) - 7:.1f} l7,7 l-7,7 l-7,-7 z" '
             f'fill="none" stroke="{REF}" stroke-width="2"/>')
    o.append(f'<text x="{X(chen_pd) + 11:.1f}" y="{Y(chen_v) + 4:.1f}" fill="{REF}">'
             f'Chen minimum</text>')
    for p in pts:
        x, y = X(p["pd"]), Y(p["vb"])
        if p["sd"] > 0:
            o.append(f'<line x1="{x:.1f}" y1="{Y(p["vb"] - p["sd"]):.1f}" x2="{x:.1f}" '
                     f'y2="{Y(p["vb"] + p["sd"]):.1f}" stroke="{POINT}" stroke-width="1.5"/>')
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{POINT}"/>')

    lx, ly = W - R - 190, T + 28
    for i, (txt, col, kind) in enumerate((("measured, mean and spread", POINT, "dot"),
                                          ("fitted curve", CURVE, "line"),
                                          ("Chen minimum", REF, "dia"))):
        y = ly + 18 * i
        if kind == "dot":
            o.append(f'<circle cx="{lx}" cy="{y - 4}" r="4" fill="{col}"/>')
        elif kind == "line":
            o.append(f'<line x1="{lx - 8}" y1="{y - 4}" x2="{lx + 8}" y2="{y - 4}" '
                     f'stroke="{col}" stroke-width="2"/>')
        else:
            o.append(f'<path d="M{lx},{y - 10} l6,6 l-6,6 l-6,-6 z" fill="none" '
                     f'stroke="{col}" stroke-width="2"/>')
        o.append(f'<text x="{lx + 16}" y="{y}" fill="{TEXT}">{txt}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"
