"""Figures for the neutronics write-up.

  python plots.py geometry RUNDIR OUT.png      radial build (R-Z half section)
  python plots.py maps RUNDIR OUTPREFIX        heating and fast-flux maps
  python plots.py scan OUTPREFIX               scan curves from runs/scan

RUNDIR is a run_case.py output folder (info.json, results.json, analog/).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.colors import LogNorm
import numpy as np

HERE = Path(__file__).resolve().parent
EV_J = 1.602176634e-19
HTS_LIMIT = 3e18

# categorical slots in fixed order (reference palette, light mode)
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2 = "#191919", "#666666"
MAT_COLOUR = {
    "tungsten": "#191919", "inconel718": "#9c9c9c", "flibe": "#84b9f3",
    "beryllium": "#00b894", "shield": "#f2a600", "coil": "#6a4ce2", "void": "#ffffff",
}

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6, "lines.linewidth": 2, "lines.markersize": 6,
})


def _load(rundir):
    rundir = Path(rundir)
    info = json.loads((rundir / "info.json").read_text())
    res = json.loads((rundir / "results.json").read_text())
    return rundir, info, res


def geometry(rundir, out):
    _, info, res = _load(rundir)
    fig, ax = plt.subplots(figsize=(6.6, 6.4))
    curves = info["curves"]
    seen = set()
    for k in range(len(curves) - 1, 0, -1):
        L = info["layers"][k - 1]
        R, Z = curves[k]
        col = MAT_COLOUR.get(L["material"], "#cccccc")
        lab = L["material"] if L["material"] not in seen and L["material"] != "void" else None
        seen.add(L["material"])
        ax.fill(R, Z, color=col, lw=0, label=lab)
        Ri, Zi = curves[k - 1]
        ax.fill(Ri, Zi, color="white", lw=0)
    R, Z = info["plasma"]
    ax.fill(R, Z, color="#fde0d0", lw=0, label="plasma")
    d = info["design"]
    ax.axvline(d["R0"], color=INK2, lw=0.8, ls=":")
    ax.set_xlim(0, None)
    ax.set_aspect("equal")
    ax.set_xlabel("R (cm)")
    ax.set_ylabel("Z (cm)")
    ax.set_title(f"{res.get('case', '')}: R0 {d['R0']:g} cm, a {d['a']:g} cm, "
                 f"kappa {d['kappa']:g}, shield {d['shield_kind']}", color=INK, fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=7, frameon=False)
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print("wrote", out)


def _mesh_map(sp, name, info, S, efilter_low=None):
    df = sp.get_tally(name=name).get_pandas_dataframe()
    if efilter_low is not None:
        df = df[df["energy low [eV]"] >= efilter_low]
    mcol = [c for c in df.columns if isinstance(c, tuple) and c[1] in ("r", "z")]
    rcol = [c for c in mcol if c[1] == "r"][0]
    zcol = [c for c in mcol if c[1] == "z"][0]
    r = np.asarray(info["mesh"]["r_grid"])
    z = np.asarray(info["mesh"]["z_grid"])
    nr, nz = len(r) - 1, len(z) - 1
    vol = np.pi * (r[1:] ** 2 - r[:-1] ** 2)[:, None] * np.diff(z)[None, :]
    arr = np.zeros((nr, nz))
    arr[df[rcol].values - 1, df[zcol].values - 1] = df["mean"].values
    return r, z, arr / vol * S


def maps(rundir, prefix):
    import openmc
    rundir, info, res = _load(rundir)
    sp_path = sorted((rundir / "analog").glob("statepoint.*.h5"))[-1]
    S = res["neutron_rate_per_s"] if "neutron_rate_per_s" in res else None
    if S is None:
        sys.path.insert(0, str(HERE))
        import tokamak as tk
        S = tk.neutron_rate(info["design"]["p_fusion_mw"])
    with openmc.StatePoint(str(sp_path)) as sp:
        r, z, heat = _mesh_map(sp, "mesh_heating", info, S)
        _, _, flux = _mesh_map(sp, "mesh_fast_flux", info, S, efilter_low=0.1e6)
    heat = heat * EV_J  # W/cm3
    # Voxels wholly inside the first-wall curve hold no material, yet the mesh
    # heating tally puts a few 1e-5 of total heating in one or two of them,
    # within 0.5 cm of the outboard wall. The cell tallies are not affected;
    # the cause is not pinned down (see neutronics.md). Blank them so the map
    # is not misread.
    from matplotlib.path import Path as MPath
    fw = MPath(np.column_stack(info["curves"][0]))
    rc, zc = 0.5 * (r[1:] + r[:-1]), 0.5 * (z[1:] + z[:-1])
    RR, ZZ = np.meshgrid(rc, zc, indexing="ij")
    HR, HZ = np.meshgrid(0.5 * np.diff(r), 0.5 * np.diff(z), indexing="ij")
    inside = np.ones_like(RR, dtype=bool)
    for sr in (-1, 1):
        for sz in (-1, 1):
            corner = np.column_stack([(RR + sr * HR).ravel(), (ZZ + sz * HZ).ravel()])
            inside &= fw.contains_points(corner).reshape(RR.shape)
    heat = np.where(inside, 0.0, heat)
    for arr, cmap, lab, fn, lo in (
            (heat, "Oranges", "nuclear heating (W/cm³)", "heating", 1e-4),
            (flux, "Blues", "fast flux E > 0.1 MeV (n/cm²/s)", "fast_flux", 1e9)):
        fig, ax = plt.subplots(figsize=(5.2, 6.4))
        a = np.where(arr > lo, arr, np.nan)
        pm = ax.pcolormesh(r, z, a.T, cmap=cmap, norm=LogNorm(vmin=lo, vmax=np.nanmax(a)))
        for R, Z in info["curves"]:
            ax.plot(np.r_[R, R[0]], np.r_[Z, Z[0]], color=INK2, lw=0.4)
        ax.set_aspect("equal")
        ax.set_xlim(0, r[-1])
        ax.set_xlabel("R (cm)")
        ax.set_ylabel("Z (cm)")
        ax.grid(False)
        fig.colorbar(pm, ax=ax, label=lab, shrink=0.8)
        ax.set_title(f"{res.get('case', '')}: {lab.split(' (')[0]}\n"
                     f"{info['design']['p_fusion_mw']:g} MW fusion, analog run",
                     color=INK, fontsize=9)
        fig.tight_layout()
        out = f"{prefix}_{fn}.png"
        fig.savefig(out, dpi=150)
        plt.close(fig)
        print("wrote", out)


def _rows():
    with open(HERE / "runs" / "scan" / "summary.csv") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
    return {r["name"]: r for r in rows}


def _case(name):
    p = HERE / "runs" / "scan" / name / "case.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _tbr_guides(ax):
    """Dashed: TBR 1 (break-even). Dotted red: the 1.1 target in goals.md."""
    ax.axhline(1.0, color=INK2, lw=0.8, ls="--")
    ax.axhline(1.1, color="#dc3c3d", lw=0.8, ls=":")


def scan(prefix):
    rows = _rows()
    base = rows.get("base")
    fig, axs = plt.subplots(2, 3, figsize=(13, 7))

    # (a) TBR vs Li-6
    ax = axs[0, 0]
    pts = [(r_["name"], _case(n).get("li6_pct")) for n, r_ in rows.items()
           if r_["group"] in ("li6", "base")]
    pts = sorted((e, rows[n]) for n, e in pts if e is not None)
    if pts:
        ax.errorbar([p[0] for p in pts], [p[1]["TBR"] for p in pts],
                    yerr=[p[1]["TBR_err"] for p in pts], color=C[0], marker="o")
    _tbr_guides(ax)
    ax.set_xlabel("Li-6 in lithium (at. %)")
    ax.set_ylabel("TBR")
    ax.set_title("(a) TBR against enrichment", color=INK, fontsize=9, loc="left")

    # (b) TBR vs tank thickness
    ax = axs[0, 1]
    for grp, key, default, col, lab in (("blanket_out", "blanket_out", 116.32, C[0], "outboard tank"),
                                        ("blanket_in", "blanket_in", 18.87, C[1], "inboard tank")):
        pts = []
        for n, r_ in rows.items():
            if r_["group"] == grp:
                pts.append((_case(n).get("layers_kw", {}).get(key), r_))
        if base:
            pts.append((default, base))
        pts = sorted(p for p in pts if p[0] is not None)
        if pts:
            ax.errorbar([p[0] for p in pts], [p[1]["TBR"] for p in pts],
                        yerr=[p[1]["TBR_err"] for p in pts], color=col, marker="o", label=lab)
    _tbr_guides(ax)
    ax.set_xlabel("FLiBe tank thickness (cm)")
    ax.set_ylabel("TBR")
    ax.legend(frameon=False)
    ax.set_title("(b) TBR against tank thickness", color=INK, fontsize=9, loc="left")

    # (c) TBR vs Be multiplier thickness
    ax = axs[0, 2]
    pts = [(_case(n)["layers_kw"]["multiplier_cm"], r_) for n, r_ in rows.items()
           if r_["group"] == "multiplier"]
    if base:
        pts.append((1.0, base))
    pts = sorted(pts, key=lambda p: p[0])
    if pts:
        ax.errorbar([p[0] for p in pts], [p[1]["TBR"] for p in pts],
                    yerr=[p[1]["TBR_err"] for p in pts], color=C[0], marker="o",
                    label="TiH2 shield")
    if "design_be3_wcb4c" in rows:
        r_ = rows["design_be3_wcb4c"]
        ax.errorbar([3.0], [r_["TBR"]], yerr=[r_["TBR_err"]], color=C[1], marker="s",
                    ls="none", ms=8, label="design point (WC+B4C shield)")
    _tbr_guides(ax)
    ax.set_xlabel("Be multiplier thickness (cm)")
    ax.set_ylabel("TBR")
    ax.legend(frameon=False, loc="best", fontsize=8)
    ax.set_title("(c) TBR against Be multiplier", color=INK, fontsize=9, loc="left")

    # (d) 10-FPY coil fluence vs shield thickness
    ax = axs[1, 0]
    for k, col, lab in (("tih2", C[0], "TiH2"), ("wc_b4c", C[1], "WC + 20 vol% B4C")):
        pts = []
        for n, r_ in rows.items():
            if r_["group"] == "shield_in" and _case(n).get("shield_kind") == k:
                pts.append((_case(n)["layers_kw"]["shield_in"], r_))
        if k == "tih2" and base:
            pts.append((51.0, base))
        if k == "wc_b4c" and "shield_wc_b4c" in rows:
            pts.append((51.0, rows["shield_wc_b4c"]))
        pts = sorted(pts, key=lambda p: p[0])
        if pts:
            y = np.array([p[1]["coil_fluence_10FPY"] for p in pts])
            e = y * np.array([p[1]["coil_rel_err"] or 0 for p in pts])
            ax.errorbar([p[0] for p in pts], y, yerr=e, color=col, marker="o", label=lab)
    ax.axhline(HTS_LIMIT, color="#dc3c3d", lw=1, ls="--")
    ax.text(0.98, HTS_LIMIT, "HTS limit 3e18 n/cm²  ", color=INK2, fontsize=7,
            ha="right", va="bottom", transform=ax.get_yaxis_transform())
    ax.set_yscale("log")
    ax.set_xlabel("inboard shield thickness (cm)")
    ax.set_ylabel("coil fast fluence, 10 FPY (n/cm², E > 0.1 MeV)")
    ax.legend(frameon=False, loc="lower left")
    ax.set_title("(d) coil fluence against shield thickness", color=INK, fontsize=9, loc="left")

    # (e) shield material at 51 cm (dots on a log axis; bars would need a zero)
    ax = axs[1, 1]
    names = [("base", "TiH2")] + [(f"shield_{k}", lab) for k, lab in (
        ("zrh2", "ZrH2"), ("wc", "WC"), ("b4c", "B4C"), ("wc_b4c", "WC + B4C"),
        ("wc_water", "WC + water"))]
    names = [(n, lab) for n, lab in names if n in rows]
    if names:
        y = np.arange(len(names))[::-1]
        x = np.array([rows[n]["coil_fluence_10FPY"] for n, _ in names])
        e = x * np.array([rows[n]["coil_rel_err"] or 0 for n, _ in names])
        ax.errorbar(x, y, xerr=e, color=C[0], marker="o", ls="none")
        ax.set_yticks(y, [lab for _, lab in names])
    ax.axvline(HTS_LIMIT, color="#dc3c3d", lw=1, ls="--")
    ax.set_xscale("log")
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xticks([3e18, 1e19, 3e19], ["3e18", "1e19", "3e19"])
    ax.set_xlabel("coil fast fluence, 10 FPY (n/cm²); red: HTS limit")
    ax.set_title("(e) shield material, 51 cm inboard", color=INK, fontsize=9, loc="left")
    ax.grid(axis="y", visible=False)

    # (f) machine size and shape: TBR and coil lifetime side by side as dots
    ax = axs[1, 2]
    names = [(n, lab) for n, lab in (
        ("size_R280", "R0 2.8 m"), ("base", "base R0 3.3 m"), ("size_R400", "R0 4.0 m"),
        ("kappa_1.6", "κ 1.6"), ("kappa_2", "κ 2.0"), ("design_be3_wcb4c", "design point"),
        ("design_be3_wcb4c_60", "design, 60 cm shield"))
        if n in rows]
    if names:
        y = np.arange(len(names))[::-1]
        ax.errorbar([rows[n]["TBR"] for n, _ in names], y,
                    xerr=[rows[n]["TBR_err"] for n, _ in names], color=C[0], marker="o",
                    ls="none")
        ax.set_yticks(y, [lab for _, lab in names])
        for yi, (n, _) in zip(y, names):
            life = rows[n].get("coil_life_FPY")
            if life:
                ax.annotate(f"{life:.1f} FPY", (rows[n]["TBR"], yi), xytext=(8, 4),
                            textcoords="offset points", fontsize=7, color=INK2)
    ax.axvline(1.0, color=INK2, lw=0.8, ls="--")
    ax.axvline(1.1, color="#dc3c3d", lw=0.8, ls=":")
    ax.set_xlabel("TBR (label: coil life to 3e18 n/cm²)")
    ax.set_title("(f) size, shape and the design point", color=INK, fontsize=9, loc="left")
    ax.grid(axis="y", visible=False)

    fig.tight_layout()
    out = f"{prefix}.png"
    fig.savefig(out, dpi=150)
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "geometry":
        geometry(sys.argv[2], sys.argv[3])
    elif cmd == "maps":
        maps(sys.argv[2], sys.argv[3])
    elif cmd == "scan":
        scan(sys.argv[2])
    else:
        sys.exit(__doc__)
