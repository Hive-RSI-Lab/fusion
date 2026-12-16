"""Refutation of c1-velocity-matched-channeling (wall C1). Imports the proposer's model.py and the corrected held-beam
physics from research/invent/c1-held-resonant-beam/refute.py, then puts the channeling increment on top.

Run from the repo root:
  .envs/sys/bin/python research/invent/c1-velocity-matched-channeling/refute.py     (about 1 min)

Checks:
  V1 alpha birth spectrum. p + B-11 -> C-12* -> alpha + Be-8 -> 3 alpha. At the 675 keV (lab) resonance the decay goes
     mostly through the broad first excited Be-8 state (2+, E_x 3.03 MeV, width ~1.5 MeV); Stave et al., Phys. Lett. B
     696 (2011) 26 measured a spectrum peaked near 4 MeV and reaching ~6.7 MeV, not a single 2.89 MeV line. Two-step
     sequential kinematics are sampled here (Monte Carlo, isotropic in each step, lab boost included): primary alpha
     from C-12* -> alpha + Be-8*, Be-8* -> 2 alpha. Branch to the Be-8 ground state 5 % [extrapolated from Stave 2011,
     where alpha_0 is a minor branch]; E_x Breit-Wigner, E_x 3.03 MeV, Gamma 1.51 MeV (Tilley et al., Nucl. Phys. A
     745 (2004) 155, Be-8 table) [measured].
  V2 the Landau sign. The bucket is a travelling wave with phase velocity v_b along B (n = 0 resonance). For any
     isotropic distribution f(|v|) the reduced 1-D distribution F(u) = 2 pi int_|u|^inf f(v) v dv has
     dF/du = -2 pi u f(u) <= 0 for u > 0, however inverted f is in |v|. Landau power flow from resonant particles to
     the wave is proportional to +dF/du at u = v_ph, so isotropic alphas always DAMP an n = 0 wave: they take bucket
     power, they never give it (Stix, Waves in Plasmas, 1992, ch. 8; standard). The velocity coincidence is
     irrelevant for n = 0: any alpha faster than v_b resonates at some pitch angle. Channeling needs the Fisch-Rax
     route instead (n != 0 resonance, k_perp, and a radial alpha gradient so that diffusion in energy is tied to
     diffusion in radius; Fisch & Rax, PRL 69 (1992) 612). That wave is not the bucket wave, so the power has to be
     moved between two waves, or into the beam by a second resonance.
  V3 alpha orbits. Fisch-Rax extraction needs alphas whose radial excursion is small against the plasma radius.
     Gyroradius of 3.7-4.9 MeV alphas at the corrected B against a = 0.15 m; prompt mirror loss cone
     1 - sqrt(1 - 1/R_m) of the alpha birth [standard mirror geometry] leaves the end before any wave acts.
  V4 corrected host. The held-beam corrections (derived bucket leak, mirror particle balance with hot target,
     mirror coils, measured converters, product geometry, gas load) from research/invent/c1-held-resonant-beam/
     refute.py, with E_b held in the velocity-matched window 0.58-0.73 MeV (otherwise the corrected Q_sci optimum moves
     to E_b ~3.9 MeV at the optimistic point, where the beam outruns every alpha). Channeling is applied on that
     point with the proposer's f_ch, eps_par, capped by V3, and the ledger is rebuilt with the same converter
     bookkeeping as the held-beam refute. A no-fusion run shows how much of Q_eng is the ledger's recycling of
     drive power.
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


CHM = _load("chm", os.path.join(HERE, "model.py"))
R = _load("hrb_refute", os.path.join(HERE, "..", "c1-held-resonant-beam", "refute.py"))
M = R.M                                   # proposer's held-beam model
E_CH, AMU = M.E_CH, M.AMU
MEV = 1e6 * E_CH
M_A, M_P, M_B, M_BE = 4.0026 * AMU, 1.00728 * AMU, 11.0093 * AMU, 8.0053 * AMU
Q3 = 8.682                                 # MeV, p + B-11 -> 3 alpha
Q_BE_GS = 0.0918                           # MeV, Be-8(gs) -> 2 alpha
rng = np.random.default_rng(1)


def iso(n):
    c = rng.uniform(-1, 1, n)
    ph = rng.uniform(0, 2 * np.pi, n)
    s = np.sqrt(1 - c ** 2)
    return np.stack([s * np.cos(ph), s * np.sin(ph), c], axis=1)


def alpha_birth(Ep_keV, n=400000, f_gs=0.05):
    """Lab-frame alpha velocities (m/s, shape 3n x 3) for p on B-11 at rest, sequential decay."""
    vp = np.sqrt(2 * Ep_keV * 1e3 * E_CH / M_P)
    v_cm = np.array([0.0, 0.0, M_P * vp / (M_P + M_B)])            # beam along z (B axis)
    E_cm_avail = Q3 + Ep_keV * 1e-3 * M_B / (M_P + M_B)             # MeV available to 3 alphas in CM
    gs = rng.uniform(size=n) < f_gs
    Ex = np.where(gs, 0.0, 3.03 + 1.51 / 2 * np.tan(np.pi * (rng.uniform(size=n) - 0.5)))
    ok = (Ex >= 0.0) & (Ex < E_cm_avail - Q_BE_GS - 0.05) & (gs | (Ex > 0.3))
    while not ok.all():                                            # resample out-of-range Breit-Wigner tails
        k = ~ok
        Ex[k] = 3.03 + 1.51 / 2 * np.tan(np.pi * (rng.uniform(size=k.sum()) - 0.5))
        ok = (Ex >= 0.0) & (Ex < E_cm_avail - Q_BE_GS - 0.05) & (gs | (Ex > 0.3))
    E2 = E_cm_avail - Q_BE_GS - Ex                                  # alpha + Be-8* kinetic energy in CM
    p1 = np.sqrt(2 * E2 * MEV * M_A * M_BE / (M_A + M_BE))          # momentum
    u = iso(n)
    v1 = v_cm + (p1 / M_A)[:, None] * u
    vbe = v_cm - (p1 / M_BE)[:, None] * u
    Ebr = (Ex + Q_BE_GS) * MEV                                      # breakup energy in Be-8 frame
    w = np.sqrt(Ebr / M_A)[:, None] * iso(n)                        # each alpha: (1/2) m w^2 * 2 = Ebr
    v2, v3 = vbe + w, vbe - w
    return np.concatenate([v1, v2, v3]), np.concatenate([np.ones(n), np.zeros(2 * n)]).astype(bool)


def ledger_ch_c(q, p, c, f_ch, eps_par, f_dir, nofus=False, name="refute-ch"):
    """Held-beam refute ledger with channeled alpha power into the beam. Bookkeeping as R.ledger_c: the alpha power
    that leaves directly (f_dir) is converted at eta_p; the channeled part comes out of that direct stream; the
    parasitic part heats electrons and leaves in the end loss at eta_e."""
    sc = 1e-12 if nofus else 1.0
    W = lambda x: x * R.V_PL * 1e-6                                     # noqa: E731
    P_ch = W(q["P_ch"]) * sc
    P_in = f_ch * (1 - eps_par) * P_ch
    P_par = f_ch * eps_par * P_ch
    P_drive = max(0.0, W(q["P_abs"]) - P_in)
    P_dc_el = (p["eta_p"] * max(0.0, f_dir - f_ch) * P_ch + c["eta_i"] * (W(q["P_ion"]) + W(q["P_sc"]))
               + c["eta_e"] * (W(q["P_end"]) + P_par))
    nonneutron = P_ch + P_drive
    P_coil = R.coil_set_power(q["B"], c["R_m"])[0] * 1e-6
    extra = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    extra["coil cooling water (3 % of coil heat)"] = 0.03 * P_coil
    thr = (q["G_t"] + q["G_b"]) * R.V_PL * R.KB * 300 * 10.0
    extra["gas throughput pumping (0.1 kW per mbar L/s)"] = 0.1 * thr * 1e-3
    if f_ch > 0:
        extra["channeling wave launcher idle"] = 0.5e-3
    cc = R.Concept(P_fus=W(q["P_fus"]) * sc, f_n=0.0, M_n=1.0, f_dc=1.0, eta_dc=P_dc_el / nonneutron,
                   dc_waste_to_turbine=1.0, P_heat=P_drive, eta_heat=p["eta_rf"], superconducting=False,
                   P_coil_resistive=P_coil, R_eq=1.0, eta_th=p["eta_th"], extra_recirc=extra, name=name)
    return R.evaluate(cc, R.Assumptions(P_site_ref=0.0)), P_in


def best_matched(p, c, Ebs=(580.0, 622.0, 661.0, 700.0, 730.0)):
    """Corrected held-beam p-B11 point, Q_sci-optimised, with E_b kept in the velocity-matched window."""
    best = None
    for Eb in Ebs:
        for Te in np.geomspace(1.0, 300.0, 22):
            for x_b in (0.1, 0.3, 1.0, 3.0):
                lo, hi = 1e17, 1e22
                if R.point_c("pB", Eb, Te, x_b, lo, p, c, R.ALL_ON)["B"] > p["B_max"]:
                    continue
                for _ in range(22):
                    mid = np.sqrt(lo * hi)
                    if R.point_c("pB", Eb, Te, x_b, mid, p, c, R.ALL_ON)["B"] > p["B_max"]:
                        hi = mid
                    else:
                        lo = mid
                q = R.point_c("pB", Eb, Te, x_b, lo, p, c, R.ALL_ON)
                if best is None or q["Q_sci"] > best[0]["Q_sci"]:
                    best = (q, Eb, Te, x_b, lo)
    return best


def main():
    print("== refute c1-velocity-matched-channeling ==")
    # ---------------------------------------------------------------- V1 spectrum
    Eb0 = 622.0
    vb = np.sqrt(2 * Eb0 * 1e3 * E_CH / M_P)
    v, prim = alpha_birth(675.0)
    sp = np.linalg.norm(v, axis=1)
    E = 0.5 * M_A * sp ** 2 / MEV
    print(f"-- V1 alpha birth spectrum at E_p 675 keV (sampled; mean {E.mean():.3f} MeV = Q/3 + boost check "
          f"{(Q3 + 0.675 * 11 / 12 + 0.675 / 12) / 3:.3f})")
    print(f"   primary alpha: mean {E[prim].mean():.2f} MeV, 10-90 % {np.percentile(E[prim], 10):.2f}-"
          f"{np.percentile(E[prim], 90):.2f} MeV; secondary: mean {E[~prim].mean():.2f} MeV, 10-90 % "
          f"{np.percentile(E[~prim], 10):.2f}-{np.percentile(E[~prim], 90):.2f} MeV; max {E.max():.2f} MeV")
    hist, edges = np.histogram(E, bins=np.arange(0, 7.01, 0.5))
    print("   counts per 0.5 MeV bin (0-7 MeV): " + " ".join(f"{h/len(E)*100:.1f}" for h in hist) + " %")
    v_mean = np.sqrt(2 * Q3 / 3 * MEV / M_A)
    print(f"   proposer's single speed {v_mean:.4g} m/s (2.89 MeV); v_b at {Eb0:.0f} keV {vb:.4g} m/s")
    for h in (0.1, 0.3):
        m = np.abs(sp / vb - 1) < h / 2
        print(f"   alphas with |v|/v_b - 1 within +-{h/2:.2f}: {m.mean()*100:.1f} % of number, "
              f"{(E[m].sum()/E.sum())*100:.1f} % of power")
    print(f"   alphas faster than v_b (can meet v_par = v_b at some pitch): {(sp > vb).mean()*100:.1f} % of number")

    # ---------------------------------------------------------------- V2 Landau sign on the slowing-down distribution
    # steady slowing-down distribution from this birth spectrum, isotropic: f(v) ~ (1/(v^3+v_c^3)) int_{v}^{inf} S(v') dv'
    print("-- V2 reduced distribution F(v_par) of the isotropic slowing-down alphas, slope at v_par = v_b")
    vc = 0.3 * vb                                                    # critical speed (Te ~10 keV class), any value works
    grid = np.linspace(0, 1.6e7, 801)
    Scum = np.array([(sp >= g).mean() for g in grid])
    f = Scum / (grid ** 3 + vc ** 3)
    F = np.array([np.trapezoid(f[i:] * grid[i:], grid[i:]) for i in range(len(grid))]) * 2 * np.pi
    dF = np.gradient(F, grid)
    i = np.searchsorted(grid, vb)
    print(f"   dF/dv_par at v_b: {dF[i]:.3e} (normalised units; sign {'negative: alphas absorb bucket-wave power' if dF[i] < 0 else 'positive'});"
          f" max of dF/dv_par over v_par>0: {dF[1:].max():.3e} (never positive)")

    # ---------------------------------------------------------------- V4 corrected host + channeling
    print("-- V3/V4 corrected host (held-beam refute physics, E_b in the matched window) with channeling")
    rows = {}
    for name in ("pessimistic", "nominal", "optimistic"):
        p, c, ch = M.POINTS[name], R.CORR[name], CHM.CH[name]
        q, Eb, Te, x_b, ne = best_matched(p, c)
        f_dir = R.f_direct("pB", q["B"])
        lc = 1 - np.sqrt(1 - 1 / c["R_m"])
        rho = [M_A * np.sqrt(2 * Ea * MEV / M_A) / (2 * E_CH * q["B"]) for Ea in (3.7, 4.9)]
        f_cap = max(0.0, min(f_dir, 1 - lc))      # what is left in the plasma after the loss cone, at best
        base, _ = ledger_ch_c(q, p, c, 0.0, 0.0, f_dir)
        base0, _ = ledger_ch_c(q, p, c, 0.0, 0.0, f_dir, nofus=True)
        r, P_in = ledger_ch_c(q, p, c, min(ch["f_ch"], f_cap), ch["eps_par"], f_dir)
        r1, _ = ledger_ch_c(q, p, c, f_cap, 0.0, f_dir)
        mult = 1 / (1 - min(ch["f_ch"], f_cap) * (1 - ch["eps_par"]) * q["Q_sci"])
        thresh = (p["eta_p"] - ch["eps_par"] * c["eta_e"]) * p["eta_rf"] / (1 - ch["eps_par"])
        rows[name] = (q, base, base0, r, r1)
        V = R.V_PL * 1e-3
        print(f"   {name}: E_b {Eb:.0f} keV, Te {Te:.1f} keV, n_b/n_t {x_b}, n_e {ne:.3g}, B {q['B']:.2f} T, "
              f"T_i {q['T_i']:.0f} keV, k_sc {q['k_sc']:.2f}, coil {R.coil_set_power(q['B'], c['R_m'])[0]*1e-3:.0f} kW")
        print(f"      P_fus {q['P_fus']*V:.4g} kW, P_ch {q['P_ch']*V:.4g} kW, P_abs {q['P_abs']*V:.4g} kW, Q_sci {q['Q_sci']:.4f}")
        print(f"      alpha gyroradius 3.7 / 4.9 MeV: {rho[0]*100:.1f} / {rho[1]*100:.1f} cm vs a {R.A_PL*100:.0f} cm; "
              f"direct-to-end share f_dir {f_dir:.2f}; mirror loss cone {lc:.3f}; channelable ceiling {f_cap:.2f}")
        print(f"      Q_eng base {base['Q_eng']:.4f} (no-fusion {base0['Q_eng']:.4f}, fusion part "
              f"{base['Q_eng']-base0['Q_eng']:.2e}); with channeling f_ch {min(ch['f_ch'], f_cap):.2f}, eps_par "
              f"{ch['eps_par']}: {r['Q_eng']:.4f} (alpha power into beam {P_in*1e3:.3g} kW, drive multiplier "
              f"{mult:.5f}); at the ceiling, no parasitic loss: {r1['Q_eng']:.4f}")
        print(f"      channeling raises Q_eng only above {thresh:.3f} (proposer's threshold formula with corrected eta_e)")

    print("-- summary (corrected host, p-B11, Q_sci / Q_eng)")
    for name, (q, base, base0, r, r1) in rows.items():
        print(f"   {name:12s} Q_sci {q['Q_sci']:.4f}  Q_eng base {base['Q_eng']:.4f} -> channeling {r['Q_eng']:.4f} "
              f"(ceiling {r1['Q_eng']:.4f}); no-fusion {base0['Q_eng']:.4f}")


if __name__ == "__main__":
    main()
