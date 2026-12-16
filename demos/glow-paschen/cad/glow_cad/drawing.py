"""One dimensioned drawing (PDF) per custom part.

Three orthographic views in third-angle layout (front, top above it, right
side to its right) plus an isometric, each a hidden-line projection
(visible black, hidden grey dashed). Every view carries its overall
dimensions; the key dimensions, material, quantity and notes from the
part's Spec go in the table and title block. Units: mm.

A part with drilled faces (Spec.holes) gets one more sheet per face: the
outline with every hole labelled, and a table of hole centres from the
stated origin. templates() prints the same faces 1:1 on A4 sheets, to tape
on the stock and centre-punch through.
"""
from __future__ import annotations

import datetime as _dt
import math
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from build123d import Part  # noqa: E402

PROJECT = "Fusion lab demo - glow discharge and Paschen curve"
# (eye direction, page-up) for each view; third-angle projection
VIEWS = {"FRONT": ((0, -1, 0), (0, 0, 1)), "TOP": ((0, 0, 1), (0, 1, 0)),
         "RIGHT": ((1, 0, 0), (0, 0, 1)), "ISO": ((1, -1.3, 0.9), (0, 0, 1))}


def _lines(edges, n=24):
    out = []
    for e in edges:
        try:
            if e.geom_type == "LINE":
                pts = [e.position_at(0), e.position_at(1)]
            else:
                pts = e.positions([i / n for i in range(n + 1)])
        except Exception:
            continue
        out.append(([p.X for p in pts], [p.Y for p in pts]))
    return out


def project(part: Part, view: str):
    d, up = VIEWS[view]
    bb = part.bounding_box()
    c = bb.center()
    size = max(bb.size.X, bb.size.Y, bb.size.Z)
    origin = (c.X + d[0] * 4 * size, c.Y + d[1] * 4 * size, c.Z + d[2] * 4 * size)
    vis, hid = part.project_to_viewport(origin, up, (c.X, c.Y, c.Z))
    return _lines(vis), _lines(hid)


def _extent(lines):
    xs = [x for l in lines for x in l[0]]
    ys = [y for l in lines for y in l[1]]
    return min(xs), max(xs), min(ys), max(ys)


def _shift(lines, dx, dy):
    return [([x + dx for x in a], [y + dy for y in b]) for a, b in lines]


def _dim_h(ax, x0, x1, y, text, gap):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.5, color="#1565c0", shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y - gap * 0.15, text, ha="center", va="top", fontsize=6.5, color="#1565c0")


def _dim_v(ax, y0, y1, x, text, gap):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.5, color="#1565c0", shrinkA=0, shrinkB=0))
    ax.text(x - gap * 0.15, (y0 + y1) / 2, text, ha="right", va="center", rotation=90, fontsize=6.5, color="#1565c0")


