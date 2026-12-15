"""New concept [N]: RCL -- Rebound-recovering Compact-torus in a Liquid-lithium liner.

Mechanism kept alive by the round-1 critics: inductive / mechanical recovery of the
energy the plasma stores at stagnation, inside a liquid-liner chamber.

The rotating liquid-Li liner compresses a spheromak (ct_compress.py model, p = 2.1,
f_ohm = 0, measured-like scaling exponents). At stagnation the plasma holds
W_B + W_th. On rebound this pushes the liner back out; the outward liner kinetic
energy is caught by the same pistons (mechanical) or by flux coupling to the
formation coils (inductive) and returned to the store.

  r = eps_rec * [(W_B + W_th)_stag - W_alpha,stag - (W_B + W_th)_0] / E_L     (eps_rec scanned 0.5-0.9 [N])

W_alpha,stag is the part of W_th that came from alpha heating (tracked in ct_compress.py).
It is already counted as fusion heat (0.2 E_fus) in the ledger, so it must not be recovered
a second time (review issue 3). The round-1 form without the subtraction is kept as
'Q_eng_alpha_double_counted' for comparison, and a strict lower variant that removes the whole
0.2 E_fus (not only the part still in the plasma at stagnation) as 'Q_eng_strict'.

Only the energy the liner added to the plasma counts (the formation energy is not liner
drive). Shots that stall at low compression act as a lossless spring (r -> 1, no fusion);
they are reported as the zero-fusion flywheel and excluded from the 'best' pick, which
requires Q_sci >= 0.1.

r enters the round-1 ledger (recovery pays eta_rt = 0.85, recovered energy is
recycled drive, not gain). All liner energy that does not reach the plasma
(liquid compression, turbulence, Li vaporisation) ends as heat.
"""
import math
import numpy as np
from common import q_eng, qsci_needed, save, LEDGER
from ct_compress import compress, GRID, LAWS, VOL_COEF
from common import QE, MU0

EPS = [0.5, 0.7, 0.9]
ETA = [0.3, 0.5, 0.7]
F_REB = 2.0
LI_VAPOUR_KG = 95.0       # round-1 LiquidLine vapour per shot (critic number) [X round 1]
CLEAR_S = 1.0             # round-1: LINUS did not clear in 1 s; take 1 s as the minimum period [X round 1]


def r_needed(Qsci, eta):
    """Smallest r giving Q_eng = 1 at this Q_sci and driver efficiency."""
    if q_eng(1 / eta, 1.0, Qsci, 0.8, r=1.0) < 1:
        return float("nan")
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if q_eng(1 / eta, 1.0, Qsci, 0.8, r=m) >= 1:
            hi = m
        else:
            lo = m
    return hi


