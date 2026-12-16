"""Deep simulation of W1 (THz-mirror first wall): validations, R_w scan, unmodified vs mirror wall on one
model, ledger.  Run from repo root:
    .envs/process/bin/python research/invent/w1-thz-mirror-wall/deep/run_deep.py [--quick]
Writes deep/results.json and deep/_cache/mesh.npz (wall-load maps, 200 x 100 cells).
"""
from __future__ import annotations

import json
import math
import os
import resource
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import ectable  # noqa: E402
import raytrace as rt  # noqa: E402
import model as m  # noqa: E402

QUICK = "--quick" in sys.argv
SCALE = 0.1 if QUICK else 1.0

E, ME, EPS0, CL = rt.E, rt.ME, rt.EPS0, rt.CL
R0, A, KA = m.R0, m.A, m.KAPPA
GAP = 0.15                                  # plasma-wall gap [invented, ARC SOL ~ 0.1-0.2 m]
AW, BW = A + GAP, KA * A + GAP
GEO = np.array([R0, A, KA, AW, BW, 0.03, 0.003])
TH_GRID, CDF, S_WALL = rt.wall_area_cdf(R0, AW, BW)
A_PL = 2 * math.pi * R0 * rt.ellipse_perimeter(A, KA * A)
V_PL = 2 * math.pi * R0 * math.pi * A * A * KA
WC0 = E * m.B0 / ME
Y_LO, Y_HI = 0.7, 29.0                      # omega / omega_ce(R0): harmonics 1..29 (table covers 0.4..40 locally)
PL_ARC = np.array([m.B0, m.NE0, m.T0, m.AN, m.AT, 0, 0, 0])
TAB = ectable.get_table()
C, TG = rt.table_grid(TAB)
NOREG = np.zeros((0, 6))
NMESH_PHI, NMESH_TH = 200, 100
MU0 = 4e-7 * math.pi
RHO_W900 = 2.05e-7      # W at 900 K, CRC Handbook resistivity table (20.5 uOhm cm) [measured]


def wall_vec(kind=1, Rg=0.0, rho=RHO_W900, sigma=0.0, D=-1.0, scramble=0, f_gap=0.0, alb_gap=0.0, hammer=1,
             D_struct=0.0):
    return np.array([kind, Rg, rho, sigma, D, scramble, f_gap, alb_gap, hammer, D_struct], dtype=float)


def div_vec(n=1e21, T=3.0, L=0.5, N=6, f_geom=0.5, R_ch=-1.0):
    return np.array([n, T, L, N, f_geom, R_ch], dtype=float)


def sim(pl, wall, div=None, regs=NOREG, n=100000, seed=7, y=(Y_LO, Y_HI), mesh=False, geo=GEO):
    if div is None:
        div = div_vec()
    n = max(int(n * SCALE), 2000)
    rng = np.random.default_rng(seed)
    seeds = rng.integers(1, 2 ** 62, n).astype(np.uint64)
    y0 = y[0] + (y[1] - y[0]) * (np.arange(n) + rng.random(n)) / n     # stratified in frequency
    t = time.time()
    est, ph, th, rg, fx, nb = rt.run_backward(seeds, y0, geo, pl, wall, div, regs, C, TG, CDF, TH_GRID)
    dt = time.time() - t
    dom = (y[1] - y[0]) * WC0
    k = S_WALL * math.pi * dom / 1e6       # MW per unit mean estimator
    out = dict(P=k * est.mean(), err=k * est.std() / math.sqrt(n), n=n, t=dt, bounces=float(nb.mean()),
               Xfrac=float(np.sum(est * fx) / max(est.sum(), 1e-300)))
    out["by_region"] = [float(k * est[rg == j].sum() / n) for j in range(regs.shape[0] + 2)]
    hs, _ = np.histogram(y0, bins=np.arange(0.5, 30.5, 1.0), weights=est)
    out["spectrum_MW_per_harmonic"] = list(np.round(k * hs / n * (y[1] - y[0]) / (y[1] - y[0]), 4))
    if mesh:
        H, _, _ = np.histogram2d(ph, th, bins=(NMESH_PHI, NMESH_TH),
                                 range=((0, 2 * math.pi), (-math.pi, math.pi)), weights=est)
        out["mesh"] = k * H / n
    return out


