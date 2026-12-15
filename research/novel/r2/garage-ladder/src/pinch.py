"""Pulsed rungs: R2 ring-back circuit, R3 dense plasma focus, R4 SFS micro-pinch. [N] unless tagged.

Circuit model: series R-L-C with optional Lee-type axial snowplow load (Lee & Saw model, phase 1 only):
  d/dt[m v] = (mu0/4pi) ln(b/a) (f_c I)^2,  m = f_m rho0 pi (b^2-a^2) z
  d/dt[(L0+Lp) I] = V - R0 I,  Lp = (mu0/2pi) ln(b/a) z,  dV/dt = -I/C.
f_m, f_c are model fit factors; scanned as assumptions [A] (typical published fits f_m 0.05-0.15, f_c 0.7).
"""
import numpy as np
from common import wjson, wcsv, E_PER_NEUTRON_J

MU0 = 4e-7 * np.pi
AMU = 1.66053907e-27
KB = 1.380649e-23


def rho_d2(p_Pa, T=300.0):
    return p_Pa / (KB * T) * 4.028 * AMU


def rlc(C, L, R, V0, t_end=None, n=20000):
    """Fixed RLC: returns dict with peak current, time of peak, reversal ratio k, energy back fraction."""
    w0 = 1 / np.sqrt(L * C)
    Z0 = np.sqrt(L / C)
    zeta = R / (2 * Z0)
    t_end = t_end or 1.2 * np.pi / w0
    t = np.linspace(0, t_end, n)
    wd = w0 * np.sqrt(max(1 - zeta ** 2, 1e-12))
    I = V0 / (wd * L) * np.exp(-zeta * w0 * t) * np.sin(wd * t)
    k = np.exp(-np.pi * zeta / np.sqrt(max(1 - zeta ** 2, 1e-12)))
    return {"Z0_ohm": Z0, "zeta": zeta, "I_peak_A": float(I.max()), "t_peak_s": float(t[I.argmax()]),
            "T4_s": float(np.pi / 2 / w0), "k_reversal": float(k), "E_return_frac": float(k ** 2)}


def snowplow(C, L0, R0, V0, a, b, z_anode, p_Pa, f_m=0.08, f_c=0.7, t_end=20e-6, dt=None):
    """Lee phase-1 axial rundown; returns I(t) trace summary and the time the sheath reaches z_anode."""
    rho = rho_d2(p_Pa)
    lnba = np.log(b / a)
    A = np.pi * (b ** 2 - a ** 2)
    dt = dt or np.sqrt(L0 * C) / 4000
    z, v, I, Q = 1e-4, 0.0, 0.0, C * V0
    t = 0.0
    Ipk, tpk = 0.0, 0.0
    while t < t_end:
        V = Q / C
        Lp = MU0 / (2 * np.pi) * lnba * z
        m = f_m * rho * A * z
        F = MU0 / (4 * np.pi) * lnba * (f_c * I) ** 2
        dv = (F - f_m * rho * A * v * v) / m
        dI = (V - R0 * I - I * MU0 / (2 * np.pi) * lnba * v) / (L0 + Lp)
        v += dv * dt
        z += v * dt
        I += dI * dt
        Q -= I * dt
        t += dt
        if I > Ipk:
            Ipk, tpk = I, t
        if z >= z_anode:
            return {"t_end_axial_s": t, "I_at_end_A": I, "I_peak_so_far_A": Ipk, "t_peak_s": tpk,
                    "v_end_m_s": v, "reached": True}
        if I < 0:
            break
    return {"t_end_axial_s": t, "I_at_end_A": I, "I_peak_so_far_A": Ipk, "t_peak_s": tpk,
            "v_end_m_s": v, "reached": False}


def drive_pressure(I_A, a_m, S=780e3):
    """Fill pressure (Pa) from the plasma-focus drive parameter S = I/(a sqrt(p)) = 780 kA/(m Pa^0.5) +-10 %
    (Wikipedia 'Dense plasma focus', [X])."""
    return (I_A / (a_m * S)) ** 2