def draw(spec, part: Part, out: Path, rev: str = "A") -> Path:
    views = {v: project(part, v) for v in VIEWS}
    ext = {v: _extent(views[v][0] + views[v][1]) for v in VIEWS}
    w = {v: ext[v][1] - ext[v][0] for v in VIEWS}
    h = {v: ext[v][3] - ext[v][2] for v in VIEWS}
    gap = 0.35 * max(max(w.values()), max(h.values()))
    # slot origins (lower-left of each view's extent) in page-mm
    slot = {"FRONT": (0, 0), "TOP": (0, h["FRONT"] + gap), "RIGHT": (w["FRONT"] + gap, 0),
            "ISO": (w["FRONT"] + gap, h["FRONT"] + gap)}

    fig = plt.figure(figsize=(16.54, 11.69))       # A3 landscape
    ax = fig.add_axes([0.04, 0.22, 0.62, 0.72])
    for v, (vis, hid) in views.items():
        dx, dy = slot[v][0] - ext[v][0], slot[v][1] - ext[v][2]
        for xs, ys in _shift(hid, dx, dy):
            ax.plot(xs, ys, color="#9e9e9e", lw=0.35, ls=(0, (3, 2)))
        for xs, ys in _shift(vis, dx, dy):
            ax.plot(xs, ys, color="black", lw=0.6)
        x0, y0 = slot[v]
        ax.text(x0 + w[v] / 2, y0 + h[v] + gap * 0.12, v, ha="center", fontsize=8, weight="bold")
        if v != "ISO":
            _dim_h(ax, x0, x0 + w[v], y0 - gap * 0.18, f"{w[v]:.1f}", gap)
            _dim_v(ax, y0, y0 + h[v], x0 - gap * 0.18, f"{h[v]:.1f}", gap)
    ax.set_aspect("equal")
    ax.axis("off")

    # key dimension table and notes (right column)
    tx = fig.add_axes([0.68, 0.22, 0.30, 0.72])
    tx.axis("off")
    rows = [[k, (f"{v:g}" if isinstance(v, (int, float)) else str(v))] for k, v in spec.dims.items()]
    bb = part.bounding_box()
    rows.append(["overall X x Y x Z", f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}"])
    tab = tx.table(cellText=rows, colLabels=["key dimension", "mm"], loc="upper left", colWidths=[0.55, 0.45])
    tab.auto_set_font_size(False)
    tab.set_fontsize(8)
    tab.scale(1, 1.4)
    note = "\n".join(textwrap.wrap(spec.notes, 62)) if spec.notes else ""
    general = ("General: mm; break sharp edges 0.5 unless noted; tolerances +/-0.2 machined, "
               "+/-1 fabricated; Views are not to a standard scale; "
               "dimensions govern."
               + (" Hole centres are on the next sheets." if spec.holes else ""))
    tx.text(0.0, 0.40, "Notes:\n" + note + "\n\n" + "\n".join(textwrap.wrap(general, 62)),
            fontsize=8, va="top", family="monospace")

    _title_block(fig, spec, rev)
    out.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(out) as pdf:
        pdf.savefig(fig)
        plt.close(fig)
        for face in (spec.holes() if spec.holes else []):
            _hole_sheets(pdf, spec, face, rev)
    return out


def _title_block(fig, spec, rev):
    tb = fig.add_axes([0.04, 0.03, 0.94, 0.15])
    tb.axis("off")
    tb.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1.2, transform=tb.transAxes))
    cells = [("PART", f"{spec.name}  -  {spec.title}"), ("MATERIAL", spec.material),
             ("QTY", str(spec.qty) + ("   (3D printed)" if spec.printed else "")),
             ("PROJECT", PROJECT), ("SOURCE", "projects/fusion/demos/glow-paschen/cad/glow_cad/custom.py"),
             ("REV / DATE", f"{rev}   {_dt.date.today().isoformat()}"), ("PROJECTION", "third angle, mm")]
    for i, (k, v) in enumerate(cells):
        y = 0.86 - i * 0.125
        tb.text(0.01, y, k, fontsize=7, color="#555", transform=tb.transAxes, va="center")
        tb.text(0.12, y, v, fontsize=9, transform=tb.transAxes, va="center")


# ---------------------------------------------------------------- hole tables and 1:1 templates
A3 = (16.54, 11.69)
A4 = (210.0, 297.0)                   # mm, portrait
TILE = (180.0, 255.0)                 # printed area of one template sheet
ROWS_PER_SHEET = 34


def face_extent(face) -> tuple:
    """u0, u1, v0, v1 of a drilled face's outline."""
    if face.outline[0] == "circle":
        _, u, v, r = face.outline
        return u - r, u + r, v - r, v + r
    _, u0, v0, u1, v1 = face.outline
    return u0, u1, v0, v1


def _draw_face(ax, face, cross: float, fontsize: float, offset: float):
    """Outline, holes with centre crosses and labels, and the origin mark, in the face's mm."""
    if face.outline[0] == "circle":
        _, u, v, r = face.outline
        ax.add_patch(plt.Circle((u, v), r, fill=False, lw=0.9))
    else:
        _, u0, v0, u1, v1 = face.outline
        ax.add_patch(plt.Rectangle((u0, v0), u1 - u0, v1 - v0, fill=False, lw=0.9))
    for label, u, v, d, _what in face.rows:
        r = d / 2
        ax.add_patch(plt.Circle((u, v), r, fill=False, lw=0.6))
        ax.plot([u - r - cross, u + r + cross], [v, v], color="black", lw=0.3)
        ax.plot([u, u], [v - r - cross, v + r + cross], color="black", lw=0.3)
        ax.text(u + r * 0.7 + offset, v + r * 0.7 + offset, label, fontsize=fontsize, color="#1565c0",
                ha="left", va="bottom", clip_on=True)
    ax.plot([0], [0], marker="+", ms=12, mew=1.2, color="#c62828", clip_on=True)
    ax.set_aspect("equal")
    ax.axis("off")


