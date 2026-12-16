"""Refutation of W3 polarized fuel behind an opaque (flowing-Li) edge (round r1).

Imports the proposer's model.py unchanged and reproduces its numbers first. Then:

  K0 ceiling. Edge physics can only remove the dilution (1 - f_r)^2. With f_r = 0 and every
     polarizer, Li and processing cost set to zero, Q_eng is bounded by the source polarization.
  K1 power exhaust. A low-recycling (R ~ 0.5) divertor cannot also be a detached, high-recycling
     divertor, and ARC needs detachment for ~100 MW across the separatrix at R0 = 3.3 m. Here the
     Li is on the main-chamber wall only; the divertor stays high-recycling and screened.
     Two-chamber particle balance [invented form, same spirit as the proposer's]:
        a = f_div R_div eta_div + (1 - f_div) R_m eta_m      (lost ion returns to the core)
        b = f_div R_div (1 - eta_div) + (1 - f_div) R_m (1 - eta_m)   (back to the SOL)
        f_r = a / (1 - b)
  K2 lithium in the core dilutes the fuel at fixed pressure: n_Li/n_e = f_Li [invented].
  K3 pellet fuelling efficiency eta_pel < 1 raises pellet throughput, polarizer tritium hold-up
     and processing by 1/eta_pel [invented, HFS pellets].

Run from the repo root (under a second):
    .envs/sys/bin/python research/invent/w3-polarized-opaque-edge/refute.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m    # noqa: E402
import ledger as lg  # noqa: E402

F_DT, F_ION = 0.85, 0.90     # same fuel and ion fractions as w3-gamow-channel/model.py [invented there]


def q_of_gain(G, extra=None):
    arc = lg.arc_reference()
    return lg.evaluate(lg.Concept(P_fus=m.P_FUS_ARC * G, P_heat=arc.P_heat, eta_heat=arc.eta_heat,
                                  R_eq=arc.R_eq, extra_recirc=extra or {}))["Q_eng"]


def f_r_two(f_div, R_div, eta_div, R_m, eta_m):
    a = f_div * R_div * eta_div + (1 - f_div) * R_m * eta_m
    b = f_div * R_div * (1 - eta_div) + (1 - f_div) * R_m * (1 - eta_m)
    return a / (1 - b)


def li_dilution(f_li):
    """P_fus factor at fixed total pressure when Li (Z=3) displaces fuel: three fuel ions per Li
    ion at fixed n_e, and two fewer ions per Li in the pressure, so n_e rises slightly."""
    return ((F_DT - 3 * f_li) / F_DT) ** 2 * ((1 + F_ION) / (1 + F_ION - 2 * f_li)) ** 2


def corrected(pt, li, verbose=True, tag=""):
    R_m = pt["R_li"] if li else pt["R_wall"]
    f_r = f_r_two(pt["f_div"], pt["R_div"], pt["eta_div"], R_m, pt["eta_m"])
    f_r_wall = f_r_two(pt["f_div"], pt["R_div"], pt["eta_div"], pt["R_wall"], pt["eta_m"])
    G_pol, PD, PT = m.polarized_gain(pt["P_D0"], pt["P_T0"], pt["d_abl"], pt["d_pl"], f_r)
    dil = li_dilution(pt["f_li"]) if li else 1.0
    G = G_pol * dil
    P_fus = m.P_FUS_ARC * G
    burn = P_fus * 1e6 / (17.59 * m.ph.MEV)
    proc_ratio = (1 - f_r) / (1 - f_r_wall)
    TBE = pt["TBE"] * pt["eta_pel"] / proc_ratio          # tritium burned / tritium injected
    T_feed = burn / TBE * m.M_T_G / 6.022e23
    T_hold = T_feed * pt["dwell_s"]
    q_cold = T_hold * m.T_DECAY_W_PER_G + pt["q_static_W"]
    extra = {"polarizer refrigeration": q_cold * pt["W_per_W_1K"] / 1e6,
             "DNP microwaves + magnet": pt["P_dnp_kW"] / 1e3 / 0.3 + 0.1}
    asm_fuel = 15.2 / 2000 * P_fus
    # processing scales with total pellet throughput: (proc_ratio / eta_pel) against the ordinary
    # wall with perfect pellets; the proposer's ordinary-wall case had none of this
    extra["extra fuel processing"] = asm_fuel * (proc_ratio / pt["eta_pel"] - 1) * pt["proc_share"]
    if li:
        extra["Li loop pumps + extraction"] = pt["P_li_MW"]
    Q = q_of_gain(G, extra)
    if verbose:
        print(f"   {tag:30s} f_r {f_r:.3f}  P_D {PD:.3f} P_T {PT:.3f}  gain_pol {G_pol:.3f}  Li dilution {dil:.3f}"
              f"  G {G:.3f}  T in polarizer {T_hold:.0f} g  extra {sum(extra.values()):.1f} MW  -> Q_eng {Q:.2f}")
    return Q, G, f_r


CORR = {
    # polarization and cost columns are the proposer's own points; edge and new terms are mine
    "low": {**m.POINTS["pessimistic"], "f_div": 0.85, "R_div": 0.99, "eta_div": 0.02, "eta_m": 0.2,
            "R_wall": 0.99, "R_li": 0.8, "f_li": 0.01, "eta_pel": 0.5},
    "nominal": {**m.POINTS["nominal"], "f_div": 0.85, "R_div": 0.99, "eta_div": 0.02, "eta_m": 0.2,
                "R_wall": 0.99, "R_li": 0.5, "f_li": 0.003, "eta_pel": 0.7},
    "high": {**m.POINTS["optimistic"], "f_div": 0.8, "R_div": 0.99, "eta_div": 0.01, "eta_m": 0.2,
             "R_wall": 0.99, "R_li": 0.2, "f_li": 0.001, "eta_pel": 0.9},
}


def main():
    print(f"ARC V0 Q_eng {q_of_gain(1.0):.2f}, bar 2.0")
    print()
    print("0. Proposer reproduced (Li edge):", ", ".join(
        f"{k} {m.evaluate(p, True, verbose=False)[0]['Q_eng']:.2f}" for k, p in m.POINTS.items()))
    print("   Proposer reproduced (ordinary wall):", ", ".join(
        f"{k} {m.evaluate(p, False, verbose=False)[0]['Q_eng']:.2f}" for k, p in m.POINTS.items()))
    print()
    print("K0. Ceiling: f_r = 0, no Li, no polarizer, no processing cost (pure reactivity gain)")
    for k, p in m.POINTS.items():
        G, PD, PT = m.polarized_gain(p["P_D0"], p["P_T0"], p["d_abl"], p["d_pl"], 0.0)
        print(f"   {k:12s} P_D0 {p['P_D0']} P_T0 {p['P_T0']} -> core P_D P_T {PD*PT:.3f}, G {G:.3f}, Q_eng {q_of_gain(G):.2f}")
    print("   Bar needs G 1.137 (core P_D P_T >= 0.274). Measured best: P_D ~0.4 in HD at 12 mK, 15 T"
          " (Sandorfi arXiv:1703.06165); no P_T in solid DT is measured.")
    print("   r1 multiplier band x1.04-1.08 (ordinary wall) ->",
          f"Q_eng {q_of_gain(1.04):.2f}-{q_of_gain(1.08):.2f}")
    print()
    print("K1. Two-chamber edge, proposer nominal otherwise (no K2, K3):")
    nom = {**CORR["nominal"], "f_li": 0.0, "eta_pel": 1.0}
    corrected(nom, False, tag="ordinary wall")
    corrected(nom, True, tag="Li on main chamber only")
    print(f"   proposer's single-chamber Li case (divertor at R 0.5 too) needs an attached hot divertor;"
          f" P_sep ~ {0.2*567 + 38.6 - 30:.0f} MW at R0 3.3 m (P_sep/R ~ {(0.2*567 + 38.6 - 30)/3.3:.0f} MW/m)")
    print()
    print("K2. Li dilution factor on P_fus:", ", ".join(f"f_Li {f}: {li_dilution(f):.3f}" for f in (0.001, 0.003, 0.01)))
    print()
    print("K3. Pellet fuelling efficiency (nominal, Li main chamber, f_Li 0):")
    for e in (1.0, 0.7, 0.5):
        corrected({**nom, "eta_pel": e}, True, tag=f"eta_pel {e}")
    print()
    print("Corrected points (all corrections):")
    res = {}
    for k, p in CORR.items():
        print(f" {k}")
        qw = corrected(p, False, tag="ordinary wall")[0]
        ql = corrected(p, True, tag="Li main chamber")[0]
        res[k] = (ql, qw)
    print()
    print("Kill line on the corrected nominal (Li main chamber): source P_D0 P_T0 needed for 2.0")
    for pd, ptt in ((0.4, 0.6), (0.6, 0.8), (0.8, 0.9), (1.0, 1.0)):
        q = corrected({**CORR["nominal"], "P_D0": pd, "P_T0": ptt}, True, verbose=False)[0]
        q0 = corrected({**CORR["nominal"], "P_D0": pd, "P_T0": ptt}, False, verbose=False)[0]
        print(f"   P_D0 {pd} P_T0 {ptt}: Li edge {q:.2f}, ordinary wall {q0:.2f}")
    print()
    print("SUMMARY corrected Q_eng (mechanism, Li edge):",
          "  ".join(f"{k} {v[0]:.2f}" for k, v in res.items()),
          "| ordinary wall:", "  ".join(f"{k} {v[1]:.2f}" for k, v in res.items()),
          "| proposer Li 1.27/1.77/2.06")


if __name__ == "__main__":
    main()
