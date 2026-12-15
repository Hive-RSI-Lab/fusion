"""Minimal Lee-type snowplow model of a Mather plasma focus (axial phase +
radial slug/inward-shock phase), benchmarked against Saw & Lee, Energies 3
(2010) 711, Table 1 (PF1000, L0 scan) and Table 3 (L-C-R peak currents).
Yield estimate uses the Saw-Lee fit Yn = 3.2e11 Ipinch(MA)^4.5 [X].

Limits: no reflected-shock or slow-compression phase, no radiation, gamma=5/3,
no beam-target yield calculation (yield only from the cited Ipinch fit)."""
import math
import numpy as np
from scipy.integrate import solve_ivp
from common import MU0, save

GAM = 5.0 / 3.0


def rho_D2(P_torr, T=300.0):
    return P_torr * 133.322 * 4.028e-3 / (8.314 * T)


def run(V0, C0, L0, r0, b, a, z0, P_torr, fm, fc, fmr, fcr, full=False):
    rho = rho_D2(P_torr)
    lnc = math.log(b / a)
    mp = fm * rho * math.pi * (b * b - a * a)        # swept mass per length
    F0 = MU0 / (4 * math.pi) * lnc * fc * fc       # force / I^2
    Lp = fc * MU0 / (2 * math.pi) * lnc             # inductance per length (circuit)

    def axial(t, s):
        z, v, I, q = s
        V = V0 - q / C0
        dI = (V - r0 * I - Lp * I * v) / (L0 + Lp * z)
        dv = (F0 * I * I - mp * v * v) / (mp * z)
        return [v, dv, dI, I]

    def end_axial(t, s):
        return s[0] - z0
    end_axial.terminal = True; end_axial.direction = 1

    def turn(t, s):  # current reversal: no pinch
        return s[2]
    turn.terminal = True; turn.direction = -1

    s0 = [1e-4 * z0, 0.0, 0.0, 0.0]
    T = 20 * math.sqrt(L0 * C0)
    ax = solve_ivp(axial, [0, T], s0, method="LSODA", events=[end_axial, turn],
                   rtol=1e-8, atol=[1e-9, 1e-6, 1e-3, 1e-12], max_step=T / 2000)
    Ipeak = float(np.max(ax.y[2]))
    if ax.status != 1 or len(ax.t_events[0]) == 0:
        return dict(ok=False, Ipeak_kA=Ipeak / 1e3)
    t1 = ax.t_events[0][0]; zA, vA, I1, q1 = ax.y_events[0][0]

    kfac = math.sqrt(MU0 * (GAM + 1) / rho) * fcr / math.sqrt(fmr) / (4 * math.pi)
    Lc = fc * MU0 / (2 * math.pi)

    def radial(t, s):
        rs, rp, zf, I, q = s
        V = V0 - q / C0
        drs = -kfac * I / rp
        dzf = -2.0 / (GAM + 1) * drs
        x2 = (rs / rp) ** 2
        L = L0 + Lc * (lnc * z0 + math.log(b / rp) * zf)
        # dI depends on drp and drp on dI: solve the 2x2 linear system
        # drp*D + (rp/(gam I))(1-x2) dI = A
        D = (GAM - 1) / GAM + x2 / GAM
        A = 2.0 / (GAM + 1) * (rs / rp) * drs - (1.0 / (GAM + 1)) * (rp / zf) * (1 - x2) * dzf
        # L dI = V - r0 I - Lc I (ln(b/rp) dzf - zf/rp drp)
        B = V - r0 * I - Lc * I * math.log(b / rp) * dzf
        c_rp = (rp / (GAM * I)) * (1 - x2)
        # unknowns u=drp, w=dI:  D u + c_rp w = A ;  -Lc I zf/rp u ... : L w - Lc I zf/rp u = B
        M = np.array([[D, c_rp], [-Lc * I * zf / rp, L]])
        u, w = np.linalg.solve(M, [A, B])
        return [drs, u, dzf, w, I]

    def axis(t, s):
        return s[0] - 1e-4 * a
    axis.terminal = True; axis.direction = -1

    r0s = [a * (1 - 1e-6), a, 1e-7, I1, q1]
    rd = solve_ivp(radial, [t1, t1 + 5 * T], r0s, method="LSODA", events=[axis],
                   rtol=1e-8, atol=[1e-9, 1e-9, 1e-10, 1e-3, 1e-12], max_step=1e-9 * max(1, a / 0.01))
    if len(rd.t_events[0]) == 0:
        return dict(ok=False, Ipeak_kA=Ipeak / 1e3)
    rsE, rpE, zfE, IE, qE = rd.y_events[0][0]
    Ipinch = fcr * IE
    out = dict(ok=True, Ipeak_kA=Ipeak / 1e3, Ipinch_kA=Ipinch / 1e3, t_axial_us=t1 * 1e6,
               v_axial_end_cm_us=vA * 1e-4, rp_end_over_a=rpE / a, zf_end_cm=zfE * 100,
               t_pinch_us=rd.t_events[0][0] * 1e6, Yn_SawLee=3.2e11 * (Ipinch / 1e6) ** 4.5,
               E0_J=0.5 * C0 * V0 * V0)
    if full:
        out["trace_t_us"] = np.concatenate([ax.t, rd.t]) * 1e6
        out["trace_I_kA"] = np.concatenate([ax.y[2], rd.y[3]]) / 1e3
    return out


def lcr_peak(V0, C0, L0, R):
    """Peak current of a series LCR discharge (under- or over-damped), numerically."""
    w0 = 1 / math.sqrt(L0 * C0); al = R / (2 * L0)
    T = 10 * max(1 / w0, 1 / al) + 4 * math.pi / w0
    f = lambda t, s: [(V0 - s[1] / C0 - R * s[0]) / L0, s[0]]
    sol = solve_ivp(f, [0, T], [0.0, 0.0], method="LSODA", rtol=1e-9, atol=[1e-3, 1e-12], max_step=T / 5000)
    return float(np.max(sol.y[0]))


