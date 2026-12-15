"""Response to review (REVIEW.md issues 1 and 2) for the CT compression model.

A  PCS corner: how Q_sci depends on beta_flux when flux loss is free (m=0) and when
   it costs confinement (chi -> chi*phi^-m, m=1,2), and at LM26's PCS-compression chi=5.
B  Grid ceilings (track grid, p=2.1, beta_flux in {0, 0.3, 0.53}) for every law with
   the flux-loss penalty m = 0, 1, 2 and f_ohm = 0, 1.
C  Constant-chi threshold: largest constant chi (beta_flux 0.53, m=0) that still gives
   Q_eng = 1 at driver eta 0.5 and 0.7, maximised over the 1 GJ slice of the grid.
D  Liner energy past the 1 GJ grid edge (1-30 GJ, a0 up to 4 m) for every law,
   f_ohm 0/1, m 0/1: does the 'killed at measured transport' verdict depend on the edge?

All numbers [N]. Uses compress() from ct_compress.py (m=0 reproduces the original model).
"""
import math
import numpy as np
from common import q_eng, save
from ct_compress import compress, GRID, LAWS

F_REB = 2.0
ETAS = (0.3, 0.5, 0.7)


def qe(EL, Qs, eta):
    return float(q_eng(EL / eta, EL, Qs * EL, 0.8))


def mesh(grid, keys):
    m = np.meshgrid(*[np.array(grid[k]) for k in keys], indexing="ij")
    return {k: x.ravel() for k, x in zip(keys, m)}


def best_of(r, flat, keys):
    Q = np.where(r["reached"], F_REB * r["Q_sci_in"], 0.0)
    EL = r["E_L"]
    out = {}
    for eta in ETAS:
        qq = np.array([qe(a, b, eta) for a, b in zip(EL, Q)])
        j = int(np.argmax(qq))
        out[f"Q_eng_eta{eta}"] = float(qq[j])
        if eta == 0.7:
            out["at_eta0.7"] = {k: float(flat[k][j]) for k in keys}
            out["at_eta0.7"].update(Q_sci=float(Q[j]), C_stag=float(r["C_stag"][j]),
                                    T_stag_keV=float(r["T_stag_eV"][j] / 1e3), B_stag_T=float(r["B_stag"][j]))
    out["Q_sci_max"] = float(Q.max())
    return out


def part_A():
    c = dict(E_L=1e9, a0=1.0, n0=3e20, T0_eV=300.0, beta0=0.4, v0=300.0)  # PCS best point (ct_compress.json)
    rows = []
    cases = [(0.52, bf, 0) for bf in (0.0, 0.3, 0.4, 0.53, 0.7, 0.9)]
    cases += [(0.52, 0.53, 1), (0.52, 0.53, 2), (5.0, 0.53, 0), (4.0, 0.53, 0)]
    for chi, bf, m in cases:
        r = compress(c["E_L"], c["a0"], c["n0"], c["T0_eV"], c["beta0"], c["v0"], f"const_{chi}",
                     beta_flux=bf, chi_flux_pen=m)
        Qs = F_REB * float(r["Q_sci_in"][0])
        rows.append(dict(chi=chi, beta_flux=bf, flux_pen_m=m, C_stag=float(r["C_stag"][0]), Q_sci=Qs,
                         T_stag_keV=float(r["T_stag_eV"][0] / 1e3), B_stag_T=float(r["B_stag"][0]),
                         **{f"Q_eng_eta{e}": qe(c["E_L"], Qs, e) for e in ETAS}))
    return dict(corner=c, rows=rows)


def part_B():
    g = dict(GRID); g["beta_flux"] = [0.0, 0.3, 0.53]
    keys = list(g)
    f = mesh(g, keys)
    out = {}
    for law in LAWS:
        for m in (0, 1, 2):
            for fo in (0.0, 1.0):
                r = compress(f["E_L"], f["a0"], f["n0"], f["T0_eV"], f["beta0"], f["v0"], law,
                             beta_flux=f["beta_flux"], f_ohm=fo, chi_flux_pen=m)
                out[f"{law}_m{m}_fohm{int(fo)}"] = best_of(r, f, keys)
    return out


