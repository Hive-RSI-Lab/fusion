"""Sim A (discrete-jet merging, 2-D axisymmetric unit cell), Sim S (1-D liner spreading) and the
Samulyak et al. 2015 benchmark (self-implosion pressure, 90 jets vs 1-D uniform liner).

Unit-cell model: one jet on the axis of a cone of half-angle Delta with 2 pi (1 - cos Delta) = 4 pi/N;
the reflecting cone wall stands in for the neighbouring jets (a cone, not the true hexagonal
Voronoi cell, so oblique-shock geometry is approximate). Pure hydro is invariant under density
scaling, so jet density is set to put the nominal 18.19 g liner (LH17 case 2) into N jets; the
Mach number, aspect ratios and N are what set the asymmetry.
"""
import json
import math
import os

import numpy as np

import sim

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
ML = 18.19          # g, LH17 case 2 liner mass (computed in sim.lh17_E0_MJ)
RW = 500.0          # cm, LH17 first-wall radius at 1 Hz
R_REC = 6.0         # cm, recorder sphere just outside the target+liner (RT + LL = 4.5 cm)
MBAR_XE = 131.29 / 2  # amu per particle, Xe with Z = 1
MBAR_AR = 39.948 / 2


def delta_of_N(N):
    return math.acos(1.0 - 2.0 / N)


def jet_case(name, N, f_r=0.3, Lj=10.0, gamma=5.0 / 3.0, TL=1.5, v0=5.5, nr=1536, nth=24, Rw=RW,
             rmin=5.0, rmax=None, mass=ML, mbar=MBAR_XE, r_rec=R_REC, ix1="outflow", r_s=2.0,
             timeout=7200, tlim=None):
    D = delta_of_N(N)
    rj = f_r * Rw * math.sin(D)
    rho = (mass / N) / (math.pi * rj ** 2 * Lj)
    rmax = rmax or (Rw + Lj) * 1.03
    tlim = tlim or (Rw + Lj - r_rec) / v0 * 1.3
    p = dict(mode="jets", rhoL=rho, TL=TL, mbarL=mbar, v0=v0, Rw=Rw, Lj=Lj, rj=rj, Delta=D,
             r_rec=r_rec, rec_dt=tlim / 400, rho_vac=rho * 1e-6,
             p_vac=sim.p_from_T(rho * 1e-6, 1.0, mbar), r_s=r_s)
    mesh = dict(nx1=nr, nx2=nth, x1min=rmin, x1max=rmax, x2min=0.0, x2max=D, ix1=ix1)
    meta = dict(N=N, f_r=f_r, Lj=Lj, gamma=gamma, TL=TL, v0=v0, rj=rj, Delta=D, rho=rho,
                M=v0 * 1e6 / math.sqrt(gamma * sim.p_from_T(rho, TL, mbar) * 1e12 / rho) / 1e6 * 1.0)
    # Mach number: v / sqrt(gamma P/rho), all code units
    meta["M"] = v0 / math.sqrt(gamma * sim.p_from_T(rho, TL, mbar) / rho)
    return dict(name=name, mesh=mesh, problem=p, tlim=tlim, gamma=gamma, timeout=timeout), meta


def shell_case(name, Lsh=1.0, gamma=5.0 / 3.0, TL=1.5, v0=5.5, R0=RW, nr=10000, rmin=2.0,
               rho=0.09, mbar=MBAR_XE, r_rec=4.5, ix1="outflow", r_s=2.0, tlim=None, quick=True):
    tlim = tlim or (R0 + Lsh - r_rec) / v0 * 1.3
    p = dict(mode="shell", rhoL=rho, TL=TL, mbarL=mbar, v0=v0, R0=R0, Lsh=Lsh, r_rec=r_rec,
             rec_dt=tlim / 400, rho_vac=rho * 1e-6, p_vac=sim.p_from_T(rho * 1e-6, 1.0, mbar), r_s=r_s)
    mesh = dict(nx1=nr, nx2=1, x1min=rmin, x1max=(R0 + Lsh) * 1.05, ix1=ix1, log=False)
    return dict(name=name, mesh=mesh, problem=p, tlim=tlim, gamma=gamma, quick=quick, timeout=1800)


