"""Stage C analysis: (1) growth rates of the m=0 sausage mode fitted from the WarpX hybrid-PIC runs,
(2) a linear shear-stabilisation model applied to the reactor points from Stage A, through the
current flat-top and the energy-recovery ramp-down.

All numbers here are [N] (this code) unless a source is named in README.

Linear model (stated plainly; it is a criterion model, not an eigenvalue solve):
  gamma(k) = C0 * (v_A/a) * ka/sqrt(1+(ka)^2) * max(0, 1 - S(k)/S_c),   ka <= a/rho_i
  S(k)     = (dv_z/dr) / (k v_A)                (shear ratio; brief: stable for S > 0.1)
  FLR cut  : modes with k rho_i > 1 are taken as stable (kinetic ions), so the hardest mode is
             (ka)_max = a/rho_i and the shear needed across the column is
             Delta v / v_A = S_c * a/rho_i  (with dv_z/dr = Delta v / a).
  C0 is calibrated on the unsheared WarpX run (largest fitted rate over modes) when present.
Ramp-down along the Bennett adiabat (fixed N, gamma=5/3): T ~ I^2, a ~ I^-1.5, v_A ~ I,
B(a) ~ I^2.5, rho_i ~ I^-1.5 so a/rho_i is constant. Three flow scenarios:
  frozen   : Delta v constant           -> S ~ 1/I   (ramp-down helps)
  sustained: Delta v ~ v_A (gun-driven) -> S constant
  decaying : Delta v decays with e-time tau_d = ell / v_flow once the gun drive falls
"""
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phys as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('SFS_RES', os.path.join(HERE, '..', 'results'))
MU0 = 4e-7 * math.pi
S_C_LIST = [0.1, 0.2, 0.4]        # assumption: brief gives 0.1 (m=1, Shumlak-Hartman); scanned to 0.4 for m=0
C0_DEFAULT = 1.0                  # assumption if no WarpX calibration: gamma_max ~ v_A/a


# ---------------------------------------------------------------- (1) WarpX growth fits
def fit_growth(t, amp, tA, floor_mult=1.5, sat=0.25):
    """log-linear fit of a mode amplitude between t = 1 tA and saturation (amp > sat) or the end.
    Returns gamma*tA, the fit window, R^2, and initial/final/max amplitudes."""
    t = np.asarray(t); amp = np.asarray(amp)
    m = t >= 1.0 * tA
    if m.sum() < 5:
        return None
    tt, aa = t[m], np.maximum(amp[m], 1e-12)
    isat = np.argmax(aa > sat) if (aa > sat).any() else len(aa)
    tt, aa = tt[:max(isat, 5)], aa[:max(isat, 5)]
    y = np.log(aa)
    A = np.vstack([tt / tA, np.ones_like(tt)]).T
    coef, res, *_ = np.linalg.lstsq(A, y, rcond=None)
    yhat = A @ coef
    r2 = 1 - ((y - yhat) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-30)
    return dict(gamma_tA=float(coef[0]), t0_tA=float(tt[0] / tA), t1_tA=float(tt[-1] / tA), r2=float(r2),
                amp_start=float(aa[0]), amp_end=float(amp[-1]), amp_max=float(amp.max()),
                growth_factor=float(amp.max() / max(amp[m][0], 1e-12)))


def warpx_section():
    out = {}
    for f in sorted(glob.glob(os.path.join(RES, 'stageC_fB*_Vs*.json'))):
        if f.endswith('summary.json'):
            continue
        d = json.load(open(f))
        me, se = d['meta'], d['series']
        t = np.array(se['t']); amp = np.array(se['amp_a'])           # [nt, nmodes]
        tA = me['tA']; a = me['a']; Lz = me['Lz']
        shear_rate = me.get('shear_rate', me['Vs_over_vA'] * me['vA'] / a)
        modes = []
        for j in range(min(amp.shape[1], 6)):
            k = 2 * math.pi * (j + 1) / Lz
            fit = fit_growth(t, amp[:, j], tA)
            if fit is None:
                continue
            fit.update(mode=j + 1, ka=k * a, S=shear_rate / (k * me['vA']) if k > 0 else 0.0)
            modes.append(fit)
        am = np.array(se['a_mean'])
        name = os.path.basename(f)[:-5]
        ri = P.M_D * math.sqrt(me['T_eV'] * 1e-3 * P.KEV / P.M_D) / (P.QE * me['B_a'])
        out[name] = dict(fB=me['fB'], Vs_over_vA=me['Vs_over_vA'], n0=me['n0'], a_over_rho_i=a / ri,
                         tA_s=tA, a_over_di=me['a_over_di'],
                         t_end_tA=float(t[-1] / tA), nsteps=me['nsteps'], wall_s=me.get('wall_s'),
                         a_mean_start_mm=float(am[0] * 1e3), a_mean_end_mm=float(am[-1] * 1e3),
                         a_mean_max_mm=float(am.max() * 1e3), modes=modes,
                         gamma_tA_max=float(max(m['gamma_tA'] for m in modes)) if modes else None,
                         amp_max_any=float(amp[:, :6].max()))
    # shear suppression ratios relative to the unsheared run at the same fB
    for name, c in out.items():
        base = [v for v in out.values() if v['fB'] == c['fB'] and v['n0'] == c['n0'] and v['Vs_over_vA'] == 0.0]
        if base and c['modes']:
            b = {m['mode']: m for m in base[0]['modes']}
            for m in c['modes']:
                g0 = b.get(m['mode'], {}).get('gamma_tA')
                m['gamma_over_gamma0'] = (m['gamma_tA'] / g0) if (g0 and g0 > 0.02) else None
    return out


