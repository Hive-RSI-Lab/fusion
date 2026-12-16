"""Refutation of c3-electron-lag-pinch: corrected whole-plant ledger.

Run from the repo root:  .envs/sys/bin/python research/invent/c3-electron-lag-pinch/refute.py   (~2 s)

Imports the proposer's model.py unchanged and recomputes with:
  1. the driver heat split by where it lands: plasma energy -> discharge tube wall (water at ~90 C),
     circuit losses (bank ESR, switches, coil, charger) -> water at ~40 C that keeps film capacitors cool;
  2. a heat-engine efficiency set by the source temperature (Carnot x second-law fraction), not 0.10 on all;
  3. a chiller sized to the circuit heat it actually removes (no heat counted both by the ORC and the chiller);
  4. the fusion-attributable part of Q_eng reported separately (gross with fusion minus gross without);
  5. the best-case bar: inductive recovery of plasma energy plus direct conversion of the escaping
     charged products, compared with the radiation-limited ceiling.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402  (proposer's file, not edited)
from ledger import Concept, evaluate  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

T_AMB = 298.0
# second-law fraction of a kW-scale ORC: 0.3-0.45 of Carnot (Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168,
# survey of small ORC units) [extrapolated to 10 kW-scale low-temperature sources]
ETA_II = 0.35
# air-cooled chiller full-load COP ~3 (ASHRAE 90.1-2019 Table 6.8.1-3 minimum EER ~10 Btu/Wh) [measured, standard]
COP_CHILLER = 3.0
CHARGER_ETA = 0.90                  # proposer's eta_driver, kept


def eta_engine(T_source_C):
    """Heat-to-electric efficiency of a small ORC from a source at T_source_C, rejecting at 25 C."""
    T = T_source_C + 273.15
    return max(0.0, ETA_II * (1 - T_AMB / T))


def shot(p):
    """Reproduce the proposer's per-shot energies (same equations as model.run)."""
    B, Ti0, Te0 = p["B"], p["Ti0"], p["Te0"]
    beta = 1 - 0.5 * M.X_S ** 2
    n = beta * B ** 2 / (2 * M.ph.MU0) / ((Ti0 + Te0) * M.KEV)
    V = np.pi * p["r_s"] ** 2 * p["L"]
    tauE = M.tau_slough(n, p["r_s"], p["L"], p["f_tau"])
    lag = M.burn(n, Ti0, Te0, tauE)
    r_c = p["r_s"] / M.X_S
    E_field = B ** 2 / (2 * M.ph.MU0) * np.pi * r_c ** 2 * p["L"]
    W_p = lag["W0"] * V
    E_del = E_field + W_p / p["eta_form"]
    return dict(n=n, V=V, tauE=tauE, E_fus=lag["E_fus"] * V, W_p=W_p, E_field=E_field, E_del=E_del,
                Q_sci=lag["E_fus"] / lag["W0"])


def corrected(p, T_wall_C=90.0, T_circ_C=40.0, eta_wall=None, eta_circ=0.0, cop=COP_CHILLER, fusion=True):
    """eta_circ=0 (default): circuit heat is too cold for an engine and goes to a chiller; None: ORC at T_circ_C."""
    s = shot(p)
    rep = p["rep"]
    E_rec = p["eta_rec"] * s["E_field"]
    E_unrec = s["E_del"] - E_rec                       # J/shot that becomes heat
    f_wall = s["W_p"] / E_unrec                        # plasma energy -> tube wall; the rest stays in the circuit
    eta_w = eta_engine(T_wall_C) if eta_wall is None else eta_wall
    eta_c = eta_engine(T_circ_C) if eta_circ is None else eta_circ
    P_fus = s["E_fus"] * rep * 1e-6 if fusion else 0.0
    # circuit heat: unrecovered field loss + formation loss, plus the charger's own loss
    P_drv_el = E_unrec * rep / CHARGER_ETA * 1e-6      # MW electric into the charger
    P_circ = (1 - f_wall) * E_unrec * rep * 1e-6 + (1 - CHARGER_ETA) * P_drv_el
    # if a heat engine takes the circuit heat it needs no chiller; otherwise the chiller removes it
    P_chiller = 0.0 if eta_c > 0 else P_circ / cop
    bop = {k: v * 1e-3 for k, v in M.BOP_KW.items() if "chiller" not in k}
    bop["bench: chiller sized to circuit heat (COP 3)"] = P_chiller
    if eta_c > 0:
        bop["bench: heat engine on circuit heat"] = 0.0
    c = Concept(P_fus=P_fus, f_n=M.F_N_DD, M_n=1.0, E_driver_MJ=s["E_del"] * 1e-6, rep_Hz=rep, eta_driver=CHARGER_ETA,
                f_recover=E_rec / s["E_del"], driver_to_heat=f_wall, superconducting=False, R_eq=0.5, eta_th=eta_w,
                extra_recirc=bop, name="lag pinch corrected")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    gross = r["P_gross"] + eta_c * P_circ
    recirc = r["P_recirc"]
    return dict(Q_eng=gross / recirc, gross=gross, recirc=recirc, P_circ=P_circ, P_chiller=P_chiller, f_wall=f_wall,
                eta_w=eta_w, eta_c=eta_c, Q_sci=s["Q_sci"], shot=s)


def fusion_attributable(p, **kw):
    a = corrected(p, fusion=True, **kw)
    b = corrected(p, fusion=False, **kw)
    return (a["gross"] - b["gross"]) / a["recirc"]


