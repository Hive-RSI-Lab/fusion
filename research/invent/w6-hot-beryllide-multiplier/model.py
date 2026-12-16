"""W6 multiplier on the ARC bar: a hot, helium-cooled Be12Ti multiplier bed in front of the FLiBe tank.

Idea.  r2/blanket-gain promoted a thick (15-20 cm) beryllium layer in front of ARC's FLiBe tank
(M_bb ~1.6).  In that layer about 40 % of all blanket heat is deposited in the multiplier itself.
This mechanism makes that layer a separate HIGH-TEMPERATURE heat source: the multiplier is the
titanium beryllide Be12Ti (melting ~1800 K, lower swelling and tritium retention than Be), as a
pebble bed in SiC/SiC canisters, cooled by helium leaving at ~1250 K into its own Brayton turbine.
The FLiBe front channel and tank stay at ARC's 800-900 K and cycle.  The neutron energy is both
multiplied and moved to a higher temperature, by the same layer.

Found on the way (neutronics.json): a pure Be12Ti bed thicker than ~15 cm starves the FLiBe of
neutrons, because the Ti in Be12Ti captures the neutrons the bed itself moderates (30 cm bed:
0.64 (n,gamma) per source neutron in the bed, TBR 0.79).  The fix is 0.5-2 % of the pebbles as
Li4SiO4 (Li-6 90 %) mixed into the bed: Li-6(n,t) out-competes Ti capture, the bed breeds,
TBR goes to 1.35-1.5, and the bed then carries ~60-70 % of the blanket heat.  The multiplier bed
has become the (hot) blanket; the FLiBe tank behind it is a cooler second breeder and shield.

Steps
 1. Neutronics (neutronics.py, OpenMC sphere with the r2 builders): M_bb, TBR, bed heat and bed
    (n,gamma) for Be12Ti beds 10-40 cm, packing 0.64 / 0.85, breeder-pebble fraction 0-20 %,
    and a pure-Be bed for comparison.
 2. Bed thermal-hydraulics: helium mass flow, Ergun pressure drop of a radial-flow bed,
    circulator power (checked against the cycle's own pressure-loss allowance).
 3. Hot cycle: the w7-sco2-flibe helium Brayton function (eps 0.87 fit to ARC's quoted points).
 4. Ledger at pessimistic / nominal / optimistic points, and the split "multiplication only"
    (bed cooled at ARC's 900 K) vs "multiplication + hot bed".
Run from the repo root:  .envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/model.py
"""
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg      # noqa: E402
import physics as ph     # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "w7sco2", os.path.join(HERE, "..", "w7-sco2-flibe", "model.py"))
_w7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_w7)
helium_brayton = _w7.helium_brayton          # same cycle model as W7 (not copied)

E_N = 14.06
ETA_COLD = 0.40                              # ARC FLiBe cycle, Sorbom et al. FED 100 (2015) 378, sec. 4
A_FW = 4 * math.pi ** 2 * 3.3 * 1.13 * math.sqrt((1 + 1.84 ** 2) / 2)   # ARC FW area, Table 1 geometry
P_SURF = (1 - 14.07 / 17.59) * 525 + 38.6


def load():
    with open(os.path.join(HERE, "neutronics.json")) as fh:
        nb = json.load(fh)
    with open(os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "results", "sphere_scan.json")) as fh:
        sc = json.load(fh)
    return nb, sc


def ergun(mdot_pa, T, p, d, eps, L):
    """Ergun (1952) pressure drop [Pa] of a packed bed, helium at T [K], p [Pa]."""
    rho = p * 4.0026e-3 / (8.314 * T)
    mu = 1.865e-5 * (T / 273.15) ** 0.7                   # He viscosity power law (Petersen 1970) [measured]
    u = mdot_pa / rho
    dpdx = (150 * mu * (1 - eps) ** 2 * u / (eps ** 3 * d ** 2)
            + 1.75 * rho * (1 - eps) * u ** 2 / (eps ** 3 * d))
    return dpdx * L, rho, u


