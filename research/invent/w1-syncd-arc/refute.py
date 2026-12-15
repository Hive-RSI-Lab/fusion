"""Refutation of partial synchrotron current drive from a blazed wall (W1, round r1).

Main correction: the proposal holds the mean wall reflectance sigma0 fixed while it creates an
asymmetry delta_sigma. But sigma_+ cannot exceed the best reflectance the same metal wall reaches
with its openings (sigma_max), because a passive grating cannot reflect more than a polished
facet of the same metal. So the honest comparison is against the symmetric wall at sigma_max (the
mirror), and any asymmetry costs sigma0 = sigma_max - delta_sigma/2, i.e. extra net synchrotron
loss that ICRF must replace. Second correction: gamma_sy for broadband, broad-angle photons.
Imports the proposer's model.py (unchanged).
Run from repo root:  .envs/sys/bin/python research/invent/w1-syncd-arc/refute.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m  # noqa: E402
from ledger import BAR_Q_ENG  # noqa: E402

N20R = (m.NE_AVG / 1e20) * m.R0
P_BASE = m.p_syn(0.8)        # proposer's baseline wall


def q_wall(sigma_max, dsig, gamma, base=0.8):
    """Wall with sigma_+ = sigma_max, sigma_- = sigma_max - dsig. Returns Q_eng, I_sy, P_dir, sigma0."""
    s0 = sigma_max - dsig / 2
    Pnet = m.p_syn(s0)
    D = dsig / (1 - s0)
    Pdir = 0.5 * D * Pnet                    # = dsig/2 * P_incident, proposer's definition
    I = gamma * Pdir / N20R
    r = m.plant(I, m.p_syn(base) - Pnet)[0]
    return r["Q_eng"], I, Pdir, s0


def best(sigma_max, gamma):
    grid = np.linspace(0, min(2 * (sigma_max - 0.3), 0.6), 601)
    qs = [q_wall(sigma_max, d, gamma)[0] for d in grid]
    i = int(np.argmax(qs))
    return grid[i], qs[i], qs[0]


if __name__ == "__main__":
    q_arc = m.evaluate(m.arc_reference())["Q_eng"]
    print(f"ARC Q_eng {q_arc:.3f}; bar {BAR_Q_ENG}; P_syn(0.8) {P_BASE:.1f} MW")

    # ---- flaw 1: marginal cost of asymmetry (Albajar sqrt(1-R) form)
    # P = k sqrt(1-s); dP/ds = -P/(2(1-s)); P_inc = P/(1-s); d(P_dir)/d(dsig) = P_inc/2
    # -> d(P_net)/d(P_dir) = (P/(2(1-s)) * 1/2) / (P_inc/2) = 1/2 at the margin
    val_dir = lambda g: g / N20R / m.MA_PER_MW_LH * (1 / m.ETA_LH - 1 / m.ETA_IC)  # MWe per MW directed
    cost_dir = 0.5 / m.ETA_IC                                                  # MWe per MW directed
    print("\nflaw 1: each MW of directed power costs 0.5 MW of extra net synchrotron loss at the margin")
    print(f"    cost {cost_dir:.2f} MWe per directed MW (ICRF at 0.70); value per directed MW: "
          + ", ".join(f"gamma {g}: {val_dir(g):.2f}" for g in (0.05, 0.1, 0.15, 0.25, 0.4)))
    g_be = cost_dir / val_dir(1.0)
    print(f"    break-even gamma_sy {g_be:.2f} (1e20 A/W/m^2) just to beat the symmetric mirror")

    # ---- flaw 2: proposer's points need sigma_+ above any metal wall with openings
    print("\nflaw 2: sigma_+ implied by the proposer's points (sigma0 + dsig/2, dsig = D (1 - sigma0))")
    for lab, s0, D in (("pessimistic", 0.9, 0.5), ("nominal", 0.8, 1.0), ("optimistic", 0.6, 2.0),
                       ("stack nominal", 0.96, 1.0), ("stack optimistic", 0.98, 2.0)):
        ds = D * (1 - s0)
        print(f"    {lab:16s}: sigma_+ {s0 + ds / 2:.3f}, sigma_- {s0 - ds / 2:.3f}")
    print("    corrected sigma_max of a real wall (w1-thz-mirror-wall/refute.py): ~0.88 (conventional-R_w branch) "
          "to ~0.93-0.96 (bare-metal branch); sigma_+ = 1.00 is a lossless, hole-free facet")

    # ---- flaw 3: gamma_sy
    # ECCD gamma20 ~0.2-0.3 is for a narrow beam at optimised N_par ~0.3-0.5 absorbed at 20-30 keV
    # (ITER Physics Basis ch.6, Gormezano et al. NF 47 (2007) S285) [measured/modelled for beams].
    # Wall-returned synchrotron light is broadband (harmonics 2-10) and spread over all N_par in
    # [-1, 1]: the angle-average of the Fisch-Boozer efficiency over a cosine-weighted cone is about half
    # the optimum, and the optically thick low harmonics deposit in the outer half radius where T is
    # lower and trapped-electron (Ohkawa) counter-drive subtracts. [invented estimate: 0.10, range 0.05-0.25]
    G = {"pessimistic": 0.05, "nominal": 0.10, "optimistic": 0.25}
    SMAX = {"pessimistic": 0.88, "nominal": 0.93, "optimistic": 0.96}

    print("\ncorrected: best asymmetry dsig on a wall capped at sigma_max (0 = plain mirror)")
    print("   sigma_max  gamma   best dsig  Q(best)  Q(mirror)  SyCD adds")
    for smax in (0.88, 0.93, 0.96):
        for g in (0.05, 0.10, 0.25, 0.40):
            d, qb, q0 = best(smax, g)
            print(f"     {smax:.2f}    {g:.2f}     {d:.3f}    {qb:.3f}    {q0:.3f}     {qb - q0:+.4f}")

    print("\nproposer framing kept (sigma0 0.8 held, as if asymmetry were free) but sigma_+ capped and gamma corrected:")
    res = {}
    for k in ("pessimistic", "nominal", "optimistic"):
        smax, g = SMAX[k], G[k]
        dsig = 2 * (smax - 0.8)                 # sigma_+ = smax, sigma0 = 0.8
        Pnet, Pdir, I = m.sycd(0.8, dsig / 0.2, g)
        q_free = m.plant(I)[0]["Q_eng"]
        q_mirror_same_wall = m.plant(0.0, P_BASE - m.p_syn(smax))[0]["Q_eng"]
        d, qb, q0 = best(smax, g)
        res[k] = (q_free, q_mirror_same_wall, qb)
        print(f"    {k:11s}: sigma_+ {smax}, sigma_- {0.8 - dsig / 2:.2f}, gamma {g}: I_sy {I:.2f} MA, Q {q_free:.3f}; "
              f"same wall used as a mirror {q_mirror_same_wall:.3f}; best mix {qb:.3f} (dsig {d:.3f})")
    print("\nnet value of the SyCD idea = best mix - mirror:")
    for k, (qf, qm, qb) in res.items():
        print(f"    {k:11s}: {qb - qm:+.4f}")
    print(f"\nSUMMARY corrected Q_eng (SyCD standalone, sigma0 0.8) nominal {res['nominal'][0]:.3f} "
          f"low {res['pessimistic'][0]:.3f} high {res['optimistic'][0]:.3f}; "
          f"dominated by the mirror use of the same wall in every case with gamma < {g_be:.2f}")