def main():
    keys = list(GRID)
    mesh = np.meshgrid(*[np.array(GRID[k]) for k in keys], indexing="ij")
    flat = {k: m.ravel() for k, m in zip(keys, mesh)}
    rows = []
    for law in LAWS:
        r = compress(flat["E_L"], flat["a0"], flat["n0"], flat["T0_eV"], flat["beta0"], flat["v0"], law,
                     beta_flux=flat["beta_flux"], p=2.1, f_ohm=0.0)
        ok = r["reached"]
        Q = np.where(ok, r["Q_sci_in"] * F_REB, 0.0)
        V0 = VOL_COEF * r["a0"] ** 3
        W0 = 3 * r["n0"] * r["T0"] * QE * V0 * (1 + 2.0 / 3.0 / r["beta0"])   # W_th0 + W_B0, W_B0 = (2/3) W_th0 / beta0
        Efus_in = r["Q_sci_in"] * r["E_L"]          # fusion energy released inside the compression (before rebound factor)
        rup_old = np.where(ok, np.maximum(r["WB_stag"] + r["Wth_stag"] - W0, 0) / r["E_L"], 0.0)
        rup = np.where(ok, np.maximum(r["WB_stag"] + r["Wth_stag"] - r["Walpha_stag"] - W0, 0) / r["E_L"], 0.0)
        rup_strict = np.where(ok, np.maximum(r["WB_stag"] + r["Wth_stag"] - 0.2 * Efus_in - W0, 0) / r["E_L"], 0.0)
        for eps in EPS:
            rr = np.clip(eps * rup, 0, 1)
            rr_old = np.clip(eps * rup_old, 0, 1)
            rr_strict = np.clip(eps * rup_strict, 0, 1)
            for eta in ETA:
                qe = np.array([q_eng(EL / eta, EL, q * EL, 0.8, r=x) for EL, q, x in zip(r["E_L"], Q, rr)])
                qe_old = np.array([q_eng(EL / eta, EL, q * EL, 0.8, r=x) for EL, q, x in zip(r["E_L"], Q, rr_old)])
                qe_strict = np.array([q_eng(EL / eta, EL, q * EL, 0.8, r=x) for EL, q, x in zip(r["E_L"], Q, rr_strict)])
                flywheel = float(q_eng(1 / eta, 1.0, 0.0, 0.8, r=float(eps)))
                qe_sel = np.where(Q >= 0.1, qe, -1.0)
                if (qe_sel < 0).all():
                    qe_sel = qe
                j = int(np.argmax(qe_sel))
                q0 = q_eng(r["E_L"][j] / eta, r["E_L"][j], Q[j] * r["E_L"][j], 0.8, r=0.0)
                qzf = q_eng(r["E_L"][j] / eta, r["E_L"][j], 0.0, 0.8, r=float(rr[j]))
                # plant: rep rate for 1 GW electric gross with this shot
                E_heat = LEDGER["M"] * 0.8 * Q[j] * r["E_L"][j] + 0.2 * Q[j] * r["E_L"][j] + (1 - rr[j]) * r["E_L"][j]
                E_gross = LEDGER["eta_th"] * E_heat + rr[j] * LEDGER["eta_rt"] * r["E_L"][j]
                E_net = E_gross - (r["E_L"][j] / eta / LEDGER["eta_ch"] + LEDGER["f_aux"] * LEDGER["eta_th"] * E_heat)
                rows.append(dict(law=law, eps_rec=eps, eta_drv=eta, Q_eng=float(qe[j]),
                                 Q_eng_alpha_double_counted_max=float(np.max(np.where(Q >= 0.1, qe_old, -1.0))),
                                 Q_eng_strict_max=float(np.max(np.where(Q >= 0.1, qe_strict, -1.0))),
                                 W_alpha_stag_over_E_L=float(r["Walpha_stag"][j] / r["E_L"][j]), Q_eng_flywheel_no_fusion=flywheel, Q_eng_no_recovery=float(q0),
                                 Q_eng_zero_fusion=float(qzf), Q_sci=float(Q[j]), r=float(rr[j]), r_upper=float(rup[j]),
                                 r_needed=r_needed(float(Q[j]), eta),
                                 E_L_MJ=float(r["E_L"][j] / 1e6), a0=float(r["a0"][j]), n0=float(r["n0"][j]),
                                 T0_eV=float(r["T0"][j]), beta0=float(r["beta0"][j]), v0=float(r["v0"][j]),
                                 beta_flux=float(r["beta_flux"][j]), C_stag=float(r["C_stag"][j]),
                                 T_stag_keV=float(r["T_stag_eV"][j] / 1e3),
                                 E_net_per_shot_MJ=float(E_net / 1e6),
                                 rep_Hz_for_1GWe_net=float(1e9 / E_net) if E_net > 0 else float("nan"),
                                 Li_vapour_kg_per_s=float(LI_VAPOUR_KG * 1e9 / E_net) if E_net > 0 else float("nan")))
    # needed r vs Q_sci curve, and SFS round-1 reference r >= 0.6
    curve = [dict(Q_sci=q, **{f"r_needed_eta{e}": r_needed(q, e) for e in ETA}) for q in (0.1, 0.3, 1, 2, 3, 5, 8)]
    best = {}
    for law in LAWS:
        sel = [x for x in rows if x["law"] == law]
        b = max(sel, key=lambda x: x["Q_eng"])
        mid = [x for x in sel if x["eps_rec"] == 0.7 and x["eta_drv"] == 0.3][0]
        best[law] = dict(max_Q_eng=b["Q_eng"], at=dict(eps_rec=b["eps_rec"], eta_drv=b["eta_drv"], r=b["r"],
                                                         Q_sci=b["Q_sci"], E_L_MJ=b["E_L_MJ"]),
                         Q_eng_eps0p7_eta0p3=mid["Q_eng"], r_eps0p7_eta0p3=mid["r"],
                         max_Q_eng_alpha_double_counted=max(x["Q_eng_alpha_double_counted_max"] for x in sel),
                         max_Q_eng_strict=max(x["Q_eng_strict_max"] for x in sel),
                         Q_eng_eps0p7_eta0p3_alpha_double_counted=mid["Q_eng_alpha_double_counted_max"],
                         Q_eng_no_rec_same_point=b["Q_eng_no_recovery"])
    for x in rows:
        if x["eps_rec"] == 0.7:
            print(f"{x['law']:18s} eta={x['eta_drv']} Qeng={x['Q_eng']:.3f} (no rec {x['Q_eng_no_recovery']:.3f}, zero-fus {x['Q_eng_zero_fusion']:.3f}) "
                  f"Qsci={x['Q_sci']:.3g} r={x['r']:.2f} r_need={x['r_needed']:.2f} E_L={x['E_L_MJ']:.0f} C={x['C_stag']:.1f} "
                  f"rep={x['rep_Hz_for_1GWe_net']:.3g} Hz")
    print("best:", best)
    save("new_concept.json", dict(concept="RCL rebound-recovering CT in liquid-Li liner", rows=rows,
                                  r_needed_curve=curve, best=best,
                                  Q_sci_needed_no_recovery={str(e): qsci_needed(1 / e, 0.8, 0.0) for e in ETA},
                                  assumptions=dict(eps_rec=EPS, f_reb=F_REB, p=2.1, f_ohm=0.0,
                                                   Li_vapour_kg_per_shot=LI_VAPOUR_KG, min_period_s=CLEAR_S)))


if __name__ == "__main__":
    main()
