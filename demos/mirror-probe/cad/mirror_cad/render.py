"""Shaded renders of the assembly (matplotlib painter's algorithm on tessellated faces).

No GPU or display needed: each part is tessellated, every triangle is lit by
one light and drawn far-to-near. Good enough to check layout by eye.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

COLOURS = {"base": "#90a4ae", "enclosure": "#546e7a", "cover": "#b3e5fc", "chamber": "#7e57c2",
           "gas": "#1e88e5", "hv": "#e53935", "control": "#43a047", "interlock": "#fdd835",
           "magnet": "#ff8f00", "probe": "#00897b"}
VIEWS = {"iso": (1.0, -1.3, 0.9), "front": (0.0, -1.0, 0.0), "side": (1.0, 0.0, 0.0), "top": (0.0, 0.0, 1.0)}


def _mesh(part, tol):
    verts, tris = part.tessellate(tol, 0.5)
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    return v, np.array(tris, dtype=int).reshape(-1, 3)


def _basis(d):
    d = np.asarray(d, float)
    d /= np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.99 else np.array([0, 1.0, 0])
    x = np.cross(up, d)
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    return d, x, y


def render(items, out: Path, view: str = "iso", title: str = "", tol: float = 1.0, size=(10, 9),
           alpha_groups=()):
    d, ex, ey = _basis(VIEWS[view])
    light = np.array([0.4, -0.6, 0.8])
    light /= np.linalg.norm(light)
    polys, cols, depth = [], [], []
    for it in items:
        v, t = _mesh(it.part, tol)
        if not len(t):
            continue
        tri = v[t]                                     # (n, 3, 3)
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-9
        tri, n = tri[ok], n[ok] / ln[ok, None]
        facing = n @ d
        keep = facing > -0.05 if it.group not in alpha_groups else np.ones(len(n), bool)
        tri, n = tri[keep], n[keep]
        shade = 0.35 + 0.65 * np.abs(n @ light)
        base = np.array(matplotlib.colors.to_rgb(COLOURS.get(it.group, "#bdbdbd")))
        a = 0.18 if it.group in alpha_groups else 1.0
        c = np.clip(base[None, :] * shade[:, None], 0, 1)
        polys.append(np.stack([tri @ ex, tri @ ey], axis=2))
        cols.append(np.hstack([c, np.full((len(c), 1), a)]))
        depth.append((tri @ d).mean(axis=1))
    P, Cc, D = np.concatenate(polys), np.concatenate(cols), np.concatenate(depth)
    order = np.argsort(D)
    fig, ax = plt.subplots(figsize=size, dpi=120)
    ax.add_collection(PolyCollection(P[order], facecolors=Cc[order], edgecolors=Cc[order], linewidths=0.15))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title or view)
    handles = [plt.Line2D([], [], marker="s", ls="", color=COLOURS[g], label=g)
               for g in COLOURS if any(i.group == g for i in items)]
    ax.legend(handles=handles, loc="lower right", fontsize=8, frameon=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out