def best_case_bar(p, eta_x=0.5, eta_dc=0.6):
    """No heat engine, zero bench BOP. Field energy recovered at eta_rec, plasma energy recovered inductively on
    expansion at eta_x [invented], charged products (D-D prompt charged share) direct-converted at eta_dc
    [invented, r1 SUMMARY range 0.5-0.7]. Q_eng = 1 needs E_fus/W_p >= (ratio (1-eta_rec) + 1/eta_form - eta_x) / (0.9 eta_dc f_ch)."""
    s = shot(p)
    ratio = s["E_field"] / s["W_p"]
    f_ch = 1 - M.F_N_DD
    return (ratio * (1 - p["eta_rec"]) + 1 / p["eta_form"] - eta_x) / (CHARGER_ETA * eta_dc * f_ch)


def coil_pressure_MPa(B):
    return B ** 2 / (2 * M.ph.MU0) * 1e-6


if __name__ == "__main__":
    print("=== proposer's numbers (model.run, unchanged)")
    prop = {k: M.run(k, p, verbose=False) for k, p in M.POINTS.items()}
    for k, v in prop.items():
        print(f"  {k:11s}: Q_eng {v['Q_eng']:.4f}  fusion-off floor {v['Q_eng_nofus']:.4f}  Q_sci {v['Q_sci']:.3e}")

    print("\n=== flaw A: heat engine efficiency set by source temperature (Carnot x 0.35, 25 C sink)")
    for T in (40, 60, 90, 120, 150):
        print(f"  source {T:3d} C: eta {eta_engine(T):.3f}")

    print("\n=== corrected ledger at the proposer's three points (wall heat at 90 C, circuit heat at 40 C -> chiller)")
    out = {}
    for k, p in M.POINTS.items():
        c = corrected(p)
        fa = fusion_attributable(p)
        out[k] = c
        s = c["shot"]
        print(f"  {k:11s}: Q_eng {c['Q_eng']:.4f} (fusion-attributable {fa:.2e})  Q_sci {c['Q_sci']:.3e}  "
              f"gross {c['gross'] * 1e3:.2f} kW, recirc {c['recirc'] * 1e3:.2f} kW, circuit heat {c['P_circ'] * 1e3:.1f} kW,"
              f" chiller {c['P_chiller'] * 1e3:.1f} kW (proposer kept 2.0), plasma-to-wall share of heat {c['f_wall']:.2f},"
              f" eta_wall {c['eta_w']:.3f}")

    nom = M.POINTS["nominal"]
    print("\n=== nominal-point range")
    lo = corrected(nom, eta_wall=0.0, eta_circ=0.0)
    hi = corrected(nom, eta_wall=0.10, eta_circ=eta_engine(40), cop=COP_CHILLER)
    print(f"  no heat engine (how a bench pinch actually runs): Q_eng {lo['Q_eng']:.4f}")
    print(f"  proposer's eta 0.10 on wall heat + ORC on 40 C circuit heat: Q_eng {hi['Q_eng']:.4f}")
    opt = corrected(M.POINTS["optimistic"], T_wall_C=150.0)
    print(f"  proposer's optimistic point, wall heat at 150 C: Q_eng {opt['Q_eng']:.4f}, Q_sci {opt['Q_sci']:.3e},"
          f" circuit heat {opt['P_circ'] * 1e3:.0f} kW needs chiller {opt['P_chiller'] * 1e3:.0f} kW")
    print(f"  any Q_eng here is bounded by eta_driver x eta_engine (heat recycling): 0.9 x {eta_engine(90):.3f}"
          f" = {0.9 * eta_engine(90):.3f}; fusion adds a fraction ~1e-5 of it")

    print("\n=== confinement upside: Slough tau_E is extrapolated (fit spans r_s ~ few cm to 0.2 m, n ~ 1e21)")
    for f in (1, 10, 100):
        s = shot(dict(nom, f_tau=f))
        print(f"  f_tau {f:4d}: tau_E {s['tauE'] * 1e6:8.1f} us, Q_sci {s['Q_sci']:.3e}")
    print(f"  radiation-limited ceiling (perfect confinement) at Ti0 = Te0 = 200 keV: {M.ceiling(1e22, 200.0, 200.0):.2f},"
          f" at Ti0 5, Te0 0.6 keV: {M.ceiling(1e22, 5.0, 0.6):.3f}")

    print("\n=== best-case bar (no heat engine, zero BOP, inductive recovery of plasma energy, direct conversion of charged products)")
    for ex, ed, ef in ((0.0, 0.6, 0.6), (0.5, 0.6, 0.6), (0.9, 0.7, 0.6), (0.9, 0.7, 0.9)):
        p = dict(nom, eta_form=ef)
        print(f"  eta_x {ex}, eta_dc {ed}, eta_form {ef}: Q_eng = 1 needs Q_sci >= {best_case_bar(p, ex, ed):.2f}")

    print("\n=== coil magnetic pressure (single-turn coil hoop stress >= this), cycles per year at 1 Hz = 3.2e7")
    for k, p in M.POINTS.items():
        print(f"  {k:11s}: B {p['B']} T -> {coil_pressure_MPa(p['B']):.0f} MPa")

    print("\nSUMMARY corrected: nominal Q_eng {:.4f} (Q_sci {:.2e}); range {:.4f} (no heat engine) to {:.4f}"
          " (upper: eta 0.10 on wall heat + ORC on circuit heat); fusion-attributable Q_eng at nominal {:.1e}".format(
              out["nominal"]["Q_eng"], out["nominal"]["Q_sci"], lo["Q_eng"], max(hi["Q_eng"], opt["Q_eng"]),
              fusion_attributable(nom)))
