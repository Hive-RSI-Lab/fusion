"""W7 multiplier on the ARC bar: recompression supercritical-CO2 Brayton on ARC's own FLiBe loop.

ARC keeps its FLiBe tank at 800 K in / 900 K out (Sorbom et al. 2015, sec. 4) and converts that heat
with a "simple, non-ideal" helium Brayton cycle at ~40 %. This model asks how much a better cycle on the
SAME heat source buys, without touching the blanket, the plasma or the magnets.

Steps
 1. Ideal-gas helium Brayton from first principles (gamma 5/3, 95 % turbomachines as ARC assumes,
    recuperator effectiveness eps, 3 % pressure loss).  Fit eps to ARC's own three quoted points
    (900 K ~40 %, 1100 K ~46 %, 1200 K ~50 %) to see what ARC's 0.40 actually assumes.
 2. Recompression sCO2 efficiency anchored to Dostal, Driscoll, Hejzlar 2004 (MIT-ANP-TR-100):
    45.3 % at 550 C turbine inlet and "close to 50 %" for the 650 C advanced design, both with
    32 C compressor inlet.  Linear in turbine inlet temperature (TIT) between the anchors; a
    compressor-inlet (CIT) penalty that scales the Carnot factor; a generator efficiency.
 3. Salt-freezing check on the sCO2 heater: FLiBe freezes at 732 K; the CO2 enters the salt heater
    at roughly the turbine outlet temperature minus the recuperator approach.
 4. Ledger: eta_th replaced, plus the extra loop pump in the case with an intermediate loop.
Run from the repo root:  .envs/sys/bin/python research/invent/w7-sco2-flibe/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg   # noqa: E402

T_FLIBE_OUT, T_FLIBE_IN, T_FREEZE = 900.0, 800.0, 732.0   # K; Sorbom 2015 sec 4; FLiBe mp 459 C


def helium_brayton(TIT, CIT=308.0, ec=0.95, et=0.95, eps=0.90, dp=0.03, intercool=False):
    """Best efficiency over pressure ratio of a recuperated ideal-gas helium Brayton cycle."""
    k = 0.4
    best = (0.0, 0.0)
    for r in np.linspace(1.2, 8.0, 1200):
        if intercool:
            T2 = CIT * (1 + (np.sqrt(r) ** k - 1) / ec)
            wc = 2 * (T2 - CIT)
        else:
            T2 = CIT * (1 + (r ** k - 1) / ec)
            wc = T2 - CIT
        T4 = TIT * (1 - et * (1 - (r * (1 - dp)) ** -k))
        Tin = T2 + eps * max(T4 - T2, 0.0)
        eta = ((TIT - T4) - wc) / (TIT - Tin)
        if eta > best[0]:
            best = (eta, r)
    return best


# Dostal 2004 anchors (recompression, 20 MPa, CIT 32 C)
D_T1, D_E1 = 823.15, 0.453     # 550 C, 45.3 %
D_T2, D_E2 = 923.15, 0.495     # 650 C, "close to 50 %": 49.5 % taken
D_CIT = 305.15


def sco2_eta(TIT, CIT, gen, cit_mult=1.0):
    eta = D_E1 + (D_E2 - D_E1) * (TIT - D_T1) / (D_T2 - D_T1)
    # CIT penalty: Carnot factor 1 - CIT/T_hm with T_hm the mean heat-addition temperature (~ TIT - 80 K);
    # cit_mult > 1 covers the loss of the near-critical compressibility advantage.
    T_hm = TIT - 80.0
    d = (CIT - D_CIT) / (T_hm - D_CIT) * eta * cit_mult
    return (eta - d) * gen


def turbine_outlet(TIT, PR=20 / 7.7, et=0.90, kco2=0.17):
    """Rough CO2 turbine outlet (ideal gas, cp/cv ~1.2 at 500-600 C), for the freezing check."""
    return TIT * (1 - et * (1 - PR ** -kco2))


def main():
    print("1. Helium Brayton calibration against ARC's quoted points (TIT = salt outlet - 20 K)")
    arc_pts = {900: 0.40, 1100: 0.46, 1200: 0.50}
    errs = {}
    for eps in np.arange(0.80, 0.97, 0.01):
        errs[round(eps, 2)] = sum((helium_brayton(T - 20, eps=eps)[0] - e) ** 2 for T, e in arc_pts.items())
    eps_fit = min(errs, key=errs.get)
    for T, e in arc_pts.items():
        print(f"   outlet {T} K: ARC quotes {e:.2f}, model (eps {eps_fit:.2f}) {helium_brayton(T - 20, eps=eps_fit)[0]:.3f}")
    he_adv = helium_brayton(880, eps=0.95, intercool=True)[0]
    he_real = helium_brayton(880, ec=0.89, et=0.92, eps=0.95, intercool=True)[0]
    print(f"   fitted recuperator effectiveness {eps_fit:.2f}; helium at 880 K with eps 0.95 + one intercooler: "
          f"{he_adv:.3f} (95 % turbomachines), {he_real:.3f} (89/92 % turbomachines)")

    cases = {
        #            IHX approach, intermediate loop dT, CIT, generator, CIT multiplier, extra loop pump frac
        "pessimistic": dict(app=25, inter=30, CIT=313.15, gen=0.980, cm=2.0, f_loop=0.01),
        "nominal":     dict(app=25, inter=0,  CIT=305.15, gen=0.985, cm=1.0, f_loop=0.0),
        "optimistic":  dict(app=15, inter=0,  CIT=305.15, gen=0.990, cm=1.0, f_loop=0.0),
    }
    print("\n2-3. sCO2 recompression on the ARC FLiBe loop")
    out = {}
    base = lg.evaluate(lg.arc_reference())
    for name, c in cases.items():
        TIT = T_FLIBE_OUT - c["app"] - c["inter"]
        eta = sco2_eta(TIT, c["CIT"], c["gen"], c["cm"])
        T_co2_in = turbine_outlet(TIT) - 15.0
        T_wall_cold = 0.5 * (T_co2_in + T_FLIBE_IN - c["inter"])
        con = lg.arc_reference()
        con.eta_th = eta
        con.name = f"ARC + sCO2 ({name})"
        if c["f_loop"]:
            con.extra_recirc = {"intermediate-loop pump": c["f_loop"] * base["P_th"]}
        r = lg.evaluate(con)
        out[name] = r
        print(f"   {name:11s}: TIT {TIT:.0f} K, CIT {c['CIT'] - 273.15:.0f} C, eta_th {eta:.4f}; CO2 into heater "
              f"{T_co2_in:.0f} K, cold-end wall ~{T_wall_cold:.0f} K vs FLiBe freeze {T_FREEZE:.0f} K")
    print("\n4. Ledger")
    print(lg.report(base))
    for r in out.values():
        print(lg.report(r))
    # threshold eta for the bar
    lo, hi = 0.30, 0.60
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        c = lg.arc_reference(); c.eta_th = mid
        lo, hi = (mid, hi) if lg.evaluate(c)["Q_eng"] < lg.BAR_Q_ENG else (lo, mid)
    print(f"\nSensitivity: Q_eng = {lg.BAR_Q_ENG} at eta_th = {hi:.4f}; nominal margin "
          f"{(out['nominal']['P_gross'] / out['nominal']['P_recirc'] - lg.BAR_Q_ENG):.3f} in Q_eng, "
          f"{sco2_eta(T_FLIBE_OUT - 25, 305.15, 0.985) - hi:.4f} in eta_th")
    # what CIT (with the pessimistic multiplier) drops nominal below the bar
    for CIT in np.arange(305.15, 340.0, 0.5):
        if sco2_eta(T_FLIBE_OUT - 25, CIT, 0.985, 2.0) < hi:
            print(f"   with the 2x CIT penalty, nominal falls below the bar at CIT {CIT - 273.15:.1f} C")
            break
    for TIT in np.arange(875.0, 700.0, -1.0):
        if sco2_eta(TIT, 305.15, 0.985) < hi:
            print(f"   at CIT 32 C, nominal falls below the bar at TIT {TIT:.0f} K (salt outlet {TIT + 25:.0f} K)")
            break
    for dE in np.arange(0.0, 0.1, 0.001):
        e = (D_E1 - dE) + (D_E2 - dE - D_E1 + dE) * (875 - D_T1) / (D_T2 - D_T1)
        if e * 0.985 < hi:
            print(f"   if the Dostal anchors are {dE * 100:.1f} points too high, nominal falls below the bar")
            break


if __name__ == "__main__":
    main()
