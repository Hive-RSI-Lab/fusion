"""Recompute round-1 Astra B (ash-breathing QI stellarator) with measured ISS04 renormalisation.
Ledger ported from round-1 scripts/astra/c2_stell.py (same constants). tau_tr is now from ISS04, not assumed.
Two ways to set tau:
  SC: self-consistent, P_loss = W/tau (Stellaris method).
  FP: P fixed at 86 MW (round-1 critic's method).
Writes results/astra_b.json and results/astra_b_scan.csv."""
import csv, json, os
import numpy as np
from scipy.optimize import brentq
from fus import sigv, E, keV, mu0
from iss04 import iss04, tau_sc

T0 = 15.0; V0 = 80.0; B0 = 6.0; BETA0 = 0.05
fa = 0.95; eta_h = 0.6; other = 20e6; Psyn = 5e6; Pimp = 3e6
EDT = E['DT']


def make(T=T0, V=V0, B=B0, beta=BETA0):
    sv = float(sigv(T, 'DT'))
    p = beta * B**2 / (2 * mu0)

    def state(f):
        ne = p / (T * keV * (2 - f)); nDT = ne * (1 - 2 * f)
        Pf = 0.25 * nDT**2 * sv * EDT * V
        W = 1.5 * p * V
        Pbr = 5.35e-37 * ne**2 * (1 + 2 * f) * np.sqrt(T) * V
        return ne, nDT, Pf, W, Pbr

    def ledger(f, tau):
        ne, nDT, Pf, W, Pbr = state(f)
        Ph = W / tau + Pbr + Psyn + Pimp - 0.2 * fa * Pf
        rec = max(Ph, 0) / eta_h + other
        gross = 0.42 * (Pf + max(Ph, 0))
        return Pf, Ph, gross / rec

    def f_steady(rho, tau):
        if rho == 0:
            return 0.0
        def g(f):
            ne, nDT, Pf, W, Pbr = state(f)
            tauE = W / (W / tau + Pbr + Psyn + Pimp)
            return f - 0.25 * nDT**2 * sv * rho * tauE / ne
        return brentq(g, 0, 0.4999)

    def Q(rho, tau):
        return ledger(f_steady(rho, tau), tau)[2]
    return dict(p=p, state=state, ledger=ledger, f_steady=f_steady, Q=Q, sv=sv)


def geom(V, A):
    a = (V / (2 * np.pi**2 * A)) ** (1 / 3)
    return a, A * a


def tau_iss(m, V, A, B, iota, f_ren, mode, ash_f=0.0):
    a, R = geom(V, A)
    ne, nDT, Pf, W, Pbr = m['state'](ash_f)
    n19 = ne / 1e19
    if mode == 'SC':
        return tau_sc(a, R, n19, B, W / 1e6, iota, f_ren)
    return iss04(a, R, n19, B, 86.0, iota, f_ren)


def Q_at(m, V, A, B, iota, f_ren, rho, mode='SC'):
    tau = tau_iss(m, V, A, B, iota, f_ren, mode)
    return tau, m['Q'](rho, tau)


N_SUDO_STELLARIS_A = 3.17e20   # Stellaris point A volume-averaged n_e, stated as n_Sudo ratio 1.00 (evidence stel-1, stel-4) [X]
TAU_CAL = 1.46 / 1.263          # paper tau / our SC ISS04 tau at the paper point (review finding B) [N]