def region_rows(spec):
    """spec: list of (phi_c, area_m2 or None for full toroidal, th_c, height_m, kind, albedo)."""
    rows = []
    for phi_c, area, th_c, h, kind, alb in spec:
        l = math.sqrt(AW ** 2 * math.sin(th_c) ** 2 + BW ** 2 * math.cos(th_c) ** 2)
        dth = h / l
        if area is None:
            p0, p1 = 0.0, 2 * math.pi
        else:
            Rc = R0 + AW * math.cos(th_c)
            dphi = area / (h * Rc)
            p0, p1 = phi_c - dphi / 2, phi_c + dphi / 2
        rows.append([p0 % (2 * math.pi), p0 % (2 * math.pi) + (p1 - p0), th_c - dth / 2, th_c + dth / 2, kind, alb])
    return np.array(rows, dtype=float)


def region_area(row):
    c0 = np.interp(row[2], TH_GRID, CDF)
    c1 = np.interp(row[3], TH_GRID, CDF)
    return S_WALL * (c1 - c0) * (row[1] - row[0]) / (2 * math.pi)


# ------------------------------------------------------------------ wall configurations
# Every number below is [invented] unless tagged otherwise; pess / nom / opt.
CASES = {
    #             rho mult  in-service sigma(um)  throat w(m)  L_det(m) f_geom  LHCD m2  ICRF m2, alb   ports m2  gaps f, alb(unmod)
    "pessimistic": dict(rho_mult=2.0, sig=2.0, w_th=0.20, L_det=1.0, f_geom=0.3, lh=0.8, ic=2.0, ic_alb=0.3, ports=1.5, gap=0.010),
    "nominal": dict(rho_mult=1.5, sig=0.75, w_th=0.15, L_det=0.5, f_geom=0.5, lh=0.65, ic=1.5, ic_alb=0.5, ports=1.0, gap=0.005),
    "optimistic": dict(rho_mult=1.0, sig=0.2, w_th=0.10, L_det=0.2, f_geom=0.7, lh=0.5, ic=1.0, ic_alb=0.7, ports=0.5, gap=0.0025),
}
SIG_ASBUILT = 3.0          # um, as-built W armour (sprayed / machined) of the unmodified vessel [invented]
SIG_POLISH = 0.05          # um, proposer's polished mirror when new [invented]
D_STRUCT_UNMOD, D_STRUCT_MIRROR = 0.3, 0.05   # diffuse fraction from ribs, joints, tile edges [invented]
TH_THROAT = math.radians(103.0)   # throat at R ~ 3.0 m (Kuang et al., FED 137 (2018) 221) [extrapolated]
TH_LHCD = math.radians(150.0)     # ARC launches LHCD from the high-field side (Sorbom et al. 2015) [measured design]
PORT_PLUG_ALB = {"pessimistic": 0.95, "nominal": 0.97, "optimistic": 0.98}   # meshed port plug [invented]
GAP_ALB_UNMOD, GAP_ALB_MIRROR = 0.3, 0.9                                       # [invented]


def build(case, mirror, icrf=True, throat_closed=False, sigma_override=None, rho_mult=None, gap_alb=None):
    c = CASES[case]
    rho = RHO_W900 * (c["rho_mult"] if rho_mult is None else rho_mult)
    if mirror:
        sig = c["sig"] if sigma_override is None else sigma_override
        Ds = D_STRUCT_MIRROR
        port_alb = PORT_PLUG_ALB[case]
        gap_alb = GAP_ALB_MIRROR if gap_alb is None else gap_alb
    else:
        sig = max(c["sig"], SIG_ASBUILT)
        Ds = D_STRUCT_UNMOD
        port_alb = 0.0
        gap_alb = GAP_ALB_UNMOD
    spec = []
    for s in (+1, -1):
        if throat_closed:
            spec.append((0.0, None, s * TH_THROAT, c["w_th"], 0, 0.99))
        else:
            spec.append((0.0, None, s * TH_THROAT, c["w_th"], 1, 0.0))
    spec.append((0.0, c["lh"], TH_LHCD, 0.4, 0, 0.0))                      # LHCD grill: open [extrapolated]
    if icrf:
        spec.append((math.pi / 2, c["ic"], 0.0, 0.6, 0, c["ic_alb"]))       # ICRF antenna + Faraday screen
    spec.append((math.pi, c["ports"], math.radians(30), 0.3, 0, port_alb))  # diagnostic / fuelling ports
    regs = region_rows(spec)
    wall = wall_vec(kind=1, rho=rho, sigma=sig * 1e-6, D=-1.0, scramble=0, f_gap=c["gap"], alb_gap=gap_alb,
                    hammer=1, D_struct=Ds)
    div = div_vec(L=c["L_det"], f_geom=c["f_geom"])
    names = ["metal", "throat_up", "throat_lo", "LHCD"] + (["ICRF"] if icrf else []) + ["ports", "gaps"]
    return wall, div, regs, names


