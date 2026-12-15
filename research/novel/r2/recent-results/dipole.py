"""Recompute round-1 dipole point (tau=0.65 s, beta=0.40 at 3 T, V=30 m3) against what is measured
and against the 2026 Simpson D-T dipole design. Ledger ported from round-1 scripts/astra/c3_dipole.py.
Writes results/dipole.json and results/dipole_scan.csv."""
import csv, json, os
import numpy as np
from scipy.optimize import brentq
from fus import sigv, E, keV, mu0

EDT = E['DT']; eta_h = 0.6; Psyn = 2e6; Pimp = 3e6; fa = 0.9


def ledger(p, T=15.0, V=30.0, tau=0.65, other=25e6, f=0.0, peak=1.0, Ppump=0.0):
    """0-D ledger; p = volume-average pressure (Pa); peak = <p^2>/<p>^2 applied to fusion power only."""
    sv = float(sigv(T, 'DT'))
    ne = p / (T * keV * (2 - f)); nDT = ne * (1 - 2 * f)
    Pf = 0.25 * nDT**2 * sv * EDT * V * peak
    W = 1.5 * p * V
    Pbr = 5.35e-37 * ne**2 * (1 + 2 * f) * np.sqrt(T) * V * peak
    Ploss = (W / tau if np.isfinite(tau) else 0.0)
    Ph = Ploss + Pbr + Psyn + Pimp - 0.2 * fa * Pf
    rec = max(Ph, 0) / eta_h + other + Ppump
    gross = 0.42 * (Pf + max(Ph, 0))
    return dict(Pf=Pf, Ph=Ph, Q=gross / rec, ne=ne, W=W)


def fsteady(rho, p, T=15.0, V=30.0, tau=0.65):
    sv = float(sigv(T, 'DT'))
    def g(f):
        ne = p / (T * keV * (2 - f)); nDT = ne * (1 - 2 * f); W = 1.5 * p * V
        Pbr = 5.35e-37 * ne**2 * (1 + 2 * f) * np.sqrt(T) * V
        tauE = W / (W / tau + Pbr + Psyn + Pimp)
        return f - 0.25 * nDT**2 * sv * rho * tauE / ne
    return brentq(g, 0, 0.4999)


def p_of_beta(beta, B):
    return beta * B**2 / (2 * mu0)


# Simpson 2026 designs [X], numbers as given in the paper (Table 5/6; evidence.csv dip-6, dip-7, dip-8).
# Up = plasma stored energy stated in Table 6; Pbrem = bremsstrahlung power, Table 6.
SIMPSON = {
    'A': dict(V=1.36e4, beta=0.0437, Pfus=667e6, Paux=44.5e6, tau=3.5, gross=296e6, net=208e6, Up=543e6, Pbrem=21.5e6),
    'B': dict(V=7.41e3, beta=0.0484, Pfus=237e6, Paux=15.8e6, tau=5.9, gross=106e6, net=74.5e6, Up=263e6, Pbrem=9.5e6),
}


