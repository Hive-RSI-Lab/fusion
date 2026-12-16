"""Sweeps grouped by position into an axial profile (DESIGN section 6).

A run log is JSON lines. The first line is {"kind":"meta", ...} (gas,
pressure_pa, current_ma, anything else the run wants to keep). Each sweep is
{"kind":"sweep", "z_mm", "magnets":"on"|"off", "t", "v":[...], "i_a":[...]}
with the n-run average already taken by the board.
"""

import json
import math

from . import field
from . import langmuir as lm


def write_log(path, meta, sweeps):
    with open(path, "w") as f:
        f.write(json.dumps(dict(meta, kind="meta")) + "\n")
        for s in sweeps:
            f.write(json.dumps(dict(s, kind="sweep")) + "\n")


class LogWriter:
    """Append as the scan goes, so a stopped run keeps what it measured."""

    def __init__(self, path, meta):
        self.f = open(path, "w")
        self.f.write(json.dumps(dict(meta, kind="meta")) + "\n")
        self.f.flush()

    def sweep(self, rec):
        self.f.write(json.dumps(dict(rec, kind="sweep")) + "\n")
        self.f.flush()

    def event(self, rec):
        self.f.write(json.dumps(dict(rec, kind="event")) + "\n")
        self.f.flush()

    def close(self):
        self.f.close()


def read_log(path):
    meta, sweeps = {}, []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            kind = o.get("kind")
            if kind == "meta":
                meta.update(o)
            elif kind == "sweep":
                sweeps.append(o)
    return meta, sweeps