def q_of(dP):
    return m.plant(dP, "")[0]["Q_eng"]


def main():
    t_all = time.time()
    res = {"geometry": dict(S_wall=S_WALL, A_plasma=A_PL, V_plasma=V_PL, gap=GAP, y0_range=[Y_LO, Y_HI],
                            table_build_s=float(TAB["build_s"]))}
    print(f"wall {S_WALL:.1f} m^2, plasma surface {A_PL:.1f} m^2, volume {V_PL:.1f} m^3 (ARC 141)")

    # ---------------- V1: Fresnel kernel vs Hagen-Rubens
    v1 = []
    for f, rho in ((3 * 28e9 * m.B0, 2.5e-7), (1e12, 2.9e-7), (0.5e12, 5.3e-8)):
        w = 2 * math.pi * f
        eps = 1 + 1j / (rho * EPS0 * w)
        nn = np.sqrt(eps)
        a_fr = 1 - abs((nn - 1) / (nn + 1)) ** 2
        a_hr8 = 1 - m.hagen_rubens(f, rho)
        a_hr16 = math.sqrt(16 * math.pi * EPS0 * f * rho)
        # hemispherical (cos-weighted) absorptance, unpolarised, from the same kernel
        mus = (np.arange(2000) + 0.5) / 2000
        sin2 = 1 - mus ** 2
        root = np.sqrt(eps - sin2)
        rs = (mus - root) / (mus + root)
        rp = (eps * mus - root) / (eps * mus + root)
        a_h = np.sum(2 * mus * (1 - 0.5 * (abs(rs) ** 2 + abs(rp) ** 2))) / 2000
        v1.append(dict(f_THz=f / 1e12, rho=rho, A_fresnel_normal=a_fr, A_HR_model_py=a_hr8, A_HR_16pi=a_hr16,
                       ratio_fresnel_over_model_py=a_fr / a_hr8, A_hemispherical=float(a_h), hemi_over_normal=float(a_h / a_fr)))
        print(f"V1 f {f / 1e12:.2f} THz rho {rho:.1e}: Fresnel A {a_fr:.5f}, model.py HR {a_hr8:.5f} (x{a_fr / a_hr8:.3f}), "
              f"sqrt(16 pi e0 f rho) {a_hr16:.5f}; hemispherical {a_h:.5f} (x{a_h / a_fr:.3f})")
    res["V1_fresnel_vs_HR"] = v1

    # ---------------- V2: uniform test plasma, analytic limits and forward-vs-backward
    TJ = 10e3 * E
    om = 2 * WC0
    Bw = om ** 2 * TJ / (8 * math.pi ** 3 * CL ** 2)
    v2 = []
    n_fb = int(100000 * SCALE) if QUICK else 30000
    for alpha, Rg, D in ((1e-3, 0.0, 1.0), (100.0, 0.0, 1.0), (0.03, 0.9, 1.0), (0.03, 0.9, 0.0), (0.3, 0.9, 1.0),
                         (0.3, 0.9, 0.0), (3.0, 0.9, 1.0), (3.0, 0.9, 0.0), (0.3, 0.98, 0.0)):
        pl = np.array([m.B0, 1e20, 10.0, 0, 0, 1, alpha, 10.0])
        wall = wall_vec(kind=0, Rg=Rg, D=D, hammer=0)
        r = sim(pl, wall, n=n_fb / SCALE, y=(2.0, 2.0 + 1e-9), seed=11)
        norm = 8 * math.pi * alpha * Bw * V_PL * (1e-9 * WC0) / 1e6
        fb = r["P"] / norm
        eb = r["err"] / norm
        seeds = np.random.default_rng(3).integers(1, 2 ** 62, n_fb).astype(np.uint64)
        hit = rt.run_forward(seeds, GEO, pl, wall)
        ff, ef = hit.mean(), hit.std() / math.sqrt(n_fb)
        row = dict(alpha=alpha, R=Rg, D=D, backward=fb, backward_err=eb, forward=ff, forward_err=ef,
                   z=(fb - ff) / math.hypot(eb, ef) if ef > 0 else float("nan"))
        if alpha == 1e-3 and Rg == 0:
            row["thin_analytic"] = 1.0
        v2.append(row)
        print(f"V2 alpha {alpha:7.3f} R {Rg} D {D}: backward {fb:.4f}+-{eb:.4f}  forward {ff:.4f}+-{ef:.4f}  "
              f"z {row['z']:+.2f}")
    res["V2_uniform_plasma"] = v2

    # ---------------- V3: step-size convergence on the ARC plasma (grey 0.9 diffuse)
    wall09 = wall_vec(kind=0, Rg=0.9, D=1.0, scramble=1, hammer=0)
    g2 = GEO.copy()
    g2[5] = 0.015
    a3 = sim(PL_ARC, wall09, n=50000, seed=21)
    b3 = sim(PL_ARC, wall09, n=50000, seed=21, geo=g2)
    res["V3_step"] = dict(ds3cm=a3["P"], ds15mm=b3["P"], err=a3["err"])
    print(f"V3 step 3 cm {a3['P']:.3f}, 1.5 cm {b3['P']:.3f} +- {a3['err']:.3f} MW")

    # ---------------- S1: uniform-R scan (Albajar benchmark and sqrt(1-R) check)
    Rs = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.98, 0.99, 0.995)
    scan = {}
    for lab, D, scr, nr in (("diffuse", 1.0, 1, 20000), ("specular_scrambled", 0.0, 1, 10000),
                            ("specular_preserved", 0.0, 0, 10000)):
        rows = []
        for R in Rs:
            r = sim(PL_ARC, wall_vec(kind=0, Rg=R, D=D, scramble=scr, hammer=0), n=nr, seed=31)
            rows.append(dict(R=R, P=r["P"], err=r["err"], albajar=m.p_syn(R), bounces=r["bounces"], Xfrac=r["Xfrac"],
                             t=r["t"], spectrum=r["spectrum_MW_per_harmonic"]))
            print(f"S1 {lab:19s} R {R:.3f}: P {r['P']:6.2f}+-{r['err']:.2f} MW (Albajar {m.p_syn(R):5.2f}) "
                  f"bounces {r['bounces']:6.1f} X {r['Xfrac']:.2f} t {r['t']:.0f}s")
        scan[lab] = rows
    # local exponent d ln P / d ln(1-R)
    for lab, rows in scan.items():
        P = np.array([r["P"] for r in rows])
        x = np.log(1 - np.array(Rs))
        for i in range(len(rows) - 1):
            rows[i + 1]["exponent_from_prev"] = float((math.log(P[i]) - math.log(P[i + 1])) / (x[i] - x[i + 1]))
        lo = [i for i, R in enumerate(Rs) if R in (0.6, 0.9)]
        hi = [i for i, R in enumerate(Rs) if R in (0.9, 0.99)]
        res.setdefault("S1_exponent", {})[lab] = dict(
            p_0p6_to_0p9=float((math.log(P[lo[0]]) - math.log(P[lo[1]])) / (x[lo[0]] - x[lo[1]])),
            p_0p9_to_0p99=float((math.log(P[hi[0]]) - math.log(P[hi[1]])) / (x[hi[0]] - x[hi[1]])))
        print(f"S1 {lab}: exponent p in P ~ (1-R)^p: 0.6-0.9 {res['S1_exponent'][lab]['p_0p6_to_0p9']:.3f}, "
              f"0.9-0.99 {res['S1_exponent'][lab]['p_0p9_to_0p99']:.3f} (Albajar 0.5)")
    res["S1_scan"] = scan

    # bare metal, no openings (Fresnel W 900 K, smooth, Jones followed)
    bare = sim(PL_ARC, wall_vec(kind=1, rho=RHO_W900, sigma=0.0, D=0.0, scramble=0, hammer=0), n=50000, seed=41)
    res["bare_W900_no_openings"] = dict(P=bare["P"], err=bare["err"], bounces=bare["bounces"])
    print(f"bare smooth W 900 K, closed vessel: {bare['P']:.2f} +- {bare['err']:.2f} MW, bounces {bare['bounces']:.0f}")

    # ---------------- C: unmodified vs mirror on one model
    diffuse = scan["diffuse"]
    Pd = np.array([r["P"] for r in diffuse])

    def r_equiv(P):
        # invert the sim's own grey diffuse curve (monotone falling)
        return float(np.interp(-P, -Pd, np.array(Rs)))

    configs = {}
    meshes = {}
    for case in ("nominal", "pessimistic", "optimistic"):
        nr = 1000000 if case == "nominal" else 100000
        for lab, kw in (("unmodified", dict(mirror=False)), ("mirror", dict(mirror=True)),
                        ("mirror_no_ICRF_antenna", dict(mirror=True, icrf=False)),
                        ("mirror_as_new_polish", dict(mirror=True, sigma_override=SIG_POLISH)),
                        ("mirror_throat_closed_REFERENCE", dict(mirror=True, throat_closed=True)),
                        ("proposer_everything_granted_REFERENCE",
                         dict(mirror=True, icrf=False, throat_closed=True, sigma_override=SIG_POLISH, rho_mult=1.0,
                              gap_alb=0.99))):
            if case != "nominal" and lab not in ("unmodified", "mirror", "mirror_no_ICRF_antenna"):
                continue
            wall, div, regs, names = build(case, **kw)
            r = sim(PL_ARC, wall, div, regs, n=nr if lab in ("unmodified", "mirror") else 100000, seed=51,
                    mesh=(case == "nominal" and lab in ("unmodified", "mirror")))
            if "mesh" in r:
                meshes[lab] = r.pop("mesh")
            areas = [S_WALL - sum(region_area(rw) for rw in regs) - CASES[case]["gap"] * S_WALL] + \
                    [region_area(rw) for rw in regs] + [CASES[case]["gap"] * S_WALL]
            r["areas_m2"] = dict(zip(names, [float(a) for a in areas]))
            r["by_region"] = dict(zip(names, r["by_region"]))
            r["open_fraction"] = float(sum(areas[1:]) / S_WALL)
            r["R_equiv"] = r_equiv(r["P"])
            configs[f"{case}/{lab}"] = r
            print(f"C {case:11s} {lab:31s}: P {r['P']:6.2f}+-{r['err']:.2f} MW  R_equiv {r['R_equiv']:.3f}  "
                  f"bounces {r['bounces']:.0f}  t {r['t']:.0f}s  regions " +
                  " ".join(f"{k} {v:.2f}" for k, v in r["by_region"].items()))
    res["configs"] = configs

    # ---------------- ledger
    led = {}
    for case in ("nominal", "pessimistic", "optimistic"):
        u = configs[f"{case}/unmodified"]
        for lab in ("mirror", "mirror_no_ICRF_antenna", "mirror_as_new_polish", "mirror_throat_closed_REFERENCE",
                    "proposer_everything_granted_REFERENCE"):
            k = f"{case}/{lab}"
            if k not in configs:
                continue
            mi = configs[k]
            dP = u["P"] - mi["P"]
            dPe = math.hypot(u["err"], mi["err"])
            # branch B: same equivalent reflectivities on the Albajar curve (normalises the absolute level)
            dP_B = m.p_syn(u["R_equiv"]) - m.p_syn(mi["R_equiv"])
            led[k] = dict(dP_sim=dP, dP_err=dPe, Q_eng=q_of(dP), dP_albajar_at_Requiv=dP_B, Q_eng_albajar_Requiv=q_of(dP_B))
            print(f"L {k:42s}: saved {dP:5.2f}+-{dPe:.2f} MW -> Q_eng {q_of(dP):.3f};  on Albajar at R_equiv "
                  f"{u['R_equiv']:.3f}->{mi['R_equiv']:.3f}: {dP_B:5.2f} MW -> {q_of(dP_B):.3f}")
    res["ledger"] = led
    res["Q_eng_ARC"] = m.evaluate(m.arc_reference())["Q_eng"]
    res["Q_eng_after_nominal"] = led["nominal/mirror"]["Q_eng"]
    # saving needed for the bar
    for d in np.arange(0, 13.7, 0.05):
        if q_of(d) >= 2.0:
            res["saving_needed_MW"] = float(d)
            break

    if meshes:
        os.makedirs(os.path.join(HERE, "_cache"), exist_ok=True)
        np.savez_compressed(os.path.join(HERE, "_cache", "mesh.npz"), **meshes)
        cell = S_WALL / (NMESH_PHI * NMESH_TH)
        res["mesh"] = {k: dict(mean_kW_m2=float(v.sum() / S_WALL * 1e3)) for k, v in meshes.items()}
        print("mesh: " + ", ".join(f"{k}: mean {v['mean_kW_m2']:.1f} kW/m2" for k, v in res["mesh"].items())
              + f" (cell ~{cell * 1e4:.0f} cm^2 at mean)")

    ru = resource.getrusage(resource.RUSAGE_SELF)
    res["cpu_s"] = ru.ru_utime + ru.ru_stime
    res["wall_s"] = time.time() - t_all
    res["max_rss_MB"] = ru.ru_maxrss / 1024
    print(f"CPU {res['cpu_s']:.0f} s, wall {res['wall_s']:.0f} s, max RSS {res['max_rss_MB']:.0f} MB")
    with open(os.path.join(HERE, "results.json" if not QUICK else "_cache/results_quick.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == "__main__":
    main()
