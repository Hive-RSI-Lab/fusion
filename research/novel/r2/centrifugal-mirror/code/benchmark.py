#!/usr/bin/env python3
"""Benchmark: reproduce the reference reactor point of Schwartz et al. (arXiv 2304.01496, Table 5)
with upstream MCTrans++, check that the patched binary is identical with switches off, check the
Bosch-Hale implementation, settle the 68 / 125 / 140 MW question, and check linearity in length.
Writes results/reference.json and results/benchmark_patch_identity.json.
"""
import os, json, math, hashlib
import mct

OUT = os.path.join(mct.TRACK, 'results')
MEV = 1.602176634e-13  # J
AMU = 1.66053907e-27
E = 1.602176634e-19

# Reference point (paper Table 4 inputs): 5 MV, B_max 18 T / B_min 3 T, n_e 6e19, 2a = 25 cm, L 20 m, Zeff 3.
# The inner gap (1.5 m) is NOT in Table 4. It is an inference: it is the value with which the code reproduces
# Table 5 (upstream examples/Reactor.conf is a different design and is not used).
REF = dict(V=5e6, B_mid=3.0, B_throat=18.0, n20=0.6, width=0.25, gap=1.5, length=20.0, zeff=3.0)

# arXiv 2304.01496 Table 5, reactor column, exactly as printed (string, multiplier to SI/code units).
# The comparison counts a value as matching when the code value, rounded to the printed digits, equals it.
PRINTED = dict(Te_keV=('56', 1), Ti_keV=('45', 1), Mach=('4.5', 1), MachA=('1.25', 1), beta_pct=('0.27', 100),
               rho_star=('0.091', 1), E_kin=('290', 1e6), E_th=('74', 1e6), capacitance=('23', 1e-6),
               P_alpha_heat=('25', 1e6), Q_par_e=('19', 1e6), Q_par_i=('7.5', 1e6), Q_perp_i=('2.3', 1e6),
               P_brems=('2.2', 1e6), P_cyc=('2.6', 1e6), Q_cx=('81', 1e3), P_visc_heat=('9.0', 1e6),
               P_drive_cx=('2.1', 1e6), tau_E=('2.2', 1), n_neutral=('2.1e12', 1), nTtau=('5.9e21', 1),
               # throat-exhaust dependent entries
               P_drive_par=('8.6', 1e6), P_in=('20', 1e6), Q_sci=('7.0', 1), P_thermal=('170', 1e6),
               neutron_rate=('2.4e19', 1))
PAPER = {k: float(v) * m for k, (v, m) in PRINTED.items()}


def sig_digits(txt):
    """Number of significant digits printed (trailing zeros of an integer such as '290' are not significant)."""
    mant = txt.lower().split('e')[0].lstrip('0').replace('.', '') if '.' in txt else txt.lower().split('e')[0].strip('0')
    return max(1, len(mant.lstrip('0')))


def within_rounding(key, code_value):
    txt, mult = PRINTED[key]
    nd = sig_digits(txt)
    v = code_value / mult
    return float(f'{v:.{nd}g}') == float(txt)


def bosch_hale_dt(T):
    """Bosch & Hale 1992 DT reactivity, cm^3/s, T in keV (same coefficients as the C++ patch)."""
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * math.sqrt(xi / (mrc2 * T ** 3)) * math.exp(-3 * xi)


def nrl_dt(T):
    return 3.68e-12 * T ** (-2 / 3) * math.exp(-19.94 * T ** (-1 / 3))


