"""Standalone SVG plots with no plotting library."""

import math

from . import field

COLORS = ["#1f6fb4", "#c8501e", "#2e8b57", "#7a4fa3"]
INK = "#222"
GRID = "#ddd"


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _nice_ticks(lo, hi, n=6):
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=mag)
    t = math.ceil(lo / step) * step
    out = []
    while t <= hi + 1e-9 * step:
        out.append(round(t, 12))
        t += step
    return out


def _fmt(x):
    if x == 0:
        return "0"
    if abs(x) >= 1e4 or abs(x) < 1e-2:
        return "%.0e" % x
    return ("%.4g" % x)


class Axes:
    """One panel: a box at (x0, y0) of size (w, h) with data limits."""

    def __init__(self, out, x0, y0, w, h, xlim, ylim, xlabel="", ylabel="",
                 title="", ylog=False):
        self.out, self.x0, self.y0, self.w, self.h = out, x0, y0, w, h
        self.xlim, self.ylim, self.ylog = xlim, ylim, ylog
        self._frame(xlabel, ylabel, title)

    def px(self, x):
        return self.x0 + (x - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * self.w

    def py(self, y):
        if self.ylog:
            lo, hi = math.log10(self.ylim[0]), math.log10(self.ylim[1])
            f = (math.log10(max(y, self.ylim[0] * 1e-3)) - lo) / (hi - lo)
        else:
            f = (y - self.ylim[0]) / (self.ylim[1] - self.ylim[0])
        return self.y0 + self.h - f * self.h

    def _frame(self, xlabel, ylabel, title):
        o = self.out
        for t in _nice_ticks(*self.xlim):
            x = self.px(t)
            o.append(f'<line x1="{x:.1f}" y1="{self.y0}" x2="{x:.1f}" y2="{self.y0 + self.h}" stroke="{GRID}"/>')
            o.append(f'<text x="{x:.1f}" y="{self.y0 + self.h + 14}" font-size="11" text-anchor="middle">{_fmt(t)}</text>')
        if self.ylog:
            lo, hi = math.floor(math.log10(self.ylim[0])), math.ceil(math.log10(self.ylim[1]))
            yt = [10.0 ** k for k in range(lo, hi + 1)]
        else:
            yt = _nice_ticks(*self.ylim)
        for t in yt:
            if t < self.ylim[0] * 0.999 or t > self.ylim[1] * 1.001:
                continue
            y = self.py(t)
            o.append(f'<line x1="{self.x0}" y1="{y:.1f}" x2="{self.x0 + self.w}" y2="{y:.1f}" stroke="{GRID}"/>')
            o.append(f'<text x="{self.x0 - 5}" y="{y + 4:.1f}" font-size="11" text-anchor="end">{_fmt(t)}</text>')
        o.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.w}" height="{self.h}" fill="none" stroke="{INK}"/>')
        if xlabel:
            o.append(f'<text x="{self.x0 + self.w / 2}" y="{self.y0 + self.h + 30}" font-size="12" text-anchor="middle">{_esc(xlabel)}</text>')
        if ylabel:
            cx, cy = self.x0 - 44, self.y0 + self.h / 2
            o.append(f'<text x="{cx}" y="{cy}" font-size="12" text-anchor="middle" transform="rotate(-90 {cx} {cy})">{_esc(ylabel)}</text>')
        if title:
            o.append(f'<text x="{self.x0}" y="{self.y0 - 8}" font-size="13" font-weight="bold">{_esc(title)}</text>')

    def line(self, xs, ys, color=COLORS[0], width=1.5, dash=None):
        pts = " ".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in zip(xs, ys)
                       if y is not None)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{d}/>')

    def points(self, xs, ys, errs=None, color=COLORS[0], r=3.5):
        for k, (x, y) in enumerate(zip(xs, ys)):
            if y is None:
                continue
            e = errs[k] if errs else None
            if e:
                self.out.append(f'<line x1="{self.px(x):.1f}" y1="{self.py(y - e):.1f}" x2="{self.px(x):.1f}" y2="{self.py(y + e):.1f}" stroke="{color}"/>')
            self.out.append(f'<circle cx="{self.px(x):.1f}" cy="{self.py(y):.1f}" r="{r}" fill="{color}"/>')

    def vline(self, x, color="#888", dash="4 3"):
        self.out.append(f'<line x1="{self.px(x):.1f}" y1="{self.y0}" x2="{self.px(x):.1f}" y2="{self.y0 + self.h}" stroke="{color}" stroke-dasharray="{dash}"/>')

    def text(self, x, y, s, color=INK, size=11):
        self.out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{_esc(s)}</text>')