def part_C():
    g = dict(GRID); g["E_L"] = [1e9]; g["beta_flux"] = [0.53]
    keys = list(g)
    f = mesh(g, keys)

    def maxq(chi, fo):
        r = compress(f["E_L"], f["a0"], f["n0"], f["T0_eV"], f["beta0"], f["v0"], f"const_{chi:.6f}",
                     beta_flux=0.53, f_ohm=fo)
        Q = np.where(r["reached"], F_REB * r["Q_sci_in"], 0.0)
        return {e: max(qe(1e9, q, e) for q in Q) for e in ETAS}, float(Q.max())

    chis = (0.2, 0.3, 0.4, 0.52, 0.6, 0.65, 0.7, 0.75, 0.8, 0.9, 1.0, 1.5, 2.0)
    scan, thr = [], {}
    for fo in (0.0, 1.0):
        res = {c: maxq(c, fo) for c in chis}
        for c in chis:
            scan.append(dict(chi=c, f_ohm=fo, Q_sci_max=res[c][1],
                             **{f"Q_eng_max_eta{e}": res[c][0][e] for e in ETAS}))
        for eta in (0.5, 0.7):
            ok = [c for c in chis if res[c][0][eta] >= 1]
            if not ok:
                thr[f"eta{eta}_fohm{int(fo)}"] = None
                continue
            lo = max(ok)
            above = [c for c in chis if c > lo]
            if not above:
                thr[f"eta{eta}_fohm{int(fo)}"] = lo
                continue
            hi = min(above)
            for _ in range(6):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if maxq(mid, fo)[0][eta] >= 1 else (lo, mid)
            thr[f"eta{eta}_fohm{int(fo)}"] = lo
    return dict(scan=scan, chi_threshold_Qeng1=thr,
                note=("beta_flux 0.53, m=0 (flux loss free), E_L 1 GJ, rest of track grid. Q_sci is not monotone in chi: "
                      "below about 0.5 m^2/s the better-confined plasma stays hotter, stagnates earlier and the grid "
                      "(n0, T0, beta0 at their edges) cannot move to the cooler/denser start that would use it. "
                      "Threshold = largest chi with Q_eng >= 1, refined by bisection above the last passing scan value."))


def part_D():
    g = dict(GRID); g["E_L"] = [1e9, 3e9, 1e10, 3e10]; g["a0"] = [1.0, 1.5, 2.0, 3.0, 4.0]
    g["beta_flux"] = [0.0, 0.53]
    keys = list(g)
    f = mesh(g, keys)
    out = {}
    for law in LAWS:
        for m in (0, 1):
            for fo in (0.0, 1.0):
                r = compress(f["E_L"], f["a0"], f["n0"], f["T0_eV"], f["beta0"], f["v0"], law,
                             beta_flux=f["beta_flux"], f_ohm=fo, chi_flux_pen=m, du=0.004)
                for EL in g["E_L"]:
                    sel = f["E_L"] == EL
                    sub = {k: v[sel] for k, v in r.items() if isinstance(v, np.ndarray) and v.shape == sel.shape}
                    b = best_of(sub, {k: v[sel] for k, v in f.items()}, keys)
                    b["E_fus_per_shot_GJ_at_eta0.7"] = b["at_eta0.7"]["Q_sci"] * EL / 1e9
                    b["E_fus_per_shot_t_TNT_at_eta0.7"] = b["at_eta0.7"]["Q_sci"] * EL / 4.184e9
                    out[f"{law}_m{m}_fohm{int(fo)}_EL{EL:.0e}"] = b
    return dict(grid=g, rows=out, note="du=0.004 (reviewer used the same); a0 4 m and E_L 30 GJ are new grid edges")


def main():
    A = part_A()
    for x in A["rows"]:
        print("A", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()})
    B = part_B()
    for k, v in B.items():
        print("B", k, round(v["Q_sci_max"], 4), [round(v[f"Q_eng_eta{e}"], 3) for e in ETAS])
    C = part_C()
    for x in C["scan"]:
        print("C", {k: round(v, 3) for k, v in x.items()})
    print("C threshold", C["chi_threshold_Qeng1"])
    D = part_D()
    for k, v in D["rows"].items():
        print("D", k, round(v["Q_sci_max"], 3), [round(v[f"Q_eng_eta{e}"], 3) for e in ETAS], v["at_eta0.7"]["a0"],
              round(v["E_fus_per_shot_GJ_at_eta0.7"], 2))
    save("ct_review.json", dict(A_PCS_corner=A, B_grid_ceilings_flux_penalty=B, C_chi_threshold=C,
                                D_beyond_1GJ=D))


if __name__ == "__main__":
    main()