def _mean_sd(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None, None
    m = sum(xs) / len(xs)
    if len(xs) < 2:
        return m, None
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def _err(fit_errs, sd):
    """The larger of the fit's own error (averaged) and the scatter."""
    e = [x for x in fit_errs if x is not None]
    own = sum(e) / len(e) if e else None
    if own is None:
        return sd
    if sd is None:
        return own
    return max(own, sd)


def _interp_usable(rows, z):
    """Te at z from the usable rows on either side (nearest if only one side)."""
    pts = sorted((r["z_mm"], r["te_ev"]) for r in rows if r["te_ev"] is not None)
    if not pts:
        return None
    lo = [p for p in pts if p[0] <= z]
    hi = [p for p in pts if p[0] >= z]
    if lo and hi:
        (z0, t0), (z1, t1) = lo[-1], hi[0]
        return t0 if z1 == z0 else t0 + (t1 - t0) * (z - z0) / (z1 - z0)
    return (lo or hi)[-1 if lo else 0][1]


def analyse_sweeps(sweeps, gas="ar"):
    """One fit per sweep, with the field at its position. Failed fits are kept
    with an 'error' string so the report can say why a position is empty."""
    out = []
    for s in sweeps:
        z = float(s["z_mm"])
        mag = s.get("magnets", "on")
        b = field.b_mt(z) if mag == "on" else 0.0
        row = {"z_mm": z, "magnets": mag, "b_mt": b,
               "t": s.get("t")}
        # With the magnets off the field is ~0, so nothing is cut.
        b_eff = b if row["magnets"] == "on" else None
        try:
            f = lm.analyse(s["v"], s["i_a"], gas, b_mt=b_eff)
        except lm.FitError as e:
            row["error"] = str(e)
            row["fit"] = None
            out.append(row)
            continue
        row["fit"] = f
        te = f.te_ev
        row["ratio"] = (field.gyro_radius_mm(te, b) / field.PROBE_R_MM
                        if te and row["magnets"] == "on" else None)
        out.append(row)
    return out


def build_profile(sweeps, gas="ar"):
    """{'on': [rows], 'off': [rows]}, each row one position with the mean over
    its sweeps: z_mm, b_mt, ratio, te_ev(+err; None where the field cuts it),
    n_m3(+err), vf, vp, flags, count."""
    rows = analyse_sweeps(sweeps, gas)
    result = {}
    for mag in ("on", "off"):
        by_z = {}
        for r in rows:
            if r["magnets"] == mag:
                by_z.setdefault(round(r["z_mm"], 1), []).append(r)
        series = []
        for z in sorted(by_z):
            grp = by_z[z]
            good = [g for g in grp if g["fit"] is not None]
            row = {"z_mm": z, "b_mt": grp[0]["b_mt"], "count": len(grp),
                   "flags": [], "te_ev": None, "te_err": None, "n_m3": None,
                   "n_err": None, "vf": None, "vp": None, "vf_err": None,
                   "vp_err": None, "ratio": None, "n_e_m3": None}
            if not good:
                row["flags"].append("fit_failed")
                row["error"] = grp[0].get("error")
                series.append(row)
                continue
            fits = [g["fit"] for g in good]
            usable = [f for f in fits if "magnetised" not in f.flags and f.te_ev]
            te, te_sd = _mean_sd([f.te_ev for f in usable])
            if te is not None:
                row["te_ev"] = te
                row["te_err"] = _err([f.te_err_ev for f in usable], te_sd)
            elif any(f.te_ev for f in fits):
                row["flags"].append("te_cut")
            row["vf"], sd = _mean_sd([f.vf for f in fits])
            row["vf_err"] = sd
            row["vp"], sd = _mean_sd([f.vp for f in fits])
            row["vp_err"] = sd
            ratios = [g["ratio"] for g in good if g["ratio"] is not None]
            row["ratio"] = sum(ratios) / len(ratios) if ratios else None
            row["iis_a"], _ = _mean_sd([f.i_is_a for f in fits])
            row["n_e_m3"], _ = _mean_sd([f.n_e_m3 for f in usable])
            for f in fits:
                for fl in f.flags:
                    if fl not in row["flags"] and fl != "te_assumed":
                        row["flags"].append(fl)
            row["_fits"] = fits
            series.append(row)
        # n needs Te: where the field cuts Te, use Te from the usable positions
        for row in series:
            fits = row.pop("_fits", None)
            if not fits:
                continue
            te_n = row["te_ev"]
            if te_n is None:
                te_n = _interp_usable(series, row["z_mm"])
                if te_n is not None:
                    row["flags"].append("te_assumed")
            if te_n is None:
                te_n = _mean_sd([f.te_ev for f in fits])[0]
            if te_n is None or row["iis_a"] is None:
                continue
            mass = lm.ion_mass_kg(gas)
            ns = [f.i_is_a / (0.61 * lm.E * lm.TIP_AREA_M2 * math.sqrt(te_n * lm.E / mass))
                  for f in fits]
            n, sd = _mean_sd(ns)
            row["n_m3"] = n
            own = None
            if row["te_ev"] is not None and row["te_err"] is not None and row["te_ev"] > 0:
                own = n * 0.5 * row["te_err"] / row["te_ev"]
            row["n_err"] = max([x for x in (own, sd) if x is not None], default=None)
        result[mag] = series
    return result


def compare(profile):
    """Magnets-on over magnets-off at the positions both have: rows of
    (z, n_on/n_off, te_on, te_off)."""
    off = {r["z_mm"]: r for r in profile.get("off", [])}
    rows = []
    for r in profile.get("on", []):
        o = off.get(r["z_mm"])
        if not o:
            continue
        ratio = r["n_m3"] / o["n_m3"] if r["n_m3"] and o["n_m3"] else None
        rows.append((r["z_mm"], ratio, r["te_ev"], o["te_ev"]))
    return rows


def _fmt(x, f="%.3g", dash="-"):
    return dash if x is None else f % x


def format_table(series, title=""):
    lines = []
    if title:
        lines.append(title)
    lines.append("  z_mm   B_mT  rce/rp   Te_eV    +-     n_m3       +-       Vf_V    Vp_V  flags")
    for r in series:
        lines.append("%6.0f %6.1f %7s %7s %5s %10s %9s %7s %7s  %s" % (
            r["z_mm"], r["b_mt"], _fmt(r["ratio"], "%.2f"), _fmt(r["te_ev"], "%.2f"),
            _fmt(r["te_err"], "%.2f"), _fmt(r["n_m3"], "%.3g"), _fmt(r["n_err"], "%.2g"),
            _fmt(r["vf"], "%.1f"), _fmt(r["vp"], "%.1f"), ",".join(r["flags"])))
    return "\n".join(lines)