def flux_summary(d, v0, RT=3.5, m_cell=None, r_rec=R_REC):
    """Asymmetry measures at the recorder sphere from the per-theta flux table."""
    tab, hdr = sim.load_final(d)
    th, dOm, M, Mt, Mt2, I, K, Pmx = tab.T
    w = dOm / dOm.sum()
    ok = M > 0
    tbar = np.where(ok, Mt / np.maximum(M, 1e-300), 0.0)
    sig_t = np.sqrt(np.maximum(np.where(ok, Mt2 / np.maximum(M, 1e-300), 0.0) - tbar ** 2, 0.0))
    Mm = np.sum(w * M)
    tm = np.sum(w * M * tbar) / max(Mm, 1e-300)
    Im = np.sum(w * I)
    rel = lambda x, m: float(math.sqrt(np.sum(w * (x - m) ** 2)) / m) if m > 0 else float("nan")
    # mass-weighted arrival-time spread over the whole cell (liner thickness at the target)
    sig_t_all = math.sqrt(max(np.sum(w * Mt2) / max(Mm, 1e-300) - tm ** 2, 0.0))
    ts = sim.load_ts(d)
    i_pk = int(np.argmax(ts[:, 1]))
    out = dict(
        mass_flux_rms_rel=rel(M, Mm),                       # areal-mass non-uniformity
        impulse_rms_rel=rel(I, Im),                          # time-integrated ram-pressure non-uniformity
        impulse_max_over_mean=float(I.max() / Im),
        dR_arrival_rms_cm=float(math.sqrt(np.sum(w * M * (tbar - tm) ** 2) / max(Mm, 1e-300)) * v0),
        thickness_rms_cm=float(sig_t_all * v0),
        thickness_fwhm_equiv_cm=float(sig_t_all * v0 * math.sqrt(12.0)),
        Pram_rms_rel_at_peak=float(ts[i_pk, 4]),
        Pram_mean_peak_Mbar=float(ts[i_pk, 1]),
        Pram_max_over_mean_at_peak=float(ts[i_pk, 3] / max(ts[i_pk, 1], 1e-300)),
        t_peak=float(ts[i_pk, 0]),
        mass_through_frac=(float(np.sum(M * dOm) * r_rec ** 2 / m_cell) if m_cell else None),
        peakPavg_rs_Mbar=hdr.get("peakPavg_rs"), peakPmax_Mbar=hdr.get("peakPmax"),
        t_peakPavg=hdr.get("t_peak"),
    )
    out["dR_arrival_over_RT"] = out["dR_arrival_rms_cm"] / RT
    return out, dict(theta=th.tolist(), M=M.tolist(), I=I.tolist(), tbar=tbar.tolist(), sig_t=sig_t.tolist())


def plant_cases():
    cs = []
    for N, f_r, gam, tag in [(36, 0.093, 5 / 3, "plx"), (36, 0.3, 5 / 3, ""), (150, 0.3, 5 / 3, ""),
                             (400, 0.3, 5 / 3, ""), (150, 0.3, 1.2, "g12")]:
        name = f"A_N{N}_fr{f_r:g}" + (f"_{tag}" if tag else "")
        c, m = jet_case(name, N, f_r=f_r, gamma=gam)
        cs.append((name, c, m))
    # resolution check: half resolution in r and theta
    c, m = jet_case("A_N36_fr0.3_half", 36, f_r=0.3, nr=768, nth=12)
    cs.append(("A_N36_fr0.3_half", c, m))
    return cs