def stellaris_scale():
    """Same ledger at Stellaris point A geometry (V 425 m3, B 9 T, <beta> 2.76%, A 9.8) with
    self-consistent ISS04; house load = fixed + fraction of gross (a 1 GWe plant does not run on 20 MW).
    Review finding C: at fixed <beta> a lower T means a higher n_e, so the best T must respect the density limit.
    Cases:
      cap_fixed   (headline): n_e <= 3.17e20, the Stellaris point-A density, which the paper puts at n_Sudo ratio 1.00
      uncapped    (first-pass method, kept for comparison)
      cap_sudo_P: n_e <= 0.25 sqrt(P B / (a^2 R)) 1e20 with P = W/tau (our own loss power)
      cap_fixed_taucal: cap_fixed with tau scaled by 1.46/1.263 (our ISS04 reads 14% low at the paper point)"""
    V, B, beta, A = 425.0, 9.0, 0.0276, 12.74 / 1.3
    a_m, R_m = 1.3, 12.74
    Pf = {T: round(make(T=T, V=V, B=B, beta=beta)['state'](0)[2] / 1e6, 0) for T in (12, 15, 17)}
    Tgrid = [float(t) for t in np.arange(6.0, 20.01, 0.5)]
    cases = {}
    for case in ('cap_fixed', 'uncapped', 'cap_sudo_P', 'cap_fixed_taucal'):
        rows = []
        for fr in (0.8, 1.0, 1.15):
            for frac, fixed in ((0.05, 20e6), (0.10, 50e6), (0.15, 50e6)):
                best = None
                for T in Tgrid:
                    mm = make(T=T, V=V, B=B, beta=beta)
                    tau = tau_iss(mm, V, A, B, 0.9, fr, 'SC')
                    if case == 'cap_fixed_taucal':
                        tau *= TAU_CAL
                    f = mm['f_steady'](3, tau)
                    ne, nDT, Pf_, W, Pbr = mm['state'](f)
                    nlim = {'cap_fixed': N_SUDO_STELLARIS_A, 'cap_fixed_taucal': N_SUDO_STELLARIS_A,
                            'uncapped': float('inf'),
                            'cap_sudo_P': 0.25 * np.sqrt((W / tau) / 1e6 * B / (a_m**2 * R_m)) * 1e20}[case]
                    if ne > nlim:
                        continue
                    Pfus, Ph, _ = mm['ledger'](f, tau)
                    gross = 0.42 * (Pfus + max(Ph, 0))
                    Q = gross / (max(Ph, 0) / eta_h + fixed + frac * gross)
                    if best is None or Q > best['Q_eng']:
                        best = dict(f_ren=fr, house_frac=frac, house_fixed_MW=fixed / 1e6, T=T, ne_1e20=round(ne / 1e20, 2),
                                    n_limit_1e20=round(nlim / 1e20, 2) if np.isfinite(nlim) else None,
                                    tau_s=round(tau, 3), Pf_MW=round(Pfus / 1e6), P_heat_MW=round(max(Ph, 0) / 1e6, 1),
                                    Q_eng=round(Q, 2))
                rows.append(best)
        cases[case] = rows
    # tau check vs paper: SC ISS04 at paper W 504.65 MJ, n 3.17e20, a 1.3, R 12.74, iota 0.9, f_ren 1
    tc = round(tau_sc(1.3, 12.74, 31.7, 9.0, 504.65, 0.9, 1.0), 3)
    # Sudo check at paper point: P from P/S 1.18 MW/m2 x S 327 m2 (paper) and from W/tau_ours
    sudo = dict(P_paper_MW=round(1.18 * 327, 0),
                n_sudo_paper_P_1e20=round(0.25 * np.sqrt(1.18 * 327 * B / (a_m**2 * R_m)), 2),
                n_sudo_ourP_1e20=round(0.25 * np.sqrt(504.65 / tc * B / (a_m**2 * R_m)), 2),
                n_paper_1e20=3.17)
    return dict(Pf_MW_T=Pf, tau_check=dict(ours=tc, paper=1.46, ratio=round(tc / 1.46, 3)), sudo_check=sudo,
                T_grid=[Tgrid[0], Tgrid[-1], 0.5], rows=cases['cap_fixed'], cases=cases)


