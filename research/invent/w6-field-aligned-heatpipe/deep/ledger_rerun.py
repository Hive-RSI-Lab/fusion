"""W6 deep simulation: the refuter's ledger chain (refute.q) re-run with the OpenMC sector numbers.

What changes against refute.py: the neutronics.  refute.q() takes M_n, the hot share and the TBR from
1-D spheres plus invented condenser-gap numbers (M_gap 1.10, tbr_gap 0.4, gap_hot 0.4) and a coverage
f_cov.  Here every one of those comes from the 3-D 20-degree sector (deep/sector.py, results/*.json):

  * Normalisation [extrapolated]: the ARC sector (arc_ref, same source, same inboard, ARC outboard)
    is the ledger's ARC plant, M_n 1.2 (ledger.py default, Sorbom et al. FED 100 (2015) 378).  Every
    heat-pipe case is scaled by the same factor 1.2 / E_arc, E = all tallied heat except the coil.
        M_n      = 1.2 * E_case / E_arc
        P_hot_n  = 1.2 * E_hot / E_arc * P_n        hot = hp_fw + hp_front + hp_rest + gap_adia + gap_cond
    Cold (ETA_COLD 0.40, FLiBe/He loop): hp_back, gap_man, gap_flibe, tank, arc_fw, arc_back, div,
    shield.  Coil groups ("coil", "coil_gapzone") are not blanket heat (excluded from E).
  * Coil nuclear heat -> cryoplant [extrapolated]: the ledger already carries f_coil_nuc * P_n (3.3e-5,
    ARC Table 4, 14 kW; the arc_ref sector gives 13.3 kW, a check).  The excess of the case over that,
    (coil_MW - f_coil_nuc P_n), is lifted at the ledger's own 20 K Carnot cost ww = (T_amb - T_cold) /
    T_cold / f_carnot = 70 W/W (plant.Assumptions) and added as an extra_recirc channel.  coil_mode
    "all" counts the whole axisymmetric coil shell; "ngap" leaves out the shell behind the port gap
    (|y| < 21.5 cm), since real ports sit between TF legs; "none" is the pre-coil ledger, for comparison.
  * TBR: absolute sector TBR, and ARC-normalised  TBR_eq = 1.085 * TBR_case / TBR_arc, where 1.085 =
    0.92 x 1.179 is the ledger's ARC anchor used by refute.py (sphere TBR_REF_BE1 x 0.92 3-D factor).
  * f_cov_sim = (hp_fw + hp_front + hp_rest + hp_back heat) / E_case (share of blanket heat on pipes).
  * Not from the sector (kept from the refuter, tags there): f_surf (0.15; 0.10-0.20 [extrapolated]),
    leak 5 % (3-10 %) [invented], extra recirc 4 MW (2-6) [invented], T 1400 K, approach 50 K, dp 0.04,
    helium_brayton eps 0.87 (model.py).
Run from the repo root:  .envs/sys/bin/python research/invent/w6-field-aligned-heatpipe/deep/ledger_rerun.py
"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
W6 = os.path.dirname(HERE)
_spec = importlib.util.spec_from_file_location("w6ref", os.path.join(W6, "refute.py"))
r = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r)
m, lg = r.m, r.lg
from plant import Assumptions  # noqa: E402  (ledger puts reactor/ on the path)
ASM = Assumptions()
WW = (ASM.T_amb - ASM.T_cold) / ASM.T_cold / ASM.f_carnot

HOT = ("hp_fw", "hp_front", "hp_rest", "gap_adia", "gap_cond")
COLD = ("hp_back", "gap_man", "gap_flibe", "tank", "arc_fw", "arc_back", "div", "shield", "other")
PIPE = ("hp_fw", "hp_front", "hp_rest", "hp_back")
ARC_TBR_ANCHOR = 0.92 * r.TBR_REF_BE1            # 1.085, refute.py / critique C7
POINTS = {  # f_surf, leak, extra recirc MW
    "pessimistic": (0.10, 0.10, 6.0),
    "nominal": (0.15, 0.05, 4.0),
    "optimistic": (0.20, 0.03, 2.0),
}


def load(case):
    f = os.path.join(HERE, "results", case + ".json")
    return json.load(open(f)) if os.path.exists(f) else None


def heat(d, keys):
    return sum(d["groups"].get(k, {}).get("heat_MeV", 0.0) for k in keys)


def coil_MeV(d, mode):
    if mode == "none":
        return None
    keys = [k for k in d["groups"] if k.startswith("coil") and (mode == "all" or k == "coil")]
    return heat(d, keys)


def ledger(d, arc, f_surf, leak, extra, T=1400.0, appr=50.0, dp=0.04, verbose=False, coil_mode="all"):
    E_arc = sum(v["heat_MeV"] for k, v in arc["groups"].items() if not k.startswith("coil"))
    E = sum(v["heat_MeV"] for k, v in d["groups"].items() if not k.startswith("coil"))
    E_hot = heat(d, HOT)
    M_n = 1.2 * E / E_arc
    cc = lg.arc_reference()
    cc.M_n = M_n
    r0 = lg.evaluate(cc)
    P_n = r0["P_n"]
    P_hot_n = 1.2 * E_hot / E_arc * P_n
    P_surf_hot = f_surf * r.P_SURF
    P_leak = leak * (P_hot_n + P_surf_hot)
    P_hot = P_hot_n + P_surf_hot - P_leak
    g = P_hot / r0["P_th"]
    eta_hot = m.helium_brayton(T - appr, eps=0.87, dp=dp)[0]
    cc.eta_th = g * eta_hot + (1 - g) * m.ETA_COLD
    cc.extra_recirc = {"Li purification, T/He draw-off": extra}
    s = 1.2 / E_arc * P_n                      # MW per MeV/source neutron
    cm = coil_MeV(d, coil_mode)
    P_coil = 0.0 if cm is None else cm * s
    P_coil_cryo = 0.0 if cm is None else max(0.0, P_coil - ASM.f_coil_nuc * P_n) * WW
    if P_coil_cryo:
        cc.extra_recirc["coil nuclear heat above ARC, 20 K cryo"] = P_coil_cryo
    res = lg.evaluate(cc)
    tbr = d["TBR"][0]
    out = dict(Q=res["Q_eng"], M_n=M_n, g=g, eta_hot=eta_hot, eta_th=cc.eta_th, P_hot=P_hot,
               TBR_abs=tbr, TBR_sd=d["TBR"][1], TBR_eq=ARC_TBR_ANCHOR * tbr / arc["TBR"][0],
               f_cov_sim=heat(d, PIPE) / E, f_gap_sim=heat(d, ("gap_adia", "gap_cond", "gap_man", "gap_flibe")) / E,
               P_net=res["P_net"], P_gross=res["P_gross"], P_recirc=res["P_recirc"],
               P_coil_MW=P_coil, P_coil_cryo=P_coil_cryo, coil_mode=coil_mode)
    if verbose:
        print(f"   energy channels (MW), P_fus {res['P_fus']:.1f}, P_n {P_n:.1f}, alpha {res['P_fus'] - P_n:.1f},"
              f" aux heating {cc.P_heat:.1f}; ledger scale {s:.2f} MW per MeV/n")
        for k in HOT:
            print(f"     hot   {k:10s} {heat(d, (k,)) * s:7.1f}")
        print(f"     hot   surface    {P_surf_hot:7.1f}   (f_surf {f_surf} of {r.P_SURF:.1f})")
        print(f"     leak  hot->cold  {-P_leak:7.1f}")
        for k in COLD:
            if heat(d, (k,)):
                print(f"     cold  {k:10s} {heat(d, (k,)) * s:7.1f}")
        print(f"     cold  surface    {(1 - f_surf) * r.P_SURF:7.1f}")
        print(f"     cold  leak in    {P_leak:7.1f}")
        print(f"     cold  pump heat  {res['P_th'] - (M_n * P_n + r.P_SURF):7.1f}")
        for k in sorted(k for k in d["groups"] if k.startswith("coil")):
            print(f"     coil  {k:12s} {heat(d, (k,)) * s:7.3f} MW nuclear at 20 K  (ledger base f_coil_nuc P_n"
                  f" {ASM.f_coil_nuc * P_n:.4f} MW)")
        print(f"     coil  cryo extra ({coil_mode}) {P_coil_cryo:7.1f} MW electric at {WW:.0f} W/W")
        tot = M_n * P_n + r.P_SURF
        print(f"     P_th {res['P_th']:.1f} (blanket {M_n * P_n:.1f} + surface {r.P_SURF:.1f} + pump heat);"
              f" hot {P_hot:.1f} at eta {eta_hot:.3f}, cold {res['P_th'] - P_hot:.1f} at eta {m.ETA_COLD}")
        print(f"     gross {res['P_gross']:.1f}; loads " + ", ".join(f"{k} {v:.1f}" for k, v in res["loads"].items() if v)
              + f"; recirc {res['P_recirc']:.1f}; net {res['P_net']:.1f}; check blanket+surface {tot:.1f}")
        out["loads"] = res["loads"]
    return out


def main():
    arc = load("arc_ref")
    if arc is None:
        raise SystemExit("results/arc_ref.json missing: run sector.py arc_ref first")
    print(f"arc_ref sector: TBR {arc['TBR'][0]:.4f} +- {arc['TBR'][1]:.4f}, E {arc['E_all_MeV']:.3f} MeV/n "
          f"-> ARC-normalised anchor {ARC_TBR_ANCHOR:.4f}")
    base = r.q()
    corr = r.q(f_cov=0.45, f_surf=0.15, leak=0.05, extra=4, gap=True, m_ref=r.M_REF_BE1, tbr_ref=r.TBR_REF_BE1)
    print(f"proposer chain (refute.q default): Q {base['Q']:.3f}, TBR3d {base['tbr3d']:.3f};"
          f"  refuter corrected nominal: Q {corr['Q']:.3f}, TBR3d {corr['tbr3d']:.3f}")
    allres = {"arc_ref": dict(TBR=arc["TBR"]), "refuter": dict(proposer=base, corrected=corr)}
    for case in ("hp100_nogap", "hp100_gapHe", "hp100_gapFLiBe", "hp130_gapHe", "hp130_gapFLiBe",
                 "hp130_gapFLiBe_r300", "hp100_gapFLiBe_graded", "hp130_gapFLiBe_graded"):
        d = load(case)
        if d is None:
            continue
        print(f"\n== {case} ({d['particles']} particles): TBR {d['TBR'][0]:.4f} +- {d['TBR'][1]:.4f}")
        allres[case] = {}
        for lab, (fs, lk, ex) in POINTS.items():
            o = ledger(d, arc, fs, lk, ex, verbose=(lab == "nominal"))
            allres[case][lab] = o
            print(f"  {lab:11s} Q_eng {o['Q']:.3f}  M_n {o['M_n']:.3f}  hot share {o['g']:.3f}  eta_th {o['eta_th']:.3f}"
                  f"  TBR_eq {o['TBR_eq']:.3f}  f_cov_sim {o['f_cov_sim']:.3f}  f_gap_sim {o['f_gap_sim']:.3f}"
                  f"  coil {o['P_coil_MW']:.3f} MW -> cryo {o['P_coil_cryo']:.1f} MW")
            for cmode in ("ngap", "none"):
                o2 = ledger(d, arc, fs, lk, ex, coil_mode=cmode)
                allres[case][lab + "_coil_" + cmode] = o2
                print(f"  {'':11s} coil_mode {cmode:4s}: Q_eng {o2['Q']:.3f}  (coil {o2['P_coil_MW']:.3f} MW"
                      f" -> cryo {o2['P_coil_cryo']:.1f} MW)")
    with open(os.path.join(HERE, "results", "ledger_rerun.json"), "w") as f:
        json.dump(allres, f, indent=1, default=float)
    print("\nwrote results/ledger_rerun.json")


if __name__ == "__main__":
    main()
