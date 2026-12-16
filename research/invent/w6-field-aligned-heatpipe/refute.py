"""Refuter (W6 r1) for w6-field-aligned-heatpipe: the proposer's ledger chain re-run with corrections.

Imports the proposer's model.py (not edited) and re-implements its nested q_of() with the extra
channels the proposal leaves out.  Each correction is applied alone on the proposer's nominal and
then all together at pessimistic / nominal / optimistic corrected points.

Corrections (tags as in the house rules):
 C1 coverage.  f_cov 0.52 is the share of blanket neutron heat on heat pipes.  Outboard area share of an
    ARC-shaped first wall ~ (R0 + 2a/pi) / (2 R0) = 0.61 [extrapolated, thin-shell geometry]; the
    proposer's own F_PORT = 0.25 takes a quarter of the outboard toroidal length for condensers,
    leaving 0.46; outboard wall-load peaking x1.05-1.15 [extrapolated]; the divertor legs and ICRF
    launchers (Sorbom 2015, Fig. 1) sit on the outboard too.  Corrected f_cov 0.45 (0.40-0.50).
 C2 condenser gaps.  The 0.43 m port gaps (18 x 2 condensers + adiabatic walls) are counted in the
    proposer's ledger as ordinary FLiBe tank (M 1.2, TBR 1.126).  They hold TZM condensers and helium
    manifolds.  Share of neutrons into gaps = f_cov F_PORT/(1-F_PORT).  Gap M (ledger scale) 1.10
    (1.05-1.15) and gap 1-D TBR 0.4 (0.2-0.7) [invented: steel/TZM + He region with FLiBe behind].
    Share of gap neutron heat caught hot in the condensers 0.4 (0.3-0.6) [invented]: the gap is mostly
    helium manifold, so most neutrons stream through to the cold FLiBe/shield behind it.
 C3 surface heat.  f_surf 0.25 of alpha + auxiliary power on 45 % of the wall needs radiated fraction
    ~0.5 spread uniformly; with f_rad 0.3-0.5 [extrapolated, ARC-class core radiation] the share on the
    covered wall is 0.13-0.23.  Corrected f_surf 0.15 (0.10-0.20).
 C4 heat leak.  A 1 m zone at 1400 K backs onto a 900 K FLiBe tank and 900 K port walls.  The proposer's
    model has no leak term.  Radiation through a 2-shield gap ~ 20-40 kW/m2 on ~113 m2 back face plus
    the condenser/port side walls and supports: leak 5 % (3-10 %) of P_hot [invented].
 C5 tritium/helium.  ~50 g/day of tritium is bred inside sealed Li pipes at 1400 K, where Mo/TZM is
    highly permeable to hydrogen (Steward 1983, UCRL-53441, Mo permeability); the T must be drawn off
    the Li continuously (Li holds T as LiT; Veleckis et al. 1974, J. Phys. Chem. 78, 1933), so every
    pipe needs a flowing Li bleed to a cold-trap/getter loop.  Extra recirculating 4 MW (2-6) [invented].
 C6 wick physics (feasibility, not Q): the proposer checks a bank-average wick.  Nuclear heating falls
    as exp(-x/0.20 m) over 1 m depth, so the front pipes carry ~T_BZ/LAMBDA_H = 5x the mean heat per
    unit cross-section; and the flow inside a tortuous wick crosses B at the pore scale (pore Hartmann
    number ~1.3; Hartmann channel-flow factor Ha^2/(3(1 - tanh Ha/Ha)) = 1.7 on crossing segments,
    Mueller & Buehler 2001, ch. 3) -> Darcy term x1.35 [extrapolated].  The fix (graded wick share in
    the front 20 cm) costs Li volume in the best-breeding layer; folded into the TBR check, not Q.
Run from the repo root:  .envs/sys/bin/python research/invent/w6-field-aligned-heatpipe/refute.py
"""
import importlib.util
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("w6hp", os.path.join(HERE, "model.py"))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
lg = m.lg

HP, REF = m.neutronics()
M_REF = REF["M_bb"][0]
# C7 anchor: ARC's own blanket has a 1 cm Be multiplier on the outer vacuum vessel (Sorbom et al.
# FED 100 (2015) 378, sec. 5.4.3); its ledger M_n 1.2 and TBR belong to that blanket.  Matching r2
# sphere anchor: halfway between flibe90_bz100 and flibe90_bz100_Be2 [extrapolated, 1-D sphere].
with open(os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "results", "sphere_scan.json")) as _fh:
    _sc = json.load(_fh)
M_REF_BE1 = 0.5 * (_sc["flibe90_bz100"]["M_bb"][0] + _sc["flibe90_bz100_Be2"]["M_bb"][0])
TBR_REF_BE1 = 0.5 * (_sc["flibe90_bz100"]["TBR"][0] + _sc["flibe90_bz100_Be2"]["TBR"][0])
M_REF_BE2 = _sc["flibe90_bz100_Be2"]["M_bb"][0]
TBR_REF_BE2 = _sc["flibe90_bz100_Be2"]["TBR"][0]
P_SURF = (1 - 14.07 / 17.59) * 525 + 38.6
NOM = m.POINTS["nominal"]


