"""Stage A benchmarks against published FuZE / FuZE-Q / Zap numbers and the Shumlak reactor anchor.
Writes results/stageA_benchmark.json."""
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phys as P  # noqa: E402
import stage_a_qmap as A  # noqa: E402

RES = A.RES
M_D = P.M_D


def bennett_T_from(I, N):
    return P.MU0 * I ** 2 / (16 * np.pi * N * P.KEV)


def dd_neutrons(nD, T, vol, tau):
    sv_n, _ = P.sigv_dd_total(T)
    return 0.5 * nD ** 2 * sv_n * vol * tau


def main():
    out = {}
    # 1. Reactor anchor (Shumlak-type 2 MA, 120 um, 32 keV, 0.75 m): P_fus quoted ~3.1 TW [X].
    #    The poster point is itself an adiabatic-scaling projection from 50 kA, so matching it is a
    #    consistency check of the Bennett + Bosch-Hale arithmetic, not a validation of the physics.
    I, T, a, ell = 2e6, 32.0, 120e-6, 0.75
    N = P.bennett_N(I, T); n = N / (np.pi * a ** 2)
    Pf = (n / 2) ** 2 * P.sigv_dt(T) * P.E_FUS * np.pi * a ** 2 * ell
    out['anchor_2MA'] = dict(N=N, n=n, P_fus_TW=Pf / 1e12, published_TW=3.1, ratio=Pf / 1e12 / 3.1,
                             pressure_TPa=2 * n * T * P.KEV / 1e12,
                             note='published point is an adiabatic-scaling projection [X]: consistency check only')
    # 2. FuZE 200 kA Bennett consistency: a=0.3 cm, n~1e17 cm^-3, T 1-2 keV [M]
    I, a, n = 200e3, 3e-3, 1e23
    N = n * np.pi * a ** 2
    out['fuze_200kA_bennett'] = dict(N_measured=N, T_bennett_keV=bennett_T_from(I, N), T_measured_keV=[1, 2])
    # 3. FuZE 200 kA D-D yield, 20% D, ~5 us emission [M]; pinch length not opened -> scan 0.3-0.5 m [N]
    rows = []
    for T in (1.0, 1.5, 2.0):
        for ell in (0.3, 0.5):
            rows.append(dict(T=T, ell=ell, Y=dd_neutrons(0.2 * n, T, np.pi * a ** 2 * ell, 5e-6)))
    out['fuze_200kA_yield'] = dict(measured=1.25e5, measured_err=0.45e5, model=rows)
    # 4. FuZE 370 kA, yield 4e7 [M]; gas composition not in the abstract: f_D = 1 assumed [A], and
    #    f_D = 0.2 (the 200 kA mix) shown as the other end (yield ~ f_D^2). Scale the 200 kA Bennett state on the adiabat
    #    (fixed N: T ~ I^2, a ~ I^-1.5) and with N growing ~I (more gas at higher bank voltage) [N]
    T200 = bennett_T_from(200e3, N)
    res = []
    for lab, N2 in (('fixed N', N), ('N ~ I', N * 370 / 200)):
        T2 = bennett_T_from(370e3, N2)
        K = T200 * a ** (4 / 3) / N ** (2 / 3)
        a2 = (K * N2 ** (2 / 3) / T2) ** 0.75
        n2 = N2 / (np.pi * a2 ** 2)
        for ell in (0.3, 0.5):
            for fD in (1.0, 0.2):
                res.append(dict(case=lab, f_D=fD, T=T2, a_mm=a2 * 1e3, n=n2, ell=ell,
                                Y=dd_neutrons(fD * n2, T2, np.pi * a2 ** 2 * ell, 5e-6)))
    out['fuze_370kA_yield'] = dict(measured=4e7, model=res)
    # 5. FuZE-3 2026: peak pressure 2.4 GPa at Te > 1 keV [M]. Bennett current implied for a = 0.5-2 mm.
    p = 2.4e9
    imp = []
    for T in (1.0, 2.0):
        nn = p / (2 * T * P.KEV)
        for a in (0.5e-3, 1e-3, 2e-3):
            Nn = nn * np.pi * a ** 2
            imp.append(dict(T=T, a_mm=a * 1e3, n=nn, I_bennett_kA=np.sqrt(16 * np.pi * Nn * T * P.KEV / P.MU0) / 1e3))
    out['fuze3_2p4GPa'] = dict(implied=imp, reactor_anchor_pressure_ratio=out['anchor_2MA']['pressure_TPa'] * 1e12 / p)
    # 6. FuZE-Q flow speeds (press release, 2026): bulk ~500,000 mph, shear dv > 200,000 mph [M]
    vflow = 500000 * 0.44704; dv = 200000 * 0.44704
    #    The release gives no FuZE-Q temperature: T = 1 keV is [A]; 0.5-2 keV shown.
    vA1 = np.sqrt(4 * 1.0 * P.KEV / M_D)
    out['fuzeq_flow'] = dict(v_flow=vflow, dv_shear=dv, vA_D_1keV=vA1, flow_over_vA=vflow / vA1,
                             shear_over_vA=dv / vA1, stable_us=15, T_keV_assumed=1.0,
                             shear_over_vA_T0p5_1_2keV=[dv / np.sqrt(4 * Tq * P.KEV / M_D) for Tq in (0.5, 1.0, 2.0)])
    # 7. ODE checks on a D-only 200 kA FuZE-like column, fusion off: P_net=0 -> a ~ I^-1.5; energy closure
    rec = []
    p = dict(I_pk=np.array([200e3]), ell=np.array([0.5]), tau=np.array([5e-6]), T_pk=np.array([2.0]),
             f_end=np.array([1e-6]), t_sw=np.array([2e-6]), K=np.array([A.K_FUZE]), sync_rj=np.array([True]),
             fdep_override=np.array([0.0]))

    def record(step, ii, t, I, a, T, V, Pf, fd, ph):
        rec.append((float(t[0]), float(I[0]), float(a[0]), int(ph[0])))
    fd = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))
    acc = A.simulate(p, fd, record=record)
    r = np.array(rec)
    rise = r[r[:, 3] == 0]
    slope = np.polyfit(np.log(rise[:, 1]), np.log(rise[:, 2]), 1)[0]
    out['ode_check_200kA'] = dict(slope_dlna_dlnI_rise=slope, expected=-1.5, closure=float(acc['closure'][0]),
                                  a_pk_mm=float(acc['a_pk_ad'][0] * 1e3), n_max=float(acc['n_max'][0]),
                                  note='D-T reaction rate used; f_end ~0; resistive heating makes slope slightly shallower')
    # 8. Regression check of the radius floor (review fix): verdict-type point 1.5 MA, 0.75 m, 10 us, 32 keV,
    #    f_end 0.2, both adiabats, floor on/off. With the floor a_min must stay at a_pk_ad (the round-1 code
    #    let the column fall 9x below it during the rise).
    fl = []
    for adn, K in (('fuze', A.K_FUZE), ('anchor', A.K_ANCH)):
        for cl in (False, True):
            q = dict(I_pk=np.array([1.5e6]), ell=np.array([0.75]), tau=np.array([10e-6]), T_pk=np.array([32.0]),
                     f_end=np.array([0.2]), t_sw=np.array([10e-6]), K=np.array([K]), sync_rj=np.array([True]),
                     clamp=np.array([cl]), yfac=np.array([1.0]))
            ac = A.simulate(q, fd)
            fl.append(dict(adiabat=adn, floor=cl, a_pk_ad_um=float(ac['a_pk_ad'][0] * 1e6),
                           a_min_um=float(ac['a_min'][0] * 1e6), a_min_over_a_ad=float(ac['a_min'][0] / ac['a_pk_ad'][0]),
                           E_make_MJ=float(ac['E_make'][0] / 1e6), E_src_MJ=float(ac['E_src'][0] / 1e6),
                           Q_r06_charged=float(A.ledger(ac, 0.6)[0][0]),
                           Q_r06_free_heater=float(A.ledger(ac, 0.6, charge=False)[0][0]),
                           closure=float(ac['closure'][0])))
    out['floor_check_1p5MA_0p75m'] = fl
    json.dump(out, open(os.path.join(RES, 'stageA_benchmark.json'), 'w'), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main()
