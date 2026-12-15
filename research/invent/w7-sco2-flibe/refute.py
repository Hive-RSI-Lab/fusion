"""Refutation of w7-sco2-flibe (W7, round r1).

Checks the proposer's model.py with a real-gas recompression sCO2 cycle (CoolProp, CO2 Span-Wagner via
HEOS, BICUBIC tables for speed) instead of the two-point Dostal interpolation, and redoes the salt-freezing
check from the cycle's own heater inlet temperature rather than "turbine outlet minus 15 K".

Steps
 1. Real-gas recompression cycle (Dostal 2004 layout: main compressor, recompressor, LTR, HTR, split x).
    Turbine 0.90, compressors 0.89, recuperator effectiveness 0.95 with a 5 K pinch, 20 MPa top
    pressure: the component values the proposer attributes to Dostal [extrapolated, values not re-read
    in the thesis here].  Grid search over low pressure and split fraction.  Calibrate the per-component
    pressure loss so that 550 C TIT gives Dostal's 45.3 %.
 2. Same model at the proposer's TIT 875 K: does the interpolation hold?  (It does, within ~0.5 point.)
 3. Heater CO2 inlet temperature T4 = HTR cold outlet.  The proposer used turbine outlet - 15 K = 742 K;
    the real cycle gives ~712 K, below FLiBe's 732 K freezing point.  Cold-end wall from a film-coefficient
    weighted mean, for h_CO2/h_salt = 1 (the proposer's mean) and 2 [invented range].
 4. Three ways to restore the proposer's own ~40 K wall margin: (a) constrain T4 (raise low pressure,
    lower HTR effectiveness) and re-optimise; (b) the proposer's own rule "below the freezing point an
    intermediate loop is mandatory" (TIT -30 K, loop pump 1 % P_th); (c) recirculate heater-outlet CO2
    to the heater inlet with a blower, which leaves the cycle unchanged [design option added here].
 5. Losses Dostal's cycle efficiency leaves out: bearing/windage/seal losses, shaft-seal leakage make-up,
    inventory control and auxiliaries, taken as 1.0 / 2.0 / 3.0 % of net cycle work (opt/nom/pess)
    [extrapolated: typical of turbomachinery mechanical losses; no sCO2 plant has measured this at scale].
 6. Ledger: corrected nominal and range.

Run from the repo root:  .envs/process/bin/python research/invent/w7-sco2-flibe/refute.py
(needs CoolProp; with no CoolProp it prints the stored results of the last full run.)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, HERE)
import ledger as lg   # noqa: E402
import model as prop  # noqa: E402  (the proposer's model, unchanged)

T_FLIBE_OUT, T_FLIBE_IN, T_FREEZE = prop.T_FLIBE_OUT, prop.T_FLIBE_IN, prop.T_FREEZE

try:
    import CoolProp.CoolProp as CP
    AS = CP.AbstractState("BICUBIC&HEOS", "CO2")
    HAVE_CP = True
except Exception:  # pragma: no cover
    HAVE_CP = False


# ---------------------------------------------------------------- real-gas cycle
def hTP(T, P):
    AS.update(CP.PT_INPUTS, P, T); return AS.hmass()


def sTP(T, P):
    AS.update(CP.PT_INPUTS, P, T); return AS.smass()


def ThP(h, P):
    AS.update(CP.HmassP_INPUTS, h, P); return AS.T()


def hsP(s, P):
    AS.update(CP.PSmass_INPUTS, P, s); return AS.hmass()


def hx(hc_in, Pc, mc, hh_in, Ph, mh, eps, pinch, N=25):
    """Counterflow recuperator duty (J per kg of total flow): eps x Qmax, cut back until the local
    temperature difference is >= pinch everywhere (real-gas cp varies strongly near the critical point)."""
    Tci = ThP(hc_in, Pc); Thi = ThP(hh_in, Ph)
    Qmax = min(mh * (hh_in - hTP(Tci, Ph)), mc * (hTP(Thi, Pc) - hc_in))

    def ok(Q):
        for f in np.linspace(0, 1, N):
            if ThP(hh_in - Q / mh + f * Q / mh, Ph) - ThP(hc_in + f * Q / mc, Pc) < pinch:
                return False
        return True
    lo, hi = 0.0, eps * Qmax
    if ok(hi):
        return hi
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


def cycle(TIT, CIT, Ph, Pl, x, et=0.90, ec=0.89, erc=0.89, eps=0.95, eps_h=None, pinch=5.0, d=0.005):
    """Recompression cycle. States: 1 MC in, 2 MC out, 3 HTR cold in, 4 heater in, 5 turbine in,
    6 turbine out, 7 LTR hot in, 8 LTR hot out / split.  d = fractional pressure loss per component."""
    eps_h = eps if eps_h is None else eps_h
    P1, P2 = Pl, Ph
    P3, P4, P5 = Ph * (1 - d), Ph * (1 - 2 * d), Ph * (1 - 3 * d)
    P8, P7, P6 = Pl / (1 - d), Pl / (1 - d) ** 2, Pl / (1 - d) ** 3
    h1 = hTP(CIT, P1); s1 = sTP(CIT, P1)
    h2 = h1 + (hsP(s1, P2) - h1) / ec
    h5 = hTP(TIT, P5); s5 = sTP(TIT, P5)
    h6 = h5 - et * (h5 - hsP(s5, P6))
    h7 = h6 - 0.6 * (h6 - h2)
    for _ in range(80):
        Q = hx(h2, P2, 1 - x, h7, P7, 1.0, eps, pinch)
        h3c = h2 + Q / (1 - x); h8 = h7 - Q
        T8 = ThP(h8, P8); s8 = sTP(T8, P8)
        hrc = h8 + (hsP(s8, P3) - h8) / erc
        h3 = (1 - x) * h3c + x * hrc
        Q2 = hx(h3, P3, 1.0, h6, P6, 1.0, eps_h, pinch)
        h4 = h3 + Q2; h7n = h6 - Q2
        if abs(h7n - h7) < 5:
            h7 = h7n; break
        h7 = 0.5 * (h7 + h7n)
    Wt = h5 - h6; Wmc = (1 - x) * (h2 - h1); Wrc = x * (hrc - h8)
    return dict(eta=(Wt - Wmc - Wrc) / (h5 - h4), T4=ThP(h4, P4), T6=ThP(h6, P6))


def best(TIT, CIT, Ph=20e6, T4_min=0.0, eps_h_list=(None,), Pl_hi=9.6e6, **kw):
    b = None
    for eh in eps_h_list:
        for Pl in np.arange(7.0e6, Pl_hi, 0.25e6):
            for x in np.arange(0.16, 0.46, 0.02):
                try:
                    r = cycle(TIT, CIT, Ph, Pl, x, eps_h=eh, **kw)
                except Exception:
                    continue
                if r["T4"] < T4_min or not (0.2 < r["eta"] < 0.7):
                    continue
                if b is None or r["eta"] > b["eta"]:
                    b = dict(r, Pl=Pl, x=x, eps_h=eh)
    return b


# stored results of the last full run (used only if CoolProp is missing)
STORED = {"d_cal": 0.0065, "eta_823": 0.453, "eta_875": 0.4757, "T4_875": 714.0}


def wall_cold(T4, h_ratio):
    """Cold-end heater wall temperature (wall resistance neglected): film-weighted mean of salt (800 K)
    and CO2.  h_ratio = h_CO2 / h_salt."""
    return (T_FLIBE_IN + h_ratio * T4) / (1.0 + h_ratio)


def q_of(eta, extra=None):
    c = lg.arc_reference(); c.eta_th = eta
    if extra:
        c.extra_recirc = extra
    return lg.evaluate(c)


def main():
    base = lg.evaluate(lg.arc_reference())
    P_th = base["P_th"]
    print(f"ARC V0 ledger: P_th {P_th:.1f} MW, Q_eng {base['Q_eng']:.3f}")
    print(f"Proposer: nominal eta_th {prop.sco2_eta(875.0, 305.15, 0.985):.4f}, heater CO2 inlet "
          f"{prop.turbine_outlet(875.0) - 15:.0f} K (turbine outlet {prop.turbine_outlet(875.0):.0f} K - 15 K)")
    if not HAVE_CP:
        print("CoolProp missing: stored results", STORED)
        return

    print("\n1. Calibration of the real-gas recompression cycle to Dostal's 45.3 % at 550 C / 32 C / 20 MPa")
    cal = {}
    for d in (0.005, 0.0065, 0.008):
        r = best(823.15, 305.15, d=d)
        cal[d] = r
        print(f"   pressure loss {d * 100:.2f} %/component: eta {r['eta']:.4f}, Pl {r['Pl'] / 1e6:.2f} MPa, x {r['x']:.2f}")
    d_cal = min(cal, key=lambda k: abs(cal[k]["eta"] - 0.453))
    print(f"   -> d = {d_cal * 100:.2f} % per component reproduces Dostal's anchor")

    print("\n2. Proposer's interpolation at TIT 875 K and 923 K (CIT 32 C)")
    r875 = best(875.0, 305.15, d=d_cal)
    r923 = best(923.15, 305.15, d=d_cal)
    print(f"   real gas: 875 K {r875['eta']:.4f} (proposer {prop.sco2_eta(875.0, 305.15, 1.0):.4f}), "
          f"923 K {r923['eta']:.4f} (proposer's 'close to 50 %' anchor 0.495)")

    print("\n3. Heater CO2 inlet (HTR cold outlet) and the cold-end wall")
    for name, TIT in (("nominal 875 K", 875.0), ("optimistic 885 K", 885.0)):
        r = best(TIT, 305.15, d=d_cal)
        print(f"   {name}: turbine outlet {r['T6']:.0f} K, CO2 into heater T4 {r['T4']:.0f} K "
              f"(FLiBe freezes at {T_FREEZE:.0f} K); wall {wall_cold(r['T4'], 1):.0f} K (h ratio 1), "
              f"{wall_cold(r['T4'], 2):.0f} K (h ratio 2)")
    print("   the proposer's own rule: 'below the freezing point, an intermediate loop is mandatory'")

    print("\n4a. Keep the direct heater but force the wall margin back to the proposer's ~40 K")
    eps_list = (None, 0.90, 0.85, 0.80, 0.75)
    cons = {}
    for label, T4min in (("wall >= 772 K at h ratio 1 (T4 >= 744 K)", 744.0),
                         ("wall >= 772 K at h ratio 2 (T4 >= 758 K)", 758.0)):
        r = best(875.0, 305.15, d=d_cal, T4_min=T4min, eps_h_list=eps_list, Pl_hi=12.1e6)
        cons[T4min] = r
        print(f"   {label}: eta {r['eta']:.4f} (Pl {r['Pl'] / 1e6:.2f} MPa, x {r['x']:.2f}, HTR eps "
              f"{r['eps_h'] or 0.95}), loss {r875['eta'] - r['eta']:.4f} vs unconstrained")
    print("4b. Intermediate loop instead (TIT 845 K, loop pump 1 % P_th):")
    r845 = best(845.0, 305.15, d=d_cal)
    print(f"   eta {r845['eta']:.4f}, T4 {r845['T4']:.0f} K (still below freezing: the loop fluid must "
          f"be gas or a low-melting salt)")

    print("4c. Cheaper fix: recirculate part of the heater outlet CO2 to the heater inlet (cycle unchanged)")
    T_out = 875.0
    for T4min in (744.0, 758.0):
        m_r = (T4min - r875["T4"]) / (T_out - T4min)       # recirculated / cycle flow (enthalpy mix ~ cp const)
        # blower: heater pressure drop ~0.5 % of 20 MPa = 0.1 MPa on CO2 at ~120 kg/m3, 75 % blower [invented]
        w_blow = m_r * 0.1e6 / 120.0 / 0.75
        q_heat = hTP(875.0, 19.7e6) - hTP(r875["T4"], 19.8e6)
        frac = w_blow / (r875["eta"] * q_heat)
        print(f"   T4 -> {T4min:.0f} K: recirculation {m_r:.2f} of cycle flow, blower {frac * 100:.2f} % of net work; "
              f"heater LMTD falls, so its area grows (capital, not Q_eng)")
    blow_frac = ((744.0 - r875["T4"]) / (T_out - 744.0)) * 0.1e6 / 120.0 / 0.75 / (
        r875["eta"] * (hTP(875.0, 19.7e6) - hTP(r875["T4"], 19.8e6)))

    print("\n5-6. Corrected ledger (generator 0.985 / 0.98 / 0.99 as the proposer; mechanical, seal-leakage and "
          "auxiliary losses 2 / 3 / 1 % of cycle work)")
    rows = {}
    # nominal: direct heater, recirculation to T4 744 K, Dostal-calibrated cycle, 32 C CIT
    e_nom = r875["eta"] * 0.985 * (1 - 0.02) * (1 - blow_frac)
    rows["NOMINAL direct heater + recirculation"] = (e_nom, None)
    # nominal alternative: intermediate loop (TIT 845 K, loop pump 1 % P_th)
    e_loop = r845["eta"] * 0.985 * (1 - 0.02)
    rows["nominal with intermediate loop instead"] = (e_loop, {"intermediate-loop pump": 0.01 * P_th})
    # direct heater, margin restored by re-optimising the cycle (no recirculation)
    rows["direct heater, margin by cycle re-optimisation"] = (cons[744.0]["eta"] * 0.985 * 0.98, None)
    # pessimistic: intermediate loop, 40 C compressor inlet, Dostal parts, 3 % mechanical/aux
    rp = best(845.0, 313.15, d=d_cal, Pl_hi=10.1e6)
    e_pes = rp["eta"] * 0.98 * (1 - 0.03)
    rows["PESSIMISTIC int. loop, CIT 40 C"] = (e_pes, {"intermediate-loop pump": 0.01 * P_th})
    # optimistic: 885 K, better parts, direct heater with recirculation, 1 % mechanical/aux
    ro = best(885.0, 305.15, d=d_cal * 0.8, et=0.92, ec=0.90, erc=0.90, eps=0.96)
    e_opt = ro["eta"] * 0.99 * (1 - 0.01) * (1 - blow_frac)
    rows["OPTIMISTIC 885 K, better parts, recirculation"] = (e_opt, None)
    # CIT 35 C sensitivity on the nominal
    r35 = best(875.0, 308.15, d=d_cal)
    rows["nominal at CIT 35 C"] = (r35["eta"] * 0.985 * 0.98 * (1 - blow_frac), None)
    for k, (e, extra) in rows.items():
        r = q_of(e, extra)
        print(f"   {k:48s}: eta_th {e:.4f} -> Q_eng {r['Q_eng']:.3f}  (gross {r['P_gross']:.0f}, recirc {r['P_recirc']:.0f})")
    print(f"   proposer nominal for comparison: Q_eng {q_of(prop.sco2_eta(875.0, 305.15, 0.985))['Q_eng']:.3f}")


if __name__ == "__main__":
    main()