def run():
    out = {}
    # ============ R2: ring-back on the shared bank (CFO 32349: 195 uF measured, 22 kV, 40 nH [M, Surplus Sales]) ====
    C = 195e-6
    rows = []
    for L in (80e-9, 100e-9, 150e-9, 200e-9):
        for R in (2e-3, 3.5e-3, 5e-3, 10e-3, 15e-3, 25e-3):
            r = rlc(C, L, R, 5e3)
            r.update({"L_nH": L * 1e9, "R_mohm": R * 1e3})
            rows.append(r)
    wcsv("r2_ringback.csv", rows, ["L_nH", "R_mohm", "Z0_ohm", "zeta", "k_reversal", "E_return_frac",
                                   "I_peak_A", "T4_s", "t_peak_s"])
    # R needed for k >= 0.6 and 0.8 at L=100 nH: invert k = exp(-pi zeta/sqrt(1-zeta^2))
    Z0 = np.sqrt(100e-9 / C)
    inv = {}
    for kt in (0.6, 0.8, 0.9):
        q = -np.log(kt) / np.pi
        zeta = q / np.sqrt(1 + q * q)
        inv[str(kt)] = 2 * zeta * Z0 * 1e3
    # r1 family #1 asks for an energy recovery fraction r = k^2 >= 0.6 (SUMMARY.md row 1)
    inv_E = {}
    for et in (0.5, 0.6, 0.8):
        q = -np.log(np.sqrt(et)) / np.pi
        zeta = q / np.sqrt(1 + q * q)
        inv_E[str(et)] = 2 * zeta * Z0 * 1e3
    out["r2"] = {"Z0_mohm_at_100nH": Z0 * 1e3, "R_max_mohm_for_k": inv, "R_max_mohm_for_E_return": inv_E,
                 "k_at_R10_L100": rlc(C, 100e-9, 10e-3, 5e3)["k_reversal"],
                 "k_at_R5_L100": rlc(C, 100e-9, 5e-3, 5e3)["k_reversal"],
                 "resistance_prior_mohm": [3, 25],
                 "note": "garage bank Z0 ~ 23 mOhm: recovery fraction k^2 is set by switch+ESR resistance"}

    # ============ R3: DPF ============
    # Benchmark: PF-400J (Silva et al. APL 83, 3269 (2003)) [M]: C 880 nF, L 38 nH, 30 kV, I_peak 127 +-6 kA at 9 mbar,
    # T/4 ~ 300 ns, anode r 6 mm, cathode rods on 31 mm circle (b 15.5 mm), effective anode 7 mm, Y 1.06e6 at 9 mbar.
    bm = []
    for R0 in (5e-3, 10e-3, 20e-3):
        for f_m in (0.05, 0.08, 0.15):
            s = snowplow(880e-9, 38e-9, R0, 30e3, 6e-3, 15.5e-3, 7e-3, 900.0, f_m=f_m, t_end=1.5e-6)
            bm.append({"R0_mohm": R0 * 1e3, "f_m": f_m, **s})
    wcsv("r3_pf400j_benchmark.csv", bm)
    sc = rlc(880e-9, 38e-9, 10e-3, 30e3)
    Ipk = np.array([b["I_peak_so_far_A"] for b in bm])
    tax = np.array([b["t_end_axial_s"] for b in bm])
    out["r3_benchmark_pf400j"] = {
        "measured_I_peak_kA": 127, "measured_T4_ns": 300, "measured_Y": 1.06e6, "measured_p_mbar": 9,
        "model_short_circuit_I_peak_kA": sc["I_peak_A"] / 1e3, "model_T4_ns": sc["T4_s"] * 1e9,
        "model_snowplow_I_peak_kA_range": [float(Ipk.min() / 1e3), float(Ipk.max() / 1e3)],
        "model_axial_rundown_ns_range": [float(tax.min() * 1e9), float(tax.max() * 1e9)],
        "drive_param_pressure_mbar_at_127kA": drive_pressure(127e3, 6e-3) / 100,
        "drive_param_pressure_band_mbar": [drive_pressure(127e3, 6e-3, 780e3 * 1.1) / 100,
                                           drive_pressure(127e3, 6e-3, 780e3 * 0.9) / 100],
        "E2_law_Y": 1e7 * 0.396 ** 2, "I33_law_Y": 127 ** 3.3,
        "E2_law_over_measured": 1e7 * 0.396 ** 2 / 1.06e6}
    loading = 127e3 / sc["I_peak_A"]

    # R3a: PF-400J replica on CFO 31161 (0.7 uF, 50 kV, 20 nH [M, Surplus Sales]) + Hofstra FLASH (18 nH [M]) + header
    r3a = []
    for Lh in (10e-9, 20e-9, 30e-9):
        L0 = 20e-9 + 18e-9 + Lh
        for V0 in (25e3, 30e3, 35e3):
            s = rlc(0.7e-6, L0, 10e-3, V0)
            Ip = loading * s["I_peak_A"]
            E = 0.5 * 0.7e-6 * V0 ** 2
            for n in (3.3, 4.0, 4.7):
                Y = 1.06e6 * (Ip / 127e3) ** n
                r3a.append({"L0_nH": L0 * 1e9, "V0_kV": V0 / 1e3, "E_J": E, "I_peak_kA": Ip / 1e3,
                            "T4_ns": s["T4_s"] * 1e9, "n_exp": n, "Y_I_law": Y, "Y_E2_law_scaled": 1.06e6 * (E / 396) ** 2,
                            "p_fill_mbar": drive_pressure(Ip, 6e-3) / 100, "n_per_J": Y / E})
    wcsv("r3a_pf400j_replica.csv", r3a)
    nom = [r for r in r3a if r["V0_kV"] == 30 and abs(r["L0_nH"] - 58) < 1]
    Ys = np.array([r["Y_I_law"] for r in r3a if r["V0_kV"] == 30] + [1.06e6 * (315 / 396) ** 2])
    out["r3a"] = {"E_J_at_30kV": 0.5 * 0.7e-6 * 30e3 ** 2, "I_peak_kA_at_30kV_58nH": nom[0]["I_peak_kA"],
                  "T4_ns": nom[0]["T4_ns"], "Y_range_at_30kV": [float(Ys.min()), float(Ys.max())],
                  "n_per_J_range": [float(Ys.min() / 315), float(Ys.max() / 315)],
                  "p_fill_mbar": nom[0]["p_fill_mbar"], "loading_factor_from_pf400j": loading}

    # R3b: DPF on the shared 195 uF bank at 6-8 kV: anode length to put axial rundown at current peak
    r3b = []
    for V0 in (6e3, 8e3):
        for L0 in (80e-9, 120e-9):
            s = rlc(195e-6, L0, 8e-3, V0)
            Ip = loading * s["I_peak_A"]
            a, b = 18.5e-3, 40e-3
            p = drive_pressure(Ip, a)
            best = None
            for za in np.arange(0.05, 1.21, 0.05):
                sp = snowplow(195e-6, L0, 8e-3, V0, a, b, za, p, f_m=0.08, t_end=40e-6, dt=2e-9)
                if not sp["reached"]:
                    break
                best = (za, sp)
                if sp["t_end_axial_s"] >= s["T4_s"]:
                    break
            za, sp = best
            E = 0.5 * 195e-6 * V0 ** 2
            Ipin = sp["I_at_end_A"]
            for n in (3.3, 4.0, 4.7):
                Y = 1.06e6 * (Ipin / 127e3) ** n
                r3b.append({"V0_kV": V0 / 1e3, "L0_nH": L0 * 1e9, "E_kJ": E / 1e3, "T4_us": s["T4_s"] * 1e6,
                            "anode_len_m": za, "t_axial_us": sp["t_end_axial_s"] * 1e6, "I_at_pinch_kA": Ipin / 1e3,
                            "p_fill_mbar": p / 100, "n_exp": n, "Y_I_law": Y, "Y_E2_law": 1e7 * (E / 1e3) ** 2,
                            "n_per_J": Y / E})
    wcsv("r3b_shared_bank_dpf.csv", r3b)
    Yb = np.array([r["Y_I_law"] for r in r3b] + [r["Y_E2_law"] for r in r3b])
    out["r3b"] = {"Y_range": [float(Yb.min()), float(Yb.max())],
                  "anode_len_m_range": [min(r["anode_len_m"] for r in r3b), max(r["anode_len_m"] for r in r3b)],
                  "I_pinch_kA_range": [min(r["I_at_pinch_kA"] for r in r3b), max(r["I_at_pinch_kA"] for r in r3b)]}

    # ============ R4: SFS micro-pinch ============
    # FuZE anchor, arXiv:2408.05171 (Ryan et al., opened 2026-12-14) [M]: abstract "average plasma currents of
    # 370 kA and ... 4 x 10^7 neutrons per discharge"; body (433 discharges at -25 kV) "mean plasma current of
    # 336 kA and neutron yield of 4 x 10^7". Both anchors are scanned; nominal is the body's matched mean pair.
    # Exponents: 4.1-4.9 [N, r1 critique from FuZE 200 kA / 20 % D point], 9.4 and 11 (adiabatic Bennett, Shumlak) [X].
    Y0 = 4e7
    I0S = (336e3, 370e3)
    I0_NOM = 336e3
    exps = [4.1, 4.9, 9.4, 11.0]
    r4 = []
    for I0 in I0S:
        for Ip in (100e3, 120e3, 150e3):
            for n in exps:
                Y = Y0 * (Ip / I0) ** n
                r4.append({"I0_kA": I0 / 1e3, "I_pinch_kA": Ip / 1e3, "n_exp": n, "Y_D2": Y,
                           "Y_H2_natural_D": Y * (1.56e-4) ** 2})
    wcsv("r4_sfs_yield.csv", r4)
    # bank voltage for 100-150 kA on the shared 195 uF cap: SFS gun L 100-200 nH total, R 10 mOhm,
    # pinch current assumed 0.5-0.8 of bank peak (gun acceleration phase loads the circuit) [A].
    # Hofstra FLASH gap works at 5-50 kV [M]: a point that needs V0 < 5 kV is run at 5 kV with added series
    # inductance chosen so the bank peak is unchanged (review issue A). [N]
    VMIN = 5e3
    vb = []
    for I_t in (100e3, 150e3):
        for L in (100e-9, 200e-9):
            for frac in (0.5, 0.8):
                I_bank = I_t / frac
                s1 = rlc(195e-6, L, 10e-3, 1e3)
                V0 = I_bank / (s1["I_peak_A"] / 1e3)
                L_use, floored = L, False
                if V0 < VMIN:
                    lo_, hi_ = L, 2e-6
                    for _ in range(60):
                        mid = 0.5 * (lo_ + hi_)
                        if rlc(195e-6, mid, 10e-3, VMIN)["I_peak_A"] > I_bank:
                            lo_ = mid
                        else:
                            hi_ = mid
                    L_use, V0, floored = 0.5 * (lo_ + hi_), VMIN, True
                s2 = rlc(195e-6, L_use, 10e-3, V0)
                vb.append({"I_pinch_kA": I_t / 1e3, "L_nH": L * 1e9, "L_used_nH": L_use * 1e9, "pinch_frac": frac,
                           "V0_kV": V0 / 1e3, "floored_to_5kV": floored, "I_bank_peak_kA": s2["I_peak_A"] / 1e3,
                           "k_reversal": s2["k_reversal"], "V_reverse_kV": s2["k_reversal"] * V0 / 1e3,
                           "E_kJ": 0.5 * 195e-6 * V0 ** 2 / 1e3, "T4_us": s2["T4_s"] * 1e6})
    wcsv("r4_bank_voltage.csv", vb)
    # exponent precision from a 2-point garage scan (100 and 150 kA), N shots each, shot scatter sigma_ln
    prec = []
    for sl in (0.5, 0.75, 1.0):
        for N in (10, 30, 100):
            for (I1, I2) in ((100, 150), (100, 370)):
                prec.append({"sigma_ln": sl, "N_per_point": N, "I1_kA": I1, "I2_kA": I2,
                             "sigma_n": sl * np.sqrt(2.0 / N) / np.log(I2 / I1)})
    wcsv("r4_exponent_precision.csv", prec)
    def ysel(I, I0=None, n=None):
        return [r["Y_D2"] for r in r4 if r["I_pinch_kA"] == I and (I0 is None or r["I0_kA"] == I0 / 1e3)
                and (n is None or r["n_exp"] == n)]
    y100, y150 = ysel(100), ysel(150)
    y100_370 = ysel(100, 370e3)
    E100 = [v["E_kJ"] for v in vb if v["I_pinch_kA"] == 100]
    out["r4"] = {"Y_100kA_range": [min(y100), max(y100)], "Y_150kA_range": [min(y150), max(y150)],
                 "Y_100kA_n4.1": ysel(100, I0_NOM, 4.1)[0], "Y_100kA_n4.9": ysel(100, I0_NOM, 4.9)[0],
                 "Y_100kA_n4.9_I0_370": ysel(100, 370e3, 4.9)[0],
                 "I0_kA_scanned": [x / 1e3 for x in I0S], "I0_kA_nominal": I0_NOM / 1e3,
                 "I0_336_over_370_yield_factor_n4.1_n4.9": [(370 / 336) ** 4.1, (370 / 336) ** 4.9],
                 "prior_width_decades_100kA": float(np.log10(max(y100) / min(y100))),
                 "prior_width_decades_100kA_I0_370_only": float(np.log10(max(y100_370) / min(y100_370))),
                 "prior_width_decades_100_to_150kA": float(np.log10(max(y150) / min(y100))),
                 "H2_natural_D_max_per_shot": max(r["Y_H2_natural_D"] for r in r4),
                 "V0_kV_range": [min(v["V0_kV"] for v in vb), max(v["V0_kV"] for v in vb)],
                 "E_kJ_range": [min(v["E_kJ"] for v in vb), max(v["E_kJ"] for v in vb)],
                 "I_bank_peak_kA_range": [min(v["I_bank_peak_kA"] for v in vb), max(v["I_bank_peak_kA"] for v in vb)],
                 "points_floored_to_5kV": sum(v["floored_to_5kV"] for v in vb),
                 "n_per_J_100kA": [min(y100) / (max(E100) * 1e3), max(y100) / (min(E100) * 1e3)],
                 "sigma_n_garage_2pt_N30_sl0.75": 0.75 * np.sqrt(2 / 30) / np.log(1.5)}
    out["r4"]["Q_sci_100kA"] = [x * E_PER_NEUTRON_J for x in out["r4"]["n_per_J_100kA"]]
    wjson("pinch.json", out)
    return out


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
