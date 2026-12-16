"""Volumes of the torus3d.py cells, from the (R, Z) layer curves stored in its result json.

Cell volume = integral over the (R, Z) region between two layer curves, inside its sector, of
2 pi R (1 - toroidal fraction removed by the 18 port slots and, for |Z| < 50 cm, the 4 ICRF ports).
Integration on a 2 mm (R, Z) grid with the even-odd point-in-polygon test of intercept.py.
Check: the same routine on the plasma-facing curve gives the analytic torus volume of the polygon
(Pappus) to < 0.1 % (printed by `python geom3d.py`).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from intercept import inside   # noqa: E402

SLOT_PHI = [10.0 + 20.0 * k for k in range(18)]


def _phi_frac(R, Z, info, module):
    """Toroidal fraction of a circle of radius R kept by a cell (slots, ICRF removed)."""
    keep = np.ones_like(R)
    w_s = info["W_SLOT"] / 2.0
    ic = info["ICRF"]
    in_icrf_band = np.abs(Z) < ic["half_h"]
    half_ic = np.degrees(np.arcsin(np.clip(0.5 * ic["w"] / R, 0, 1)))
    half_sl = np.degrees(np.arcsin(np.clip(w_s / R, 0, 1)))
    cut_icrf = len(ic["phi"]) * 2 * half_ic / 360.0
    if module and info["variant"] in ("hot", "cold"):
        cut_sl = np.zeros_like(R)
        for p in SLOT_PHI:
            # a slot that lies wholly inside an ICRF opening is not removed twice
            d = np.min([abs(((p - q) + 180) % 360 - 180) for q in ic["phi"]])
            inside_ic = in_icrf_band & (d + half_sl <= half_ic)
            cut_sl += np.where(inside_ic, 0.0, 2 * half_sl / 360.0)
        keep = keep - cut_sl
    return keep - np.where(in_icrf_band, cut_icrf, 0.0)


def layer_volume(info, sec, k, module, zrows=None, h=0.2):
    """Volume [cm^3] of layer k of sector sec; optionally split into rows of the z grid zrows."""
    Ri, Zi = (np.asarray(a) for a in info["curves"][sec][k])
    Ro, Zo = (np.asarray(a) for a in info["curves"][sec][k + 1])
    rc, zc = info["R_CUT"], info["Z_CUT"]
    r = np.arange(rc + h / 2, Ro.max() + h, h)
    z = np.arange(-zc + h / 2, zc, h)
    RR, ZZ = np.meshgrid(r, z)
    m = inside(RR, ZZ, Ro, Zo) & ~inside(RR, ZZ, Ri, Zi)
    modk = [j for j, l in enumerate(info["stacks"][sec]) if l[3]]
    icut = sec == "OUT" and k <= (max(modk) if modk else 1)   # torus3d: ICRF replaces armour .. module layers
    w = 2 * np.pi * RR * h * h * m
    keep = _phi_frac(RR, ZZ, info, module) if icut else np.ones_like(RR)
    w = w * keep
    if zrows is None:
        return float(w.sum())
    idx = np.clip(np.digitize(ZZ[:, 0], zrows) - 1, 0, len(zrows) - 2)
    return np.array([w[idx == i].sum() for i in range(len(zrows) - 1)])


def cell_volumes(info, names):
    out = {}
    stk = info["stacks"]["OUT"]
    for n in names:
        k = [l[0] for l in stk].index(n)
        out[n] = layer_volume(info, "OUT", k, bool(stk[k][3]))
    return out


def area_on_curve(info, k, h=0.2):
    """Surface area [cm^2] of curve k of the OUT sector (slots/ICRF removed), by d(volume)/d(thickness)."""
    stk = info["stacks"]["OUT"]
    return layer_volume(info, "OUT", k, bool(stk[k][3]), h=h) / stk[k][1]


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "torus3d_hot.json")
    info = json.load(open(path))["info"]
    # check: full revolved polygon (no sector cut, no openings) vs Pappus on the polygon itself
    R, Z = (np.asarray(a) for a in info["curves"]["OUT"][0])
    A = 0.5 * np.sum(R * np.roll(Z, -1) - np.roll(R, -1) * Z)
    Rc = np.sum((R + np.roll(R, -1)) * (R * np.roll(Z, -1) - np.roll(R, -1) * Z)) / (6 * A)
    pappus = 2 * np.pi * Rc * abs(A)
    h = 0.2
    rr = np.arange(R.min() - 1, R.max() + 1, h) + h / 2
    zz = np.arange(Z.min() - 1, Z.max() + 1, h) + h / 2
    RR, ZZ = np.meshgrid(rr, zz)
    grid = float((2 * np.pi * RR * h * h * inside(RR, ZZ, R, Z)).sum())
    print(f"check: plasma-chamber volume grid {grid / 1e6:.4f} m3 vs Pappus {pappus / 1e6:.4f} m3 "
          f"({100 * (grid / pappus - 1):+.3f} %)")
    names = [l[0] for l in info["stacks"]["OUT"]]
    print({n: round(v / 1e6, 3) for n, v in cell_volumes(info, names).items()})