def _hole_sheets(pdf, spec, face, rev):
    """The face drawn to fit, and its table of hole centres; the table runs on to more sheets if it is long."""
    u0, u1, v0, v1 = face_extent(face)
    size = max(u1 - u0, v1 - v0)
    for k in range(0, len(face.rows), ROWS_PER_SHEET):
        rows = face.rows[k:k + ROWS_PER_SHEET]
        fig = plt.figure(figsize=A3)
        ax = fig.add_axes([0.04, 0.22, 0.50, 0.68])
        _draw_face(ax, face, size * 0.006, 6.5, size * 0.003)
        ax.set_xlim(u0 - size * 0.03, u1 + size * 0.03)
        ax.set_ylim(v0 - size * 0.03, v1 + size * 0.03)
        fig.text(0.04, 0.95, f"{spec.name} - hole centres - {face.title}", fontsize=11, weight="bold")
        fig.text(0.04, 0.925, f"From the red +: {face.origin}. x to the right, y up, as you look at this face. "
                              "Position tolerance +/-0.2.", fontsize=8)
        tx = fig.add_axes([0.56, 0.20, 0.42, 0.74])
        tx.axis("off")
        tab = tx.table(cellText=[[a, f"{u:.2f}", f"{v:.2f}", f"{d:g}", w] for a, u, v, d, w in rows],
                       colLabels=["hole", "x", "y", "dia", "what"], loc="upper left", cellLoc="left",
                       colWidths=[0.08, 0.11, 0.11, 0.08, 0.62])
        tab.auto_set_font_size(False)
        tab.set_fontsize(6.5)
        tab.scale(1, 1.05)
        _title_block(fig, spec, rev)
        pdf.savefig(fig)
        plt.close(fig)


def tiles(face, margin: float = 5.0) -> list:
    """(column, row, u0, v0) of the A4 sheets that cover a face at 1:1, left to right, then up."""
    u0, u1, v0, v1 = face_extent(face)
    u0, u1, v0, v1 = u0 - margin, u1 + margin, v0 - margin, v1 + margin
    nc = math.ceil((u1 - u0) / TILE[0] - 1e-9)
    nr = math.ceil((v1 - v0) / TILE[1] - 1e-9)
    return [(c, r, u0 + c * TILE[0], v0 + r * TILE[1]) for r in range(nr) for c in range(nc)]


def template(spec, face, out: Path) -> Path:
    """One drilled face at 1:1 on A4 sheets: the frames butt together; a 50 mm bar proves the print scale."""
    sheets = tiles(face)
    out.parent.mkdir(parents=True, exist_ok=True)
    left, bottom = (A4[0] - TILE[0]) / 2, (A4[1] - TILE[1]) / 2 + 8.0
    with PdfPages(out) as pdf:
        for c, r, u, v in sheets:
            fig = plt.figure(figsize=(A4[0] / 25.4, A4[1] / 25.4))
            ax = fig.add_axes([left / A4[0], bottom / A4[1], TILE[0] / A4[0], TILE[1] / A4[1]])
            _draw_face(ax, face, 3.0, 7, 1.0)
            ax.set_aspect("auto")                 # the axes box is already TILE mm, so 1 unit = 1 mm
            ax.set_xlim(u, u + TILE[0])
            ax.set_ylim(v, v + TILE[1])
            fig.add_artist(plt.Rectangle((left / A4[0], bottom / A4[1]), TILE[0] / A4[0], TILE[1] / A4[1], fill=False,
                                         lw=0.3, ls=(0, (4, 4)), transform=fig.transFigure))
            fig.text(left / A4[0], (A4[1] - 9) / A4[1],
                     f"{spec.name} - {face.title}\nsheet {chr(65 + r)}{c + 1} of {len(sheets)} "
                     "(letter = row from the bottom, number = column from the left)", fontsize=7, va="center")
            # scale bar
            y = 10.0 / A4[1]
            fig.add_artist(plt.Line2D([left / A4[0], (left + 50) / A4[0]], [y, y], color="black", lw=1.0))
            for x in (left, left + 50):
                fig.add_artist(plt.Line2D([x / A4[0]] * 2, [8.0 / A4[1], 12.0 / A4[1]], color="black", lw=1.0))
            fig.text((left + 55) / A4[0], y, "50 mm. Print at 100 % / actual size; measure this bar before you drill.\n"
                     "Cut on the dashed frame, butt the sheets, check against the hole table.", fontsize=7, va="center")
            pdf.savefig(fig)
            plt.close(fig)
    return out


def templates(spec, folder: Path) -> list:
    """Every drilled face of one part as a 1:1 PDF in folder: <part>.pdf, or <part>_2.pdf ... for more faces."""
    faces = spec.holes() if spec.holes else []
    return [template(spec, f, folder / f"{spec.name}{'' if k == 0 else f'_{k + 1}'}.pdf") for k, f in enumerate(faces)]