def _svg(width, height, body):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="sans-serif">\n'
            f'<rect width="{width}" height="{height}" fill="white"/>\n'
            + "\n".join(body) + "\n</svg>\n")


def iv_svg(v, i, fit=None, title="Probe I-V"):
    """Current in microamperes against volts with the fits laid over it."""
    body = []
    iu = [x * 1e6 for x in i]
    lo, hi = min(iu), max(iu)
    pad = 0.05 * (hi - lo or 1)
    ax = Axes(body, 70, 40, 640, 330, (v[0], v[-1]), (lo - pad, hi + pad),
              "probe voltage (V)", "current (uA)", title)
    zero = ax.py(0.0)
    body.append(f'<line x1="{ax.x0}" y1="{zero:.1f}" x2="{ax.x0 + ax.w}" y2="{zero:.1f}" stroke="#999"/>')
    ax.line(v, iu, COLORS[0], 1.5)
    if fit is not None:
        if fit.ion_line:
            a, b = fit.ion_line
            ax.line([v[0], v[-1]], [(a + b * v[0]) * 1e6, (a + b * v[-1]) * 1e6],
                    COLORS[1], 1.2, "6 4")
        if fit.te_line and fit.te_lo_v is not None:
            xs = [fit.te_lo_v + (fit.te_hi_v - fit.te_lo_v) * k / 20 for k in range(21)]
            ia, ib = fit.ion_line
            ax.line(xs, [(math.exp(fit.te_line[0] + fit.te_line[1] * x) + ia + ib * x) * 1e6
                         for x in xs], COLORS[2], 2.5)
        if fit.vf is not None:
            ax.vline(fit.vf)
            ax.text(ax.px(fit.vf) + 3, ax.y0 + 14, "Vf %.1f V" % fit.vf)
        if fit.vp is not None:
            ax.vline(fit.vp, COLORS[3])
            ax.text(ax.px(fit.vp) - 3, ax.y0 + 28, "Vp %.1f V" % fit.vp, COLORS[3])
        lines = []
        if fit.te_ev:
            lines.append("Te %.2f eV" % fit.te_ev + (" +- %.2f" % fit.te_err_ev if fit.te_err_ev else ""))
        if fit.n_is_m3:
            lines.append("n %.2e m^-3" % fit.n_is_m3)
        if fit.i_is_a:
            lines.append("Iis %.2f uA" % (fit.i_is_a * 1e6))
        for k, s in enumerate(lines):
            ax.text(ax.x0 + 10, ax.y0 + 20 + 15 * k, s)
        for k, s in enumerate(fit.flags):
            ax.text(ax.x0 + 10, ax.y0 + ax.h - 10 - 14 * k, s, "#a00")
    return _svg(740, 410, body)


