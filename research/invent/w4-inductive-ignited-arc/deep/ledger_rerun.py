"""Re-run the refuter's corrected whole-plant ledger (refute.corrected) with the simulated numbers.

Replaced by simulation (transport.py runs at R0 4.40 m, the refuter's corrected size):
  - flux from breakdown to end of burn access: the model's phi_ramp = (L_int + L_ext) Ip + C mu0 R0 Ip is made
    equal to the simulated flux_at_access by choosing C; the refuter's separate burn-access flux term is set to 0
    (it is inside the simulated number);
  - flat-top loop voltage: the model's plasma resistance is scaled by one factor k so that
    R_p Ip (1 - f_NI) at R0 4.40 equals the simulated flat-top mean V_loop (k keeps the model's R0 scaling
    for the R0 scan inside model.run);
  - f_NI (bootstrap, flat-top mean), li(3), burn-access duration, fusion power, all from the simulation;
  - time-averaged flat-top ECCD from mre.py (three strategies).
Kept from the refuter: P_access 50 MW, ECCD wall-plug 0.35, CS AC loss f_perp 0.2, the plant ledger.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import model as m  # noqa: E402
import refute as rf  # noqa: E402

MU0 = 4e-7 * np.pi
R_SIM = 4.40
_orig_rp = m.plasma_resistance


def case_from_sim(s):
    li = float(s["li_flat"])
    Ip = m.ARC["Ip"] * 1e6
    a, kap = m.ARC["a"], m.ARC["kappa_a"]
    L_int, L_ext = m.inductances(R_SIM, a, kap, li)
    C = (s["flux_at_access"] - (L_int + L_ext) * Ip) / (MU0 * R_SIM * Ip)
    f_ni = float(s["fni_flat"])
    Rp_model = _orig_rp(R_SIM, a, kap, m.ARC["n_avg"], m.ARC["T_avg"], m.BASE["Zeff"])[0]
    k = s["V_flat"] / (Rp_model * Ip * (1 - f_ni))
    case = dict(m.BASE, name=s["name"], f_bs=f_ni, li=li, C_ejima=C, t_burn_access=float(s["t_access"]),
                P_fus=float(s["Pfus_flat"]), Zeff=m.BASE["Zeff"])
    return case, k, C


def q_eng(s, P_ec, eta_ec=0.35, P_access=50.0, f_perp=0.2):
    case, k, C = case_from_sim(s)
    zeff = case["Zeff"]

    def rp(R0, a, kappa, n, T_avg, Zeff, alpha_T=1.0):
        Rp, neo = _orig_rp(R0, a, kappa, n, T_avg, zeff, alpha_T)
        return Rp * k, neo

    m.plasma_resistance = rp
    rf.burn_access_flux = lambda case, **kw: (0.0, 0.0, 0.0)
    try:
        o = rf.corrected(case, P_ec=P_ec, eta_ec=eta_ec, P_access=P_access, f_perp=f_perp, label=s["name"])
    finally:
        m.plasma_resistance = _orig_rp
    o.update(k=k, C=C)
    return o


if __name__ == "__main__":
    scan = {r["name"]: r for r in json.load(open(os.path.join(HERE, "out", "scan.json")))}
    mre = json.load(open(os.path.join(HERE, "out", "mre.json")))
    nom = scan["nominal"]
    out = {}
    # check: the patched model at R0 4.40 reproduces the simulated flat-top duration
    case, k, C = case_from_sim(nom)
    print(f"nominal sim: flux to end of access {nom['flux_at_access']:.1f} Wb -> C {C:.3f} (refuter 0.45 + burn-access); "
          f"V_flat {nom['V_flat']*1e3:.2f} mV -> resistance factor k {k:.3f}; f_NI {nom['fni_flat']:.3f}, li3 "
          f"{nom['li_flat']:.3f}, t_access {nom['t_access']:.1f} s, P_fus {nom['Pfus_flat']:.0f} MW, flat-top sim "
          f"{nom['t_flat']/3600:.3f} h")

    P_od = mre["nominal"]["P_ondemand"]
    P_cf = mre["nominal"]["P_cont_full"]
    st = mre["stats_P_cont_full"]
    cases = [("no flat-top ECCD", 0.0), ("on-demand (MRE nominal)", P_od), ("continuous full suppression, nominal", P_cf),
             ("refuter's 7.5 MW", 7.5), ("continuous, scan median", st["median"]), ("continuous, scan max", st["max"])]
    print("\nNominal simulated plasma, refuter's corrected plant:")
    res = {}
    for nm, P in cases:
        o = q_eng(nom, P)
        res[nm] = dict(P_ec=P, Q=o["Q"], R0=o["R0"], t_flat_h=o["t_flat"] / 3600, duty=o["duty"], ac=o["ac"],
                       E_ec_el=o["E_ec_el"])
        print(f"  {nm:40s} P_ec {P:6.2f} MW -> Q_eng {o['Q']:.3f}  (R0 {o['R0']:.2f}, flat-top {o['t_flat']/3600:.2f} h,"
              f" duty {o['duty']:.3f}, ECCD {o['E_ec_el']:.1f} MWe avg)")
    out["nominal"] = res
    o_ref = q_eng(nom, 7.5, eta_ec=0.35)
    # P_ec at which the simulated nominal reaches the bar
    lo, hi = 0.0, 60.0
    for _ in range(25):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if q_eng(nom, mid)["Q"] > 2.0 else (lo, mid)
    print(f"  ECCD (continuous, 0.35 wall-plug) at which the simulated nominal falls to Q_eng 2.0: {hi:.1f} MW")
    out["P_ec_at_bar"] = hi
    # wall-plug sensitivity
    for eta in (0.30, 0.45):
        for nm, P in (("on-demand", P_od), ("continuous", P_cf)):
            o = q_eng(nom, P, eta_ec=eta)
            print(f"  eta_ec {eta:.2f}, {nm:10s} {P:5.2f} MW -> Q_eng {o['Q']:.3f}")
            out[f"eta{eta}_{nm}"] = o["Q"]

    print("\nAcross the transport scan (each run's own flux, V, f_NI, P_fus and its own MRE ECCD):")
    rows = {}
    for name, s in scan.items():
        if not s["t_flat"]:
            print(f"  {name:16s}: no burn (no L-H transition)")
            rows[name] = None
            continue
        sp = mre["spread"][name]
        q0 = q_eng(s, 0.0)["Q"]
        qo = q_eng(s, sp["P_ondemand"])["Q"]
        qc = q_eng(s, sp["P_cont_full"])
        rows[name] = dict(Q_noec=q0, Q_ondemand=qo, Q_cont=qc["Q"], P_od=sp["P_ondemand"], P_cf=sp["P_cont_full"],
                          R0=qc["R0"], t_flat_h=qc["t_flat"] / 3600)
        print(f"  {name:16s}: Q_eng no-ECCD {q0:.2f}  on-demand ({sp['P_ondemand']:.2f} MW) {qo:.2f}  continuous "
              f"({sp['P_cont_full']:.2f} MW) {qc['Q']:.2f}  [R0 {qc['R0']:.2f}, flat-top {qc['t_flat']/3600:.2f} h]")
    out["scan"] = rows
    uniq = [k for k, v in rows.items() if v and not (k.startswith("cf_") and "pace" not in k)
            and not k.startswith("crho")]
    for key in ("Q_ondemand", "Q_cont"):
        v = np.array([rows[k][key] for k in uniq])
        print(f"  {key:11s} over {len(uniq)} distinct burning runs: min {v.min():.2f} median {np.median(v):.2f} "
              f"max {v.max():.2f}")
        out[f"stats_{key}"] = dict(min=float(v.min()), median=float(np.median(v)), max=float(v.max()))
    json.dump(out, open(os.path.join(HERE, "out", "ledger_rerun.json"), "w"), indent=1)