def calibrate_C0(wx):
    """C0 = (max growth over modes in the unsheared equilibrium run) / (ka/sqrt(1+ka^2)) at that mode."""
    # any unsheared equilibrium run (fB = 1) at any density; the first with a clean exponential wins
    first = (None, None, None)
    for name, c in sorted(wx.items(), key=lambda kv: -kv[1]['a_over_rho_i']):
        if c['fB'] == 1.0 and c['Vs_over_vA'] == 0.0 and c['modes']:
            good = [q for q in c['modes'] if q['r2'] > 0.8 and q['growth_factor'] >= 3] or c['modes']
            m = max(good, key=lambda q: q['gamma_tA'])
            if m['gamma_tA'] > 0.02 and m['r2'] > 0.8 and m['growth_factor'] >= 3:
                return m['gamma_tA'] / (m['ka'] / math.sqrt(1 + m['ka'] ** 2)), name, m
            if first[0] is None and first[1] is None:
                first = (None, name, m)
    return first


# ---------------------------------------------------------------- (2) reactor-point linear model
def rho_i(T_keV, B, m=P.M_DT):
    return m * math.sqrt(T_keV * P.KEV / m) / (P.QE * B)


def reactor_point(I, T_keV, a, ell, tau, t_ramp, C0, f_end_model):
    B_a = MU0 * I / (4 * math.pi * a)                       # Bennett profile, B_theta at r = a
    vA = P.v_alfven_bennett(T_keV)
    ri = rho_i(T_keV, B_a)
    ka_max = a / ri
    tA = a / vA
    # Alfven times in flat-top and in a linear ramp I -> 0.1 I (rate v_A/a ~ I^2.5 on the adiabat)
    x = np.linspace(0, 1, 2001)
    ramp_int = np.trapezoid((1 - 0.9 * x) ** 2.5, x)
    N_flat = tau / tA
    N_ramp = t_ramp / tA * ramp_int
    out = dict(I_MA=I / 1e6, T_keV=T_keV, a_um=a * 1e6, ell_m=ell, B_a_T=B_a, vA_ms=vA, rho_i_um=ri * 1e6,
               a_over_rho_i=ka_max, tA_ns=tA * 1e9, N_alfven_flat=N_flat, N_alfven_ramp=N_ramp,
               N_alfven_total=N_flat + N_ramp, gamma_unstab_max_vA_over_a=C0 * ka_max / math.sqrt(1 + ka_max ** 2),
               f_end_in_StageA=f_end_model)
    out['efolds_if_unstabilised'] = out['gamma_unstab_max_vA_over_a'] * out['N_alfven_total']
    req = {}
    for Sc in S_C_LIST:
        dv = Sc * ka_max                                 # Delta v / v_A across the column
        req[f'S_c={Sc:g}'] = dict(dv_over_vA=dv, f_end_min_unidirectional=dv / 2,
                                 consistent_with_StageA_f_end=bool(dv / 2 <= f_end_model + 1e-9))
    out['required_shear'] = req
    # ramp-down scenarios: S(t)/S(0) along a linear current ramp, flow decays with tau_d = ell/v_flow
    I_frac = 1 - 0.9 * x
    t = x * t_ramp
    scen = {}
    for flow, Srel in (('frozen', 1 / I_frac), ('sustained', np.ones_like(x))):
        scen[flow] = dict(S_min_over_S0=float(Srel.min()))
    v_flow = max(f_end_model, 0.05) * 2 * vA            # mean outflow ~ 2 f_end v_A (the Stage A end-loss closure)
    tau_d = ell / v_flow
    for lab, td in (('decaying_tau_transit', tau_d), ('decaying_tau_0.3transit', 0.3 * tau_d)):
        Srel = np.exp(-t / td) / I_frac                  # flow decays, v_A falls with I
        # residual growth once S < S_c, for a column started at S0 = 1.5 S_c (50 % margin)
        ef = {}
        for Sc in S_C_LIST:
            S = 1.5 * Sc * Srel
            g = out['gamma_unstab_max_vA_over_a'] * np.maximum(0, 1 - S / Sc)   # in v_A/a units (at peak)
            rate = g * (vA / a) * I_frac ** 2.5                                  # v_A/a ~ I^2.5
            ef[f'S_c={Sc:g}'] = float(np.trapezoid(rate, t))
        scen[lab] = dict(tau_d_us=td * 1e6, S_min_over_S0=float(Srel.min()),
                         efolds_in_ramp_with_50pct_margin=ef)
    out['rampdown'] = scen
    return out