def main():
    os.makedirs('results', exist_ok=True)
    out = {}
    p1 = 2 * 3e20 * 15 * keV
    # ---- port check against round 1
    r1 = {'no_ash': round(ledger(p1)['Q'], 2)}
    for rho in (5, 10, 20, 40):
        r1[f'rho{rho}'] = round(ledger(p1, f=fsteady(rho, p1))['Q'], 2)
    out['port_check'] = dict(ours=r1, round1_published={'no_ash': 4.29, 'rho5': 2.59, 'rho10': 1.93, 'rho20': 1.34, 'rho40': 0.91})
    out['round1_point'] = dict(p_Pa=p1, beta_at_3T=p1 * 2 * mu0 / 9, Pf_MW=ledger(p1)['Pf'] / 1e6,
                               power_density_MW_m3=ledger(p1)['Pf'] / 1e6 / 30, nTtau_keVsm3=3e20 * 15 * 0.65)
    # ---- Simpson designs: implied <p>, ledger benchmark on gross electric
    sim = {}
    for k, s in SIMPSON.items():
        # <p> from the paper's stated stored energy (review finding A). The round-2 first pass inferred
        # W = tau (Paux + Pfus/5), which leaves P_brem inside the transport loss; kept as a cross-check.
        W = s['Up']; p = 2 * W / (3 * s['V'])
        W_inf = s['tau'] * (s['Paux'] + s['Pfus'] / 5)
        W_inf_minus_brem = s['tau'] * (s['Paux'] + s['Pfus'] / 5 - s['Pbrem'])
        p_inf = 2 * W_inf / (3 * s['V'])
        Beff = np.sqrt(2 * mu0 * p / s['beta'])
        gross_ours = 0.42 * (s['Pfus'] + s['Paux'])
        rec_paper = s['gross'] - s['net']
        other_implied = rec_paper - s['Paux'] / eta_h
        # flat-profile Pfus from that <p> at T 10-20 keV -> implied peaking <p^2>/<p>^2
        peak = {T: s['Pfus'] / ledger(p, T=T, V=s['V'], tau=s['tau'])['Pf'] for T in (10, 15, 20)}
        peak_inf = {T: s['Pfus'] / ledger(p_inf, T=T, V=s['V'], tau=s['tau'])['Pf'] for T in (10, 15, 20)}
        sim[k] = dict(W_MJ_paper=W / 1e6, p_avg_kPa=p / 1e3, B_eff_T=Beff,
                      W_MJ_inferred_first_pass=W_inf / 1e6, W_MJ_inferred_minus_brem=W_inf_minus_brem / 1e6,
                      p_avg_kPa_first_pass=p_inf / 1e3, implied_peaking_first_pass=peak_inf,
                      power_density_MW_m3=s['Pfus'] / 1e6 / s['V'],
                      Q_eng_paper=s['gross'] / rec_paper, Q_plasma=s['Pfus'] / s['Paux'],
                      gross_ours_MW=gross_ours / 1e6, gross_paper_MW=s['gross'] / 1e6,
                      gross_ratio=gross_ours / s['gross'], other_implied_MW=other_implied / 1e6,
                      Q_eng_ours_other25=gross_ours / (s['Paux'] / eta_h + 25e6),
                      implied_peaking_by_T=peak)
    out['simpson'] = sim
    out['round1_vs_simpsonA'] = dict(pressure_ratio=p1 / (sim['A']['p_avg_kPa'] * 1e3),
                                     power_density_ratio=out['round1_point']['power_density_MW_m3'] / sim['A']['power_density_MW_m3'])
    # ---- round-1 geometry (V=30, 3 T) at design-paper beta and scanned tau: flat, and the 15 keV peaking
    # implied by Simpson B (low) and A (high) from the paper U_p
    pkB = round(sim['B']['implied_peaking_by_T'][15], 2); pkA = round(sim['A']['implied_peaking_by_T'][15], 2)
    peaks = (1.0, pkB, pkA)
    rows = []
    for beta in (0.0437, 0.0484, 0.1, 0.2, 0.4):
        for tau in (0.65, 1.0, 3.5, 5.9, float('inf')):
            for pk in peaks:
                r = ledger(p_of_beta(beta, 3.0), tau=tau, peak=pk)
                rows.append(dict(beta=beta, tau_s=tau, peak=pk, p_kPa=round(p_of_beta(beta, 3) / 1e3, 1),
                                 Pf_MW=round(r['Pf'] / 1e6, 2), Q_eng=round(r['Q'], 3)))
    with open('results/dipole_scan.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    out['scan_V30_B3'] = rows
    def band(pk):
        sel = [r for r in rows if r['peak'] == pk and r['beta'] in (0.0437, 0.0484) and r['tau_s'] in (0.65, float('inf'))]
        return dict(peak=pk, Pf_MW=[min(r['Pf_MW'] for r in sel), max(r['Pf_MW'] for r in sel)],
                    Q_eng=[min(r['Q_eng'] for r in sel), max(r['Q_eng'] for r in sel)])
    out['headline_V30_B3_design_beta'] = dict(flat=band(1.0), peaked_simpsonB=band(pkB), peaked_simpsonA=band(pkA),
                                              note='tau 0.65 s to inf, <beta> 4.37-4.84%, T 15 keV, 25 MW house load')
    need = {}
    for tau in (0.65, 3.5, float('inf')):
        for pk in peaks:
            for Qt in (1.0, 3.0):
                try:
                    b = brentq(lambda x: ledger(p_of_beta(x, 3.0), tau=tau, peak=pk)['Q'] - Qt, 1e-3, 3.0)
                except ValueError:
                    b = None
                need[f'tau{tau}_peak{pk:.2f}_Q{Qt:.0f}'] = None if b is None else round(b, 3)
    out['beta_needed_V30_B3'] = need
    # ---- measured gap: thermal LDX vs round-1 point
    out['gap_vs_measured'] = dict(
        nT_round1=3e20 * 15, nT_LDX_thermal=1e18 * 0.2, nT_gap=3e20 * 15 / (1e18 * 0.2),
        note='round-1 tau 0.65 s and beta 0.40 match RT-1/LDX hot-electron values (tau_hot 0.6 s, local beta 0.2-0.7), not thermal D-T ions')
    json.dump(out, open('results/dipole.json', 'w'), indent=1, default=str)
    print('port check ours:', r1); print('round-1 published:', out['port_check']['round1_published'])
    print('round-1 point:', {k: f'{v:.3g}' for k, v in out['round1_point'].items()})
    for k, s in sim.items():
        print('Simpson', k, {kk: (f'{vv:.3g}' if not isinstance(vv, dict) else {t: round(x, 2) for t, x in vv.items()}) for kk, vv in s.items()})
    print('round-1 vs Simpson A:', {k: round(v, 1) for k, v in out['round1_vs_simpsonA'].items()})
    for r in rows:
        if r['beta'] in (0.0437, 0.0484) and r['tau_s'] in (0.65, float('inf')):
            print('  ', r)
    print('headline (V=30, 3 T, design beta):', out['headline_V30_B3_design_beta'])
    print('beta needed (V=30, 3 T):', need)


if __name__ == '__main__':
    main()