def main():
    os.makedirs('results', exist_ok=True)
    m = make()
    out = {}
    # ---- benchmark the port against round 1 (critic table: Q_eng vs tau, clean and rho=5; proposer: rho=10)
    out['port_check'] = {
        'clean': {t: round(m['Q'](0, t), 2) for t in (0.33, 0.5, 0.66, 1.0)},
        'rho5': {t: round(m['Q'](5, t), 2) for t in (0.33, 0.5, 0.66, 1.0)},
        'round1_published_clean': {0.33: 0.63, 0.5: 0.89, 0.66: 1.19, 1.0: 2.13},
        'round1_published_rho5': {0.33: 0.61, 0.5: 0.83, 0.66: 1.06, 1.0: 1.65},
    }
    out['critic_iss04_fixedP'] = {A: round(iss04(*geom(80, A), 14.9, 6, 86, 1.0), 3) for A in (6, 8, 10, 12)}
    W = 1.5 * m['p'] * V0
    out['design_point'] = dict(p_Pa=m['p'], W_MJ=W / 1e6, ne=m['state'](0)[0], Pf_MW=m['state'](0)[2] / 1e6,
                               Pbr_MW=m['state'](0)[4] / 1e6)
    # review minor point: ISS04 P is total absorbed power, the ledger adds P_br on top of W/tau (double count).
    # Size of that double count at f_ren 1, A 10, iota 0.9 (SC):
    _t = tau_iss(m, V0, 10, B0, 0.9, 1.0, 'SC')
    out['brem_double_count'] = dict(Pbr_MW=round(m['state'](0)[4] / 1e6, 2), W_over_tau_MW=round(W / _t / 1e6, 0),
                                    Q_eng_with=round(m['Q'](0, _t), 4),
                                    Q_eng_without=round(m['ledger'](0, W / (W / _t - m['state'](0)[4]))[2], 4))
    # ---- main scan
    rows = []
    for mode in ('SC', 'FP'):
        for A in (6, 8, 10, 12):
            for iota in (0.8, 0.9, 1.0):
                for fr in (0.8, 1.0, 1.1, 1.15, 1.4, 2.7, 3.4):
                    for rho in (0, 3, 5):
                        tau, Q = Q_at(m, V0, A, B0, iota, fr, rho, mode)
                        rows.append(dict(mode=mode, A=A, iota=iota, f_ren=fr, rho=rho, tau_s=round(tau, 4),
                                         P_loss_MW=round(W / tau / 1e6, 1), Q_eng=round(Q, 3)))
    with open('results/astra_b_scan.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    # headline: measured f_ren band, A 6-12, iota 0.8-1.0, rho 0-5 (SC)
    def band(mode, frs, rhos=(0, 3, 5)):
        sel = [r for r in rows if r['mode'] == mode and r['f_ren'] in frs and r['rho'] in rhos]
        return dict(tau_min=min(r['tau_s'] for r in sel), tau_max=max(r['tau_s'] for r in sel),
                    Q_min=min(r['Q_eng'] for r in sel), Q_max=max(r['Q_eng'] for r in sel))
    out['band_measured_SC'] = band('SC', (0.8, 1.0, 1.1))
    out['band_measured_FP'] = band('FP', (0.8, 1.0, 1.1))
    out['band_design_claims_SC'] = band('SC', (1.15, 1.4))
    # f_ren needed for Q_eng = 1 and 3 (SC, rho=3), over A and iota
    need = []
    for A in (6, 8, 10, 12):
        for iota in (0.8, 0.9, 1.0):
            for Qt in (1.0, 3.0):
                for rho in (0, 3):
                    try:
                        fr = brentq(lambda x: Q_at(m, V0, A, B0, iota, x, rho)[1] - Qt, 0.3, 20)
                    except ValueError:
                        fr = float('nan')
                    need.append(dict(A=A, iota=iota, Q_target=Qt, rho=rho, f_ren_needed=round(fr, 3)))
    out['f_ren_needed'] = need
    # ---- best operating point at fixed V=80, B=6: free beta and T (SC, rho=3).
    # Review: the first-pass grid (T 6-25, beta <= 5%) peaked at its edges. Grid is now T 4-30 keV and
    # beta 0.5-10%; the headline keeps beta <= 5% (design range), the <=10% optimum is reported beside it.
    best = {}; best10 = {}
    for fr in (1.0, 1.1, 1.4):
        bQ = (-1, None); bQ10 = (-1, None)
        for T in np.arange(4, 30.01, 1.0):
            for beta in np.arange(0.005, 0.1001, 0.0025):
                mm = make(T=T, beta=beta)
                tau = tau_iss(mm, V0, 10, B0, 0.9, fr, 'SC')
                Q = mm['Q'](3, tau)
                d = dict(T=float(T), beta=round(float(beta), 4), tau=round(tau, 3), Q_eng=round(Q, 3),
                         Pf_MW=round(mm['state'](0)[2] / 1e6, 1))
                if Q > bQ10[0]:
                    bQ10 = (Q, d)
                if beta <= 0.0501 and Q > bQ[0]:
                    bQ = (Q, d)
        best[fr] = bQ[1]; best10[fr] = bQ10[1]
    out['best_free_beta_T_V80_B6'] = best
    out['best_free_beta_T_V80_B6_beta_le_10pct'] = best10
    out['best_grid'] = dict(T_keV=[4, 30, 1], beta=[0.005, 0.10, 0.0025])
    # ---- how big must a QI machine be at f_ren=1 (A=10, iota 0.9, rho 3, beta 5%, T free 10-20) for Q_eng 1 and 3
    size = {}
    for B in (6.0, 9.0):
        for Qt in (1.0, 3.0):
            def gap(lnV):
                V = np.exp(lnV)
                q = max(make(T=T, V=V, B=B, beta=0.05)['Q'](3, tau_iss(make(T=T, V=V, B=B, beta=0.05), V, 10, B, 0.9, 1.0, 'SC'))
                        for T in (10, 12, 15, 20))
                return q - Qt
            try:
                size[f'B{B:.0f}_Q{Qt:.0f}'] = round(float(np.exp(brentq(gap, np.log(20), np.log(5000)))), 0)
            except ValueError:
                size[f'B{B:.0f}_Q{Qt:.0f}'] = None
    out['V_needed_m3_fren1_beta5pct'] = size
    out['stellaris_scale'] = stellaris_scale()
    json.dump(out, open('results/astra_b.json', 'w'), indent=1, default=str)
    pc = out['port_check']
    print('port check clean:', pc['clean'], ' round-1:', pc['round1_published_clean'])
    print('port check rho5 :', pc['rho5'], ' round-1:', pc['round1_published_rho5'])
    print('critic fixed-P ISS04 by A:', out['critic_iss04_fixedP'])
    print('design point:', {k: round(v, 3) if v < 1e6 else f'{v:.3e}' for k, v in out['design_point'].items()})
    for k in ('band_measured_SC', 'band_measured_FP', 'band_design_claims_SC'):
        print(k, out[k])
    print('f_ren needed (A=10, iota=0.9):', [n for n in need if n['A'] == 10 and n['iota'] == 0.9])
    fr_all = [n['f_ren_needed'] for n in need if n['Q_target'] == 1.0]
    print('f_ren for Q_eng=1 over all A, iota, rho 0-3:', min(fr_all), '-', max(fr_all))
    print('best free beta/T at V=80,B=6 (beta<=5%):', best)
    print('  same, beta<=10%:', best10)
    print('brem double count:', out['brem_double_count'])
    print('V needed at f_ren=1:', size)
    ss = out['stellaris_scale']
    print('Stellaris-scale benchmark Pf (ours vs paper 2700 MW):', ss['Pf_MW_T'], ' tau check:', ss['tau_check'])
    print('Sudo check:', ss['sudo_check'])
    for case, rows_ in ss['cases'].items():
        print(' case', case)
        for r in rows_:
            print('  ', r)


if __name__ == '__main__':
    main()