def q(f_cov=NOM["f_cov"], T=NOM["T"], appr=NOM["appr"], dp=NOM["dp"], case=NOM["case"],
      f_surf=NOM["f_surf"], extra=NOM["extra"], leak=0.0, gap=False, M_gap=1.10, tbr_gap=0.4, gap_hot=0.4,
      eta_cold=m.ETA_COLD, m_ref=None, tbr_ref=None):
    """Proposer's q_of() chain plus leak, condenser-gap region, anchor and TBR bookkeeping."""
    m_ref = M_REF if m_ref is None else m_ref
    tbr_ref = REF["TBR"][0] if tbr_ref is None else tbr_ref
    c = HP[case]
    hot_rel, _ = m.hot_split(c)
    f_gap = f_cov * m.F_PORT / (1 - m.F_PORT) if gap else 0.0
    f_rest = 1 - f_cov - f_gap
    M_n = 1.2 * f_rest + f_cov * 1.2 * c["M_bb"][0] / m_ref + f_gap * M_gap
    cc = lg.arc_reference()
    cc.M_n = M_n
    r0 = lg.evaluate(cc)
    P_n = r0["P_n"]                       # neutron power does not depend on M_n
    P_hot = (f_cov * 1.2 * hot_rel / m_ref * P_n + f_gap * gap_hot * M_gap * P_n + f_surf * P_SURF) * (1 - leak)
    g = P_hot / r0["P_th"]
    eta_hot = m.helium_brayton(T - appr, eps=0.87, dp=dp)[0]
    cc.eta_th = g * eta_hot + (1 - g) * eta_cold
    cc.extra_recirc = {"Li purification, T/He draw-off": extra}
    r = lg.evaluate(cc)
    tbr = f_cov * c["TBR"][0] + f_gap * tbr_gap + f_rest * tbr_ref
    return dict(Q=r["Q_eng"], M_n=M_n, g=g, tbr1d=tbr, tbr3d=0.92 * tbr, f_gap=f_gap)


def wick_front(pt, front_factor, darcy_factor):
    """Wick budget of the front pipes: heat per unit cross-section x front_factor, Darcy x darcy_factor."""
    T = pt["T"]
    R_b = m.R0 + m.A_MIN + 0.05 + m.T_BZ / 2
    r_eff = m.A_MIN * math.sqrt((1 + m.KAPPA ** 2) / 2)
    B_p = m.MU0 * m.IP / (2 * math.pi * r_eff) * (m.A_MIN / (m.A_MIN + 0.05 + m.T_BZ / 2))
    L_pol = math.pi * r_eff
    A_x = L_pol * m.T_BZ
    L_tor = 2 * math.pi * R_b / m.N_PORTS * (1 - m.F_PORT) / 2
    L_eff = m.L_ADIA + (L_tor + m.L_COND) / 2
    P_n = lg.evaluate(lg.arc_reference())["P_n"]
    c = HP[pt["case"]]
    hot_rel, _ = m.hot_split(c)
    P_hot = pt["f_cov"] * 1.2 * hot_rel / M_REF * P_n + pt["f_surf"] * P_SURF
    Q_end = P_hot * 1e6 / (2 * m.N_PORTS)
    w = m.wick_return(Q_end * front_factor, A_x, L_eff, T, B_p, m.F_WICK, pt["r_c"], pt["K"], 0.0)
    dp = w["dp_darcy"] * darcy_factor + w["dp_mhd"] + w["dp_grav"]
    v = m.vapour_limits(Q_end * front_factor, m.F_VAP * A_x, T, pt["r_c"])
    return dict(margin=w["dp_cap"] / dp, darcy=w["dp_darcy"] * darcy_factor, mhd=w["dp_mhd"], cap=w["dp_cap"],
                q_vap=v["q"], q_sonic=v["q_sonic"], q_ent=v["q_ent"], Q_end=Q_end)