def main():
    # ---- Benchmark 1: Saw & Lee 2010 Table 1 (PF1000, 35 kV, 3.5 Torr) -------
    T1 = [(100, 15.0, 10.8, 80, 1.66, 0.96, 2.44), (80, 16.0, 11.6, 80, 1.81, 1.00, 2.71),
          (60, 18.0, 13.0, 70, 2.02, 1.03, 3.01), (40, 21.5, 15.5, 55, 2.36, 1.05, 3.20),
          (35, 22.5, 16.3, 53, 2.47, 1.05, 3.20), (30, 23.8, 17.2, 50, 2.61, 1.05, 3.10),
          (20, 28.0, 21.1, 32, 3.13, 1.03, 3.00), (10, 33.0, 23.8, 28, 3.65, 1.00, 2.45),
          (5, 40.0, 28.8, 20, 4.37, 0.97, 2.00)]
    bench1 = []
    for L0, b, a, z0, Ipk, Ipn, Yn in T1:
        r = run(35e3, 1332e-6, L0 * 1e-9, 6.1e-3, b / 100, a / 100, z0 / 100, 3.5, 0.13, 0.7, 0.35, 0.65)
        bench1.append(dict(L0_nH=L0, Ipeak_pub_MA=Ipk, Ipeak_model_MA=r["Ipeak_kA"] / 1e3,
                           Ipinch_pub_MA=Ipn, Ipinch_model_MA=r.get("Ipinch_kA", float("nan")) / 1e3,
                           Yn_pub_1e11=Yn, Yn_scaling_model_1e11=r.get("Yn_SawLee", float("nan")) / 1e11))
        print(f"L0={L0:3d} Ipk {Ipk:.2f}/{r['Ipeak_kA']/1e3:.2f}  Ipinch {Ipn:.2f}/{r.get('Ipinch_kA',float('nan'))/1e3:.2f}")
    e_pk = [abs(d["Ipeak_model_MA"] / d["Ipeak_pub_MA"] - 1) for d in bench1]
    e_pn = [abs(d["Ipinch_model_MA"] / d["Ipinch_pub_MA"] - 1) for d in bench1]

    # ---- Benchmark 2: Table 3 L-C-R peak currents (30 kV, 30 nH, 7 mOhm + 0.1 Z0)
    # (E0 kJ, published L-C-R Ipeak kA); Saw-Lee Table 3 uses Ztot = Z0 + DR0 + 0.1 Z0
    T3 = [(0.45, 156), (4.5, 464), (45, 1234), (135, 1819), (450, 2554), (1080, 3070), (4500, 3722), (45000, 4250)]
    bench3 = []
    for E0, Ipub in T3:
        C0 = 2 * E0 * 1e3 / 30e3 ** 2
        Z0 = math.sqrt(30e-9 / C0)
        Ip = lcr_peak(30e3, C0, 30e-9, 7e-3 + 0.1 * Z0)
        bench3.append(dict(E0_kJ=E0, Ipeak_LCR_pub_kA=Ipub, Ipeak_model_kA=Ip / 1e3, V0_over_Ztot_kA=30e3/(7e-3+1.1*Z0)/1e3))
    e3 = [abs(d["Ipeak_model_kA"] / d["Ipeak_LCR_pub_kA"] - 1) for d in bench3]

    # ---- Garage design: UNU/ICTP-class bank (Saw-Lee IWPDA09 fitted params) --
    # RESF 0.2, c 3.4, L0 110 nH, V0 14 kV, fm 0.05 fc 0.7 fmr 0.2 fcr 0.8 [cited]
    # C0 30 uF, a 0.95 cm, b 3.2 cm, z0 16 cm, 3 Torr: standard UNU/ICTP values [assumption]
    garage = []
    for V0 in (12e3, 14e3, 15e3):
        for P in (2.0, 3.0, 4.0):
            C0 = 30e-6; L0 = 110e-9; r0 = 0.2 * math.sqrt(L0 / C0)
            r = run(V0, C0, L0, r0, 0.032, 0.0095, 0.16, P, 0.05, 0.7, 0.2, 0.8)
            r.update(V0_kV=V0 / 1e3, P_torr=P)
            if r.get("ok"):
                r["n_per_J"] = r["Yn_SawLee"] / r["E0_J"]
            garage.append(r)
            print(f"garage V0={V0/1e3:.0f} kV P={P} -> ok={r['ok']} Ipk={r['Ipeak_kA']:.0f} kA "
                  f"Ipinch={r.get('Ipinch_kA',0):.0f} kA Y={r.get('Yn_SawLee',0):.2e} t_pinch={r.get('t_pinch_us',0):.2f} us")
    out = dict(benchmark_table1=bench1, table1_mean_abs_err_Ipeak=float(np.mean(e_pk)),
               table1_max_abs_err_Ipeak=float(np.max(e_pk)),
               table1_mean_abs_err_Ipinch=float(np.nanmean(e_pn)), table1_max_abs_err_Ipinch=float(np.nanmax(e_pn)),
               benchmark_table3=bench3, table3_max_abs_err=float(np.max(e3)), garage_scan=garage)
    save("lee_model.json", out)
    print(f"Table1 Ipeak mean err {np.mean(e_pk):.3f} max {np.max(e_pk):.3f}; Ipinch mean {np.nanmean(e_pn):.3f} max {np.nanmax(e_pn):.3f}; Table3 max {np.max(e3):.3f}")


if __name__ == "__main__":
    main()