def bench_cases():
    """Samulyak et al. 2015: 90 Ar jets, r 137.2-162.7 cm, rho 8.04e-4 g/cc, P 18.59 bar, 100 km/s,
    M = 60 (=> effective gamma 1.2). Jet radius 4.27 cm derived from their averaged 1-D state
    (rho 1.744e-5 => fill fraction 0.0217 at r = 137.2 cm). No target: self-implosion."""
    out = []
    P_mbar = 18.59e-6
    rho = 8.04e-4
    for rs in (2.0,):
        c, m = jet_case("B_sam90_jets", 90, f_r=4.27 / (137.2 * math.sin(delta_of_N(90))), Lj=25.5,
                        gamma=1.2, v0=10.0, Rw=137.2, rmin=1.0, rmax=170.0, nr=768, nth=24,
                        mass=90 * rho * math.pi * 4.27 ** 2 * 25.5, mbar=MBAR_AR, r_rec=10.0,
                        ix1="reflecting", r_s=rs, tlim=17.0)
        # set the published pressure exactly (TL derived from P)
        c["problem"]["TL"] = 1.036427 * MBAR_AR * P_mbar / c["problem"]["rhoL"]
        m["M"] = 10.0 / math.sqrt(1.2 * P_mbar / c["problem"]["rhoL"])
        out.append(("B_sam90_jets", c, m))
    for nr in (768, 3072):
        c = shell_case(f"B_sam_1d_nr{nr}", Lsh=25.5, gamma=1.2, v0=10.0, R0=137.2, nr=nr, rmin=1.0,
                       rho=1.744e-5, mbar=MBAR_AR, r_rec=10.0, ix1="reflecting", r_s=2.0, tlim=17.0)
        c["mesh"]["log"] = True
        c["problem"]["TL"] = 1.036427 * MBAR_AR * 0.421e-6 / 1.744e-5
        out.append((c["name"], c, {}))
    return out


def spread_cases():
    out = []
    for Lsh, gam, TL in [(1.0, 5 / 3, 1.5), (1.0, 1.2, 1.5), (1.0, 5 / 3, 1.0), (10.0, 5 / 3, 1.5)]:
        name = f"S_L{Lsh:g}_g{gam:.2f}_T{TL:g}"
        out.append((name, shell_case(name, Lsh=Lsh, gamma=gam, TL=TL), dict(Lsh=Lsh, gamma=gam, TL=TL)))
    return out


def shell_summary(d, v0):
    tab, hdr = sim.load_final(d)
    th, dOm, M, Mt, Mt2, I, K, Pmx = tab.T
    tb = Mt[0] / M[0]
    sig = math.sqrt(max(Mt2[0] / M[0] - tb ** 2, 0.0))
    ts = sim.load_ts(d)
    return dict(thickness_rms_cm=sig * v0, thickness_fwhm_equiv_cm=sig * v0 * math.sqrt(12.0),
                Pram_peak_Mbar=float(ts[:, 1].max()), peakPavg_rs_Mbar=hdr.get("peakPavg_rs"),
                peakPmax_Mbar=hdr.get("peakPmax"), t_peakPavg=hdr.get("t_peak"))


def main(which=("S", "B", "A")):
    os.makedirs(RES, exist_ok=True)
    out = {}
    jobs = []
    if "S" in which:
        jobs += [("S",) + x for x in spread_cases()]
    if "B" in which:
        jobs += [("B",) + x for x in bench_cases()]
    if "A" in which:
        jobs += [("A",) + x for x in plant_cases()]
    sim.run_many([c for _, _, c, _ in jobs], workers=int(os.environ.get("PJMIF_WORKERS", "4")))
    prof = {}
    for kind, name, c, meta in jobs:
        d = os.path.join(sim.RUNS, name)
        v0 = c["problem"]["v0"]
        if kind == "S":
            out[name] = dict(meta, **shell_summary(d, v0))
        elif c["problem"]["mode"] == "shell":
            out[name] = shell_summary(d, v0)
        else:
            m_cell = c["problem"]["rhoL"] * math.pi * c["problem"]["rj"] ** 2 * c["problem"]["Lj"]
            s, pr = flux_summary(d, v0, m_cell=m_cell, r_rec=c["problem"]["r_rec"])
            out[name] = dict(meta, **s)
            prof[name] = pr
    json.dump(out, open(os.path.join(RES, "simA_simS_bench.json"), "w"), indent=1)
    json.dump(prof, open(os.path.join(RES, "simA_theta_profiles.json"), "w"))
    for k, v in out.items():
        print(k, json.dumps(v))
    return out


if __name__ == "__main__":
    import sys
    main(tuple(sys.argv[1:]) or ("S", "B", "A"))