def fuze_reference():
    """FuZE quiescent period in Alfven times, for the extrapolation factor [M inputs from sources in README]."""
    T, a, t_q = 1.5, 3e-3, 8e-6       # Te~Ti 1-2 keV, a~3 mm, steady neutrons up to 8 us (poster)
    vA = P.v_alfven_bennett(T, m_i=P.M_D)
    return dict(T_keV=T, a_mm=a * 1e3, quiescent_us=t_q * 1e6, vA_ms=vA, tA_ns=a / vA * 1e9,
                N_alfven=t_q / (a / vA))


def main():
    wx = warpx_section()
    C0, cal_run, cal_mode = calibrate_C0(wx)
    C0_used = C0 if C0 is not None else C0_DEFAULT
    summ = {'warpx_runs': wx, 'C0_calibrated': C0, 'C0_calibration_run': cal_run,
            'C0_calibration_mode': cal_mode, 'C0_used': C0_used, 'S_c_scanned': S_C_LIST,
            'fuze_reference': fuze_reference()}
    sa = os.path.join(RES, 'stageA_summary.json')
    pts = {}
    if os.path.exists(sa):
        S = json.load(open(sa))
        for cname, c in S['cases'].items():
            r = c.get('best_r0.6_3MV')
            if not r:
                continue
            pts[cname] = reactor_point(r['I_pk'], r['T_pk'], r['a_min'], r['ell'], r['tau'], r['t_ramp'],
                                       C0_used, r['f_end'])
            pts[cname]['Q_eng_r0.6'] = r['Q']
    # the brief's round-1 anchor (Shumlak poster: 2 MA, 32 keV, a = 120 um, L = 75 cm) for reference
    pts['poster_anchor'] = reactor_point(2e6, 32.0, 120e-6, 0.75, 3e-6, 1.5e-6, C0_used, 0.2)
    summ['reactor_points'] = pts
    fz = summ['fuze_reference']['N_alfven']
    for v in pts.values():
        v['extrapolation_vs_FuZE_alfven_times'] = v['N_alfven_total'] / fz
    json.dump(summ, open(os.path.join(RES, 'stageC_summary.json'), 'w'), indent=1, default=float)
    # console digest
    for n, c in wx.items():
        print(n, 'a/rho_i %.1f' % c['a_over_rho_i'], 'gamma_tA_max', c['gamma_tA_max'], 'amp_max', round(c['amp_max_any'], 4),
              'a_mean', round(c['a_mean_start_mm'], 3), '->', round(c['a_mean_end_mm'], 3))
        for m in c['modes']:
            print('   mode', m['mode'], 'ka %.2f S %.3f gamma*tA %.3f r2 %.2f gf %.2f' %
                  (m['ka'], m['S'], m['gamma_tA'], m['r2'], m['growth_factor']), 'g/g0', m.get('gamma_over_gamma0'))
    print('C0', C0, 'used', C0_used, 'FuZE N_alfven', round(fz))
    for n, v in pts.items():
        print(n, 'a/rho_i %.1f  N_A %.3g  x FuZE %.1f' % (v['a_over_rho_i'], v['N_alfven_total'],
                                                          v['extrapolation_vs_FuZE_alfven_times']),
              {k: round(q['dv_over_vA'], 2) for k, q in v['required_shear'].items()})


if __name__ == '__main__':
    main()