POINTS = {
    "pessimistic": dict(case="Be12Ti_p64_30_li90_br02", f_cov=0.55, T_out=1150.0, dp=0.05, leak=0.05, extra=3.0),
    "nominal":     dict(case="Be12Ti_p64_30_li90_br01", f_cov=0.70, T_out=1250.0, dp=0.04, leak=0.03, extra=2.0),
    "optimistic":  dict(case="Be12Ti_p85_30_li90_br01", f_cov=0.85, T_out=1300.0, dp=0.035, leak=0.02, extra=1.0),
}
P_HE = 8.0e6        # helium pressure [Pa] (ARC/HCPB-class) [extrapolated]
D_PEB = 1.0e-3      # pebble diameter [m] (Be12Ti pebbles 1 mm, rotating-electrode process) [measured]
EPS_BED = 0.36      # bed void fraction (packing 0.64) [measured, HCPB beds]


REF_KEY = "flibe90_bz100"          # ledger M_n 1.2 anchored to r2 FLiBe-90 tank with no Be layer
REF_ARC = "flibe90_bz100_Be5"      # alternative anchor: ARC-like 5 cm Be in front of the tank


def plant(nb, sc, case, f_cov, T_out, dp, leak, extra, hot=True, verbose=False, ref_key=REF_KEY,
          eta_cold=ETA_COLD):
    ref = sc[ref_key]
    M_ref = ref["M_bb"][0]   # shield heat counted lost, as in r2 verdicts (M_bb)
    c = nb[case]
    h = c["heat_MeV_by_cell"]
    M_case = c["M_bb"][0]
    f_mult = h.get("mult", 0.0) / E_N           # MeV in the bed per source neutron / 14.06
    M_n = 1.2 * ((1 - f_cov) + f_cov * M_case / M_ref)
    conc = lg.arc_reference()
    conc.M_n = M_n
    P_n = lg.evaluate(conc)["P_n"]
    P_bed = f_cov * 1.2 * f_mult / M_ref * P_n
    P_hot = P_bed * (1 - leak) if hot else 0.0
    P_th = lg.evaluate(conc)["P_th"]
    g = P_hot / P_th
    TIT = T_out - 20.0
    eta_hot, PR = helium_brayton(TIT, eps=0.87, dp=dp)
    eta = g * eta_hot + (1 - g) * eta_cold
    conc.eta_th = eta
    conc.extra_recirc = {"bed He purge, T recovery": extra} if hot else {}
    tbr = f_cov * c["TBR"][0] + (1 - f_cov) * ref["TBR"][0]
    r = lg.evaluate(conc)
    if verbose:
        # bed hydraulics: heat per FW area, He flow, Ergun drop over a radial pass through the bed
        cov_area = f_cov * A_FW
        q = P_bed * 1e6 / cov_area
        # helium inlet = recuperator hot outlet of the Brayton cycle; estimate from the same cycle
        k = 0.4
        T2 = 308.0 * (1 + (PR ** k - 1) / 0.95)
        T4 = TIT * (1 - 0.95 * (1 - (PR * (1 - dp)) ** -k))
        T_in = T2 + 0.87 * (T4 - T2)
        cp = 5193.0
        mdot_pa = q / (cp * (T_out - T_in))
        t_bed = float(case.split("_")[2]) / 100.0
        dpb, rho, u = ergun(mdot_pa, 0.5 * (T_in + T_out), P_HE, D_PEB, EPS_BED, t_bed)
        mdot = mdot_pa * cov_area
        P_circ = mdot / rho * dpb / 0.85 / 1e6
        print(f"  bed: {P_bed:.0f} MW over {cov_area:.0f} m2 ({q / 1e6:.2f} MW/m2); He in {T_in:.0f} K -> out {T_out:.0f} K, "
              f"{mdot:.0f} kg/s, superficial {u:.2f} m/s, Ergun dp {dpb / 1e3:.1f} kPa over {t_bed:.2f} m, "
              f"circulator {P_circ:.2f} MW (cycle dp allowance {dp * P_HE / 1e3:.0f} kPa)")
        parts = case.split("_")
        pk = int(parts[1][1:]) / 100.0
        xb = next((int(t[2:]) / 10 ** len(t[2:]) for t in parts if t.startswith("br")), 0.0)
        v_bed = cov_area * t_bed
        m_bt = v_bed * 0.90 * pk * (1 - xb) * 2260.0 / 1e3      # t Be12Ti (2.26 g/cc)
        m_br = v_bed * 0.90 * pk * xb * 2400.0 / 1e3            # t Li4SiO4 (2.40 g/cc)
        print(f"  bed inventory: {v_bed:.0f} m3, Be12Ti {m_bt:.0f} t (Be {m_bt * 108.14 / 155.99:.0f} t), "
              f"Li4SiO4 {m_br:.2f} t (breeder fraction of pebbles {xb:.3f})")
        print(f"  M_case {M_case:.4f} vs ref {M_ref:.4f}; bed share of case heat {f_mult / M_case:.3f}; plant M_n {M_n:.3f}; "
              f"mixed 1-D TBR {tbr:.3f} (x0.92 3-D: {0.92 * tbr:.3f})")
        print(f"  hot cycle: TIT {TIT:.0f} K, eta_hot {eta_hot:.4f} (PR {PR:.2f}); P_hot {P_hot:.0f} MW of P_th {P_th:.0f}: "
              f"g {g:.3f}; plant eta_th {eta:.4f}")
    return r, dict(M_n=M_n, g=g, eta=eta, tbr=tbr)