def main():
    os.makedirs(OUT, exist_ok=True)
    conf = mct.config(REF['V'], REF['B_mid'], REF['B_throat'], REF['n20'], REF['width'], gap=REF['gap'],
                      length=REF['length'], zeff=REF['zeff'])
    pr, ptxt = mct.run(conf, binary='pristine', tag='bench_pristine')
    rr, rtxt = mct.run(conf, binary='r2', tag='bench_r2')
    ident = dict(identical=(ptxt == rtxt), sha256_pristine=hashlib.sha256(ptxt.encode()).hexdigest(),
                 sha256_r2_switches_off=hashlib.sha256(rtxt.encode()).hexdigest(), n_bytes=len(ptxt))
    with open(os.path.join(OUT, 'benchmark_patch_identity.json'), 'w') as f:
        json.dump(ident, f, indent=1)

    th, _ = mct.run(mct.config(REF['V'], REF['B_mid'], REF['B_throat'], REF['n20'], REF['width'], gap=REF['gap'],
                               length=REF['length'], zeff=REF['zeff'], exhaust=-1.0), binary='pristine', tag='bench_throat')

    # Table 5 comparison (mid-plane exhaust is the code default; throat exhaust reproduces the paper drive)
    comp = []
    for k, pv in PAPER.items():
        if k in pr:
            comp.append(dict(key=k, paper_printed=PRINTED[k][0], paper=pv, mctrans=pr[k], rel_err=pr[k] / pv - 1,
                             within_rounding=within_rounding(k, pr[k])))
    P_alpha = pr['P_alpha_fus']; P_n = pr['P_neutron']; P_fus = P_alpha + P_n
    neutron_rate = P_n / (14.1 * MEV)
    throat = dict(P_drive_par=th['P_drive_par_code'], P_in=th['P_drive_code'], Q_sci=th['Q_sci_code'],
                  R_exhaust=th['R_exhaust'], P_thermal_code=th['P_thermal_code'])
    for k in ('P_drive_par', 'P_in', 'Q_sci', 'P_thermal'):
        mk = 'P_thermal_code' if k == 'P_thermal' else k
        comp.append(dict(key=k + ' (throat exhaust)', paper_printed=PRINTED[k][0], paper=PAPER[k], mctrans=throat[mk],
                         rel_err=throat[mk] / PAPER[k] - 1, within_rounding=within_rounding(k, throat[mk])))
    comp.append(dict(key='neutron_rate (P_n / 14.1 MeV)', paper_printed=PRINTED['neutron_rate'][0], paper=PAPER['neutron_rate'],
                     mctrans=neutron_rate, rel_err=neutron_rate / PAPER['neutron_rate'] - 1,
                     within_rounding=within_rounding('neutron_rate', neutron_rate)))

    # 68 / 125 / 140 MW
    recon = dict(
        P_fus_alpha_plus_neutron_MW=P_fus / 1e6,
        P_alpha_birth_MW=P_alpha / 1e6, P_alpha_retained_MW=pr['P_alpha_heat'] / 1e6,
        P_alpha_prompt_loss_MW=pr['P_alpha_prompt'] / 1e6, P_neutron_MW=P_n / 1e6,
        from_Q_times_Pin_MW=th['Q_sci_code'] * th['P_drive_code'] / 1e6,
        Q_sci_throat=th['Q_sci_code'], P_in_throat_MW=th['P_drive_code'] / 1e6,
        from_5x_retained_alpha_MW=5 * pr['P_alpha_heat'] / 1e6,
        from_paper_neutron_rate_MW=PAPER['neutron_rate'] * 17.59 * MEV / 1e6,
        neutron_rate_code_per_s=neutron_rate,
        paper_rate_over_code_rate=PAPER['neutron_rate'] / neutron_rate,
        Q_sci_mid_exhaust_code_default=pr['Q_sci_code'], P_in_mid_exhaust_MW=pr['P_drive_code'] / 1e6,
        verdict=('140 MW = Q_sci x P_in with throat exhaust = full fusion power (alpha + neutron). '
                 '125 MW = 5 x retained alpha heating (omits prompt alpha loss). '
                 '68 MW = the paper neutron rate x 17.6 MeV; that rate is half of P_n / 14.1 MeV (factor-2 slip in the paper). '
                 'With the code-default exhaust at the plasma mid-radius the drive is ~3x larger and Q_sci ~2.2.'))

    # Ion barrier identity: MCTrans CentrifugalPotential vs W T_i/(T_i + Z T_e)
    tau = pr['Ti_keV'] / pr['Te_keV']; M = pr['Mach']; Rm = REF['B_throat'] / REF['B_mid']; Z = 1.0
    chi_code = 0.5 * (1 - 1 / Rm) * M ** 2 / (Z / tau + 1) / tau  # ion barrier / T_i, from the code's expression
    m_i = 2.5 * 1.67262192e-27  # MCTrans uses Mass * ProtonMass
    u = pr['u_ms']; W_keV = 0.5 * m_i * u ** 2 * (1 - 1 / Rm) / E / 1e3
    chi_formula = W_keV * pr['Ti_keV'] / (pr['Ti_keV'] + Z * pr['Te_keV']) / pr['Ti_keV']
    barrier = dict(chi_i_code=chi_code, chi_i_formula=chi_formula, rel_diff=chi_formula / chi_code - 1, W_keV=W_keV)

    # Bosch-Hale check against the published table value <sigma v>(10 keV) = 1.136e-16 cm^3/s
    bh10 = bosch_hale_dt(10.0)
    env = {'MCT_REACTIVITY': 'BH'}
    bhr, _ = mct.run(conf, env_extra=env, tag='bench_bh')
    # recompute alpha power from the code's own T_i, n, V with the python BH; compare with the patched C++
    n_cc = REF['n20'] * 1e14
    p_alpha_py = 5.6e-13 * (0.5 * n_cc) ** 2 * bosch_hale_dt(bhr['Ti_keV']) * bhr['volume_m3'] * 1e6  # W
    bh = dict(sigv_10keV_python=bh10, sigv_10keV_table=1.136e-16, rel_err=bh10 / 1.136e-16 - 1,
              bh_over_nrl_at_ref_Ti=bosch_hale_dt(pr['Ti_keV']) / nrl_dt(pr['Ti_keV']),
              patched_cpp_P_alpha=bhr['P_alpha_fus'], python_P_alpha_same_state=p_alpha_py,
              cpp_vs_python_rel=bhr['P_alpha_fus'] / p_alpha_py - 1,
              ref_point_BH=dict(Te=bhr['Te_keV'], Ti=bhr['Ti_keV'], P_fus_MW=(bhr['P_alpha_fus'] + bhr['P_neutron']) / 1e6,
                                Q_sci_mid=bhr['Q_sci_code']))

    # Linearity in L (used by the minimum-plant solve)
    lin = []
    for L in (10.0, 20.0, 40.0):
        c = mct.config(REF['V'], REF['B_mid'], REF['B_throat'], REF['n20'], REF['width'], gap=REF['gap'], length=L, zeff=REF['zeff'])
        r, _ = mct.run(c, env_extra={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': 5 / 7}, tag='bench_L')
        lin.append(dict(L=L, Te=r['Te_keV'], Ti=r['Ti_keV'], P_fus_per_m=(r['P_alpha_fus'] + r['P_neutron']) / L,
                        P_drive_per_m=r['P_drive_code'] / L, P_end_per_m=(r['Q_par_i'] + r['Q_par_e']) / L))

    ref = dict(inputs=REF, paper_table5=PAPER, comparison=comp, throat_exhaust=throat, reconciliation_68_125_140=recon,
               ion_barrier_identity=barrier, bosch_hale=bh, linearity_in_length=lin, patch_identity=ident,
               pristine_mid_exhaust=pr)
    with open(os.path.join(OUT, 'reference.json'), 'w') as f:
        json.dump(ref, f, indent=1)
    print('Table 5 comparison (pristine MCTrans++):')
    for c in comp:
        print(f"  {c['key']:34s} printed {c['paper_printed']:>7s}  code {c['mctrans']:.4g}  ({100 * c['rel_err']:+.1f}%)"
              f"  {'within rounding' if c['within_rounding'] else 'OUTSIDE rounding'}")
    print('68/125/140:', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in recon.items() if k != 'verdict'})
    print('barrier identity rel diff', barrier['rel_diff'])
    print('BH 10 keV rel err', bh['rel_err'], ' C++ vs python', bh['cpp_vs_python_rel'])
    print('patched binary identical with switches off:', ident['identical'])
    for l in lin:
        print('  L', l)


if __name__ == '__main__':
    main()