def profile_svg(profile, title="Axial profile"):
    """Four panels against z: Te, n, Vf and Vp, with magnets on and off."""
    body = []
    body.append(f'<text x="30" y="22" font-size="15" font-weight="bold">{_esc(title)}</text>')
    series = {k: v for k, v in profile.items() if v}
    colors = {"on": COLORS[0], "off": COLORS[1]}
    zmax = field.GAP_MM

    def panel(x0, y0, key, err, label, ylog=False, ylim=None, title2=""):
        vals = [r[key] for s in series.values() for r in s if r.get(key) is not None]
        if ylim is None:
            if vals:
                lo, hi = min(vals), max(vals)
                if ylog:
                    ylim = (10 ** math.floor(math.log10(lo)), 10 ** math.ceil(math.log10(hi)))
                else:
                    pad = 0.1 * (hi - lo or 1)
                    ylim = (min(0.0, lo - pad) if lo >= 0 else lo - pad, hi + pad)
            else:
                ylim = (1, 10) if ylog else (0, 1)
        ax = Axes(body, x0, y0, 330, 200, (0, zmax), ylim, "z from grounded plate (mm)",
                  label, title2, ylog)
        for name, s in series.items():
            xs = [r["z_mm"] for r in s]
            ax.line([x for x, r in zip(xs, s) if r.get(key) is not None],
                    [r[key] for r in s if r.get(key) is not None], colors[name], 1.2)
            ax.points(xs, [r.get(key) for r in s], [r.get(err) for r in s] if err else None,
                      colors[name])
        return ax

    panel(70, 60, "te_ev", "te_err", "Te (eV)", title2="electron temperature")
    panel(470, 60, "n_m3", "n_err", "n (m^-3)", ylog=True, title2="density from ion saturation")
    a = panel(70, 330, "vp", "vp_err", "Vp (V)", title2="plasma potential")
    panel(470, 330, "vf", "vf_err", "Vf (V)", title2="floating potential")
    lx = 70
    for name, s in series.items():
        body.append(f'<circle cx="{lx + 6}" cy="{a.y0 + a.h + 52}" r="4" fill="{colors[name]}"/>')
        body.append(f'<text x="{lx + 16}" y="{a.y0 + a.h + 56}" font-size="12">magnets {name}</text>')
        lx += 120
    return _svg(900, 640, body)


def field_svg(r_mids=(23.5,), title="Mirror field and flux tube"):
    """B(z) on a log axis above the tube outline at 1:1 (300 x 47 mm bore),
    with the flux tubes through the mid-plane radii r_mids."""
    body = []
    zs = [k * 2.0 for k in range(151)]
    bs = [field.b_mt(z) for z in zs]
    top = Axes(body, 70, 40, 640, 220, (0, field.GAP_MM), (1, 1000),
               "", "B on axis (mT)", title, ylog=True)
    top.line(zs, bs, COLORS[0], 2)
    for z in (0, 140, 300):
        top.points([z], [field.b_mt(z)], color=COLORS[1])
        top.text(top.px(z) + 6, top.py(field.b_mt(z)) - 6, "%.1f mT" % field.b_mt(z))
    # the tube at 1:1: 640 px must be 300 mm wide, so 1 mm = 640/300 px
    s = 640.0 / field.GAP_MM
    x0, yc = 70, 340 + 47 * s / 2
    h = 47 * s
    body.append(f'<rect x="{x0}" y="{yc - h / 2:.1f}" width="{640}" height="{h:.1f}" fill="#f4f8fb" stroke="{INK}" stroke-width="2"/>')
    body.append(f'<line x1="{x0}" y1="{yc:.1f}" x2="{x0 + 640}" y2="{yc:.1f}" stroke="#aaa" stroke-dasharray="6 4"/>')
    for k, rm in enumerate(r_mids):
        col = COLORS[(k + 1) % len(COLORS)]
        up = " ".join(f"{x0 + z * s:.1f},{yc - field.flux_radius_mm(z, rm) * s:.1f}" for z in zs)
        dn = " ".join(f"{x0 + z * s:.1f},{yc + field.flux_radius_mm(z, rm) * s:.1f}" for z in zs)
        body.append(f'<polyline points="{up}" fill="none" stroke="{col}" stroke-width="2"/>')
        body.append(f'<polyline points="{dn}" fill="none" stroke="{col}" stroke-width="2"/>')
        body.append(f'<text x="{x0 + 8}" y="{yc - h / 2 - 6 - 14 * k:.1f}" font-size="11" fill="{col}">flux tube, r = {rm:g} mm at the mid-plane: '
                    f'{field.flux_radius_mm(0, rm):.1f} mm at z = 0, {field.flux_radius_mm(field.GAP_MM, rm):.1f} mm at z = 300</text>')
    body.append(f'<text x="{x0 + 320}" y="{yc + h / 2 + 18:.1f}" font-size="11" text-anchor="middle">tube 300 mm long, 47 mm bore, drawn at 1:1 (grounded plate on the left)</text>')
    return _svg(740, int(yc + h / 2 + 34), body)