def main():
    print("== refute w6-field-aligned-heatpipe ==")
    base = q()
    print(f"reproduced proposer nominal: Q_eng {base['Q']:.3f} (proposer 2.065), M_n {base['M_n']:.3f}, "
          f"g {base['g']:.3f}, 3-D TBR {base['tbr3d']:.3f}")

    print("\n-- one correction at a time on the proposer nominal --")
    one = {
        "C1 f_cov 0.45": dict(f_cov=0.45),
        "C2 condenser gaps (M 1.10, 40 % hot, TBR 0.4)": dict(gap=True),
        "C3 f_surf 0.15": dict(f_surf=0.15),
        "C4 heat leak 5 %": dict(leak=0.05),
        "C5 T draw-off 4 MW": dict(extra=4.0),
        "C7 anchor ARC 1 cm Be": dict(m_ref=M_REF_BE1, tbr_ref=TBR_REF_BE1),
    }
    for lab, kw in one.items():
        r = q(**kw)
        print(f"  {lab:46s} Q_eng {r['Q']:.3f} ({r['Q'] - base['Q']:+.3f}); 3-D TBR {r['tbr3d']:.3f}")

    print("\n-- C6 front-pipe wick budget (feasibility) --")
    for lab, ff, dfac in (("bank average (proposer)", 1.0, 1.0), ("pore-scale MHD x1.35", 1.0, 1.35),
                          ("front pipes 5x heat", 5.0, 1.0), ("front 5x + pore MHD", 5.0, 1.35),
                          ("front 5x + pore MHD, wick 2.5x", 2.0, 1.35)):
        w = wick_front(NOM, ff, dfac)
        print(f"  {lab:32s} Darcy {w['darcy']:7.0f} Pa  MHD {w['mhd']:6.0f} Pa  cap {w['cap']:5.0f} Pa  "
              f"margin {w['margin']:5.2f}  vapour {w['q_vap'] / 1e6:5.2f} MW/m2 (sonic {w['q_sonic'] / 1e6:.1f})")
    print("  (last row: the front 20 cm given 2.5x the wick share, i.e. 5x heat / 2.5x wick = 2x per wick area)")

    cases = {
        "pessimistic": dict(f_cov=0.40, f_surf=0.10, leak=0.10, extra=6.0, gap=True, M_gap=1.05, tbr_gap=0.2, gap_hot=0.3,
                            m_ref=M_REF_BE2, tbr_ref=TBR_REF_BE2,
                            T=1300.0, appr=60.0, dp=0.05, case="li90_hp100_f30"),
        "nominal":     dict(f_cov=0.45, f_surf=0.15, leak=0.05, extra=4.0, gap=True, M_gap=1.10, tbr_gap=0.4,
                            m_ref=M_REF_BE1, tbr_ref=TBR_REF_BE1),
        "optimistic":  dict(f_cov=0.50, f_surf=0.20, leak=0.03, extra=2.0, gap=True, M_gap=1.15, tbr_gap=0.7, gap_hot=0.6,
                            T=1500.0, appr=40.0, dp=0.03, case="li90_hp130_f50"),
    }
    print("\n-- corrected points --")
    res = {}
    for name, kw in cases.items():
        r = q(**kw)
        res[name] = r
        print(f"  {name:12s} Q_eng {r['Q']:.3f}  M_n {r['M_n']:.3f}  g {r['g']:.3f}  gap share {r['f_gap']:.3f}  "
              f"1-D TBR {r['tbr1d']:.3f}  3-D {r['tbr3d']:.3f}")
    arc_tbr3d = 0.92 * TBR_REF_BE1
    print(f"  ARC reference (1 cm Be anchor) on the same mapping: 3-D TBR {arc_tbr3d:.3f} "
          f"(no-Be r2 tank {0.92 * REF['TBR'][0]:.3f})")

    print("\n-- what it takes to restore TBR on the corrected nominal --")
    kw = dict(cases["nominal"])
    for case in ("li90_hp100_f50", "li90_hp100_f70", "li90_hp130_f50"):
        kw["case"] = case
        r = q(**kw)
        print(f"  zone {case:16s} Q_eng {r['Q']:.3f}  3-D TBR {r['tbr3d']:.3f}")
    kw2 = dict(cases["nominal"], case="li90_hp130_f50", tbr_gap=0.7)
    r = q(**kw2)
    print(f"  TBR-restored corrected nominal (1.3 m zone, FLiBe-backed condensers, gap TBR 0.7): "
          f"Q_eng {r['Q']:.3f}, 3-D TBR {r['tbr3d']:.3f}")
    kw["case"] = "li90_hp100_f50"
    for tg in (0.2, 0.7, 1.0):
        kw["tbr_gap"] = tg
        print(f"  gap TBR {tg:.1f}: 3-D TBR {q(**kw)['tbr3d']:.3f}")

    print("\n-- corrected nominal sensitivities --")
    kw = dict(cases["nominal"])
    for T in (1300.0, 1400.0, 1500.0):
        print(f"  T_sat {T:.0f} K: Q_eng {q(**{**kw, 'T': T})['Q']:.3f}")
    for f in (0.40, 0.50, 0.55):
        print(f"  f_cov {f:.2f}: Q_eng {q(**{**kw, 'f_cov': f})['Q']:.3f}")
    eta_sco2 = m._w7.sco2_eta(900.0 - 25.0, 305.15, 0.985)
    print(f"  stacked with W7 sCO2 on the cold part: Q_eng {q(**{**kw, 'eta_cold': eta_sco2})['Q']:.3f}")
    lo, hi = 0.3, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if q(**{**kw, 'f_cov': mid})["Q"] < lg.BAR_Q_ENG else (lo, mid)
    print(f"  f_cov needed for the bar on the corrected chain: {hi:.3f}")
    print("\nsummary:", {k: round(float(v["Q"]), 3) for k, v in res.items()})


if __name__ == "__main__":
    main()