def main():
    nb, sc = load()
    ref = sc["flibe90_bz100"]
    print("== W6 hot Be12Ti multiplier bed (He-cooled, own Brayton) in front of ARC's FLiBe tank ==")
    print(f"f_n check: physics.neutron_fraction('DT') = {ph.neutron_fraction('DT'):.4f}; ARC FW area {A_FW:.0f} m2")
    print("\n-- neutronics (OpenMC sphere, neutronics.json; r2 references) --")
    for k in ("flibe90_bz100", "flibe90_bz100_Be20", "flibe7.5_bz100_Be20"):
        v = sc[k]
        print(f"  r2 {k:22s} M_all {v['M_all'][0]:.4f}  M_bb {v['M_bb'][0]:.4f}  TBR {v['TBR'][0]:.3f}  "
              f"mult share {v['heat_MeV_by_cell'].get('mult', 0) / E_N / v['M_all'][0]:.3f}")
    for k, v in nb.items():
        h = v["heat_MeV_by_cell"]
        cm = v.get("cells", {}).get("mult", {})
        t3 = 0.92 * (0.70 * v['TBR'][0] + 0.30 * ref['TBR'][0])
        print(f"  {k:24s} M_bb {v['M_bb'][0]:.4f}  TBR {v['TBR'][0]:.3f} (3-D at f_cov 0.70: {t3:.3f}"
              f"{'' if t3 >= 1.05 else ' FAILS'})  bed {h.get('mult', 0):.2f} MeV (share "
              f"{h.get('mult', 0) / E_N / v['M_bb'][0]:.3f})  bed (n,g) {cm.get('(n,gamma)', [0])[0]:.3f}  "
              f"bed (n,t) {cm.get('H3-production', [0])[0]:.3f}  FW {h.get('fw', 0):.2f}")

    # hand check of the Ti-capture finding: thermal (2200 m/s) absorption per cm3 of pebble solid
    # Ti 6.09 b, Be-9 7.6 mb (Mughabghab, Atlas of Neutron Resonances 2006) [measured];
    # Li-6(n,t) 940 b (ENDF/B-VIII.0, Brown et al. 2018 Nucl. Data Sheets 148, 1) [measured]
    NA = 6.022e23
    n_bt = 2.26 / 155.99 * NA                               # Be12Ti formula units / cm3
    S_bt = n_bt * (6.09 + 12 * 0.0076) * 1e-24              # 1/cm
    n_l6 = 2.40 / 119.84 * NA * 4 * 0.90                    # Li-6 atoms / cm3 in Li4SiO4 (Li-6 90 %)
    S_l6 = n_l6 * 940.0 * 1e-24
    print(f"\n  thermal absorption check: Be12Ti {S_bt:.3f} /cm (Ti share {6.09 / (6.09 + 12 * 0.0076):.3f}); "
          f"Li4SiO4(90) Li-6 {S_l6:.1f} /cm")
    for xb in (0.005, 0.01, 0.02):
        r_ = xb * S_l6 / ((1 - xb) * S_bt)
        print(f"    breeder fraction {xb:.3f}: Li-6 / Be12Ti thermal absorption {r_:.2f} -> "
              f"Li-6 takes {r_ / (1 + r_):.2f} of thermal captures in the bed")
    print(f"  capture Q: Ti-48(n,g) S_n(Ti-49) 8.142 MeV (AME2020) vs Li-6(n,t) 4.783 MeV; "
          f"each capture moved from Ti to Li-6 removes {8.142 - 4.783:.2f} MeV")
    c0, c1 = nb["Be12Ti_p64_30_li90"], nb["Be12Ti_p64_30_li90_br01"]
    dng = c0["cells"]["mult"]["(n,gamma)"][0] - c1["cells"]["mult"]["(n,gamma)"][0]
    print(f"  30 cm bed, 0 -> 1 % breeder: bed (n,g) falls by {dng:.3f}/n -> {dng * (8.142 - 4.783) / E_N:.3f} "
          f"of M; FW heat falls {c0['heat_MeV_by_cell']['fw'] - c1['heat_MeV_by_cell']['fw']:.2f} MeV/n -> "
          f"{(c0['heat_MeV_by_cell']['fw'] - c1['heat_MeV_by_cell']['fw']) / E_N:.3f} of M; "
          f"total M_bb fall {c0['M_bb'][0] - c1['M_bb'][0]:.3f}")

    out = {}
    for name, pt in POINTS.items():
        print(f"\n-- {name} --")
        r_m, _ = plant(nb, sc, pt["case"], pt["f_cov"], pt["T_out"], pt["dp"], pt["leak"], pt["extra"], hot=False)
        r, d = plant(nb, sc, **pt, verbose=True)
        print(f"  multiplication only (bed at FLiBe temperature, eta 0.40): Q_eng {r_m['Q_eng']:.3f}")
        r["name"] = f"w6 hot Be12Ti bed ({name})"
        print(lg.report(r))
        out[name] = (r["Q_eng"], r_m["Q_eng"], d)

    print("\n-- sensitivity (nominal, one input at a time) --")
    nom = dict(POINTS["nominal"])

    def q(**kw):
        p = dict(nom)
        p.update(kw)
        return plant(nb, sc, **p)[0]["Q_eng"]

    for T in (1000.0, 1100.0, 1150.0, 1250.0, 1300.0):
        print(f"  He outlet {T:.0f} K: Q_eng {q(T_out=T):.3f}")
    for f in (0.3, 0.45, 0.55, 0.70, 0.85):
        print(f"  coverage {f:.2f}: Q_eng {q(f_cov=f):.3f}")
    for case in nb:
        pc = plant(nb, sc, **{**nom, "case": case})
        print(f"  neutronics case {case}: Q_eng {pc[0]['Q_eng']:.3f}  (3-D TBR {0.92 * pc[1]['tbr']:.3f}"
              f"{'' if 0.92 * pc[1]['tbr'] >= 1.05 else ' -> not a plant'})")
    print(f"  leak 10 %: Q_eng {q(leak=0.10):.3f}")
    print(f"  ledger 1.2 anchored to the ARC-like 5 cm Be case ({REF_ARC}, M_bb {sc[REF_ARC]['M_bb'][0]:.4f}) "
          f"instead of no-Be FLiBe-90: Q_eng {q(ref_key=REF_ARC):.3f} (multiplication only "
          f"{q(ref_key=REF_ARC, hot=False):.3f})")
    print("  predecessor, r2's cold Be layer inside ARC's FLiBe (multiplication only, same ledger mapping):")
    for k in ("flibe90_bz100_Be15", "flibe90_bz100_Be20"):
        for f in (0.70, 1.0):
            r0, d0 = plant(sc, sc, k, f, nom["T_out"], nom["dp"], nom["leak"], nom["extra"], hot=False)
            print(f"    {k} f_cov {f:.2f}: Q_eng {r0['Q_eng']:.3f} (M_n {d0['M_n']:.3f}, 3-D TBR {0.92 * d0['tbr']:.3f})")
    r0, d0 = plant(sc, sc, "flibe90_bz100_Be20", 0.70, nom["T_out"], nom["dp"], nom["leak"], nom["extra"])
    print(f"    same 20 cm pure-Be layer made hot (He 1250 K; Be swelling not credible there): Q_eng {r0['Q_eng']:.3f}")
    eta_sco2 = _w7.sco2_eta(900.0 - 25.0, 305.15, 0.985)     # w7-sco2-flibe nominal on the FLiBe part
    print(f"  stacked with W7 sCO2 on the FLiBe part (eta_cold {eta_sco2:.4f}): Q_eng {q(eta_cold=eta_sco2):.3f}; "
          f"multiplication only on sCO2 {q(eta_cold=eta_sco2, hot=False):.3f}")
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if q(f_cov=mid) < lg.BAR_Q_ENG else (lo, mid)
    print(f"  coverage needed for Q_eng = {lg.BAR_Q_ENG} at nominal: {hi:.3f}")
    print("\nsummary (Q_eng hot, Q_eng multiplication only):",
          {k: (round(float(v[0]), 3), round(float(v[1]), 3)) for k, v in out.items()})


if __name__ == "__main__":
    main()
