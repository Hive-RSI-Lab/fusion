"""Benchmarks B1-B6: the 0-D model and its ingredients against published
results. Writes results/benchmarks.json."""
from _common import dump, np
from dataclasses import replace
from frc import physics as ph
from frc.shot import Machine, simulate, run
from frc.reactivity import sv
from frc.constants import mu0, keV
from frc.circuit import ringback_analytic, ringback_ode

out = {}

# ---- B1: adiabatic compression. (a) lossless ODE vs Spencer closed form;
# (b) Spencer at FRX-C/LSM field ratio (0.4 -> 2 T, CR 5) vs measured ~4x T.
b1 = []
for CR in [2, 3, 5, 7]:
    m = Machine(fuel='DD', n1=1e21, Tt1=0.4, TiTe=1.0, CR=CR, f_tau=1e6,
                t_r=20e-6, t_d=0.0, B2max=100.0)
    r = simulate(m)
    sp = ph.spencer_ratios(CR, m.eps, m.x_s1)
    pk = r['peak']
    T_ode = (pk['Ti']+pk['Te'])/m.Tt1
    b1.append(dict(CR=CR, T_ratio_ode=T_ode, T_ratio_spencer=sp['T'],
                   n_ratio_ode=pk['nm']/m.n1, n_ratio_spencer=sp['n'],
                   l_ratio_ode=pk['ls']/r['ls1'], l_ratio_spencer=sp['l'],
                   x_ratio_ode=pk['x']/m.x_s1, x_ratio_spencer=sp['x_s']))
out['B1_lossless_vs_spencer'] = b1
sp5 = ph.spencer_ratios(5.0, 0.25, 0.8)
out['B1_FRXC_LSM'] = dict(
    field='0.4 -> 2 T in 55 us (OSTI 5424187) => CR <= 5 [M]',
    T_rise_measured='about 4x [M] (Ma et al. 2022, citing FRX-C/LSM)',
    T_rise_spencer_CR5={str(e): ph.spencer_ratios(5.0, e, 0.8)['T'] for e in (0.0, 0.25, 0.5, 1.0)},
    note='Spencer T ratio at CR 5 for x_s1=0.8 over eps in [0,1]')

# ---- B2: Slough IPA-C fusion-yield prediction, eqs (1),(3),(5),(7),(9)
B, Ti, Ep, psi, rc = 2.0, 3.0, 10e3, 2e-3, 0.1
xs = (psi/(np.pi*rc**2*B))**(1/3)
rs = xs*rc
n = B**2/(2*mu0)/(Ti*keV)
V = Ep/(B**2/(2*mu0))          # eq (7)
ls = V/(np.pi*rs**2)
E = ls/(2*rs)
tau = ph.tau_N_slough(E, xs, rs, n)
Nn = 0.25*n**2*V*tau*sv('DT', Ti)
V6 = Ep/(1.5*B**2/(2*mu0))     # eq (6) with the 3/2 kept
ls6 = V6/(np.pi*rs**2)
tau6 = ph.tau_N_slough(ls6/(2*rs), xs, rs, n)
Nn6 = 0.25*n**2*V6*tau6*sv('DT', Ti)
out['B2_IPA_C'] = dict(inputs=dict(B=B, Ti_keV=Ti, Ep_J=Ep, psi_Wb=psi, rc=rc),
                       x_s=xs, r_s=rs, n=n, l_s=ls, elong=E, tau_N=tau,
                       N_neut_eq7=Nn, N_neut_eq6=Nn6,
                       published_X=8.5e11,
                       ratio_eq7=Nn/8.5e11, ratio_eq6=Nn6/8.5e11)

# ---- B3: merging thermalisation, kinetic -> thermal (C-2, C-2W, IPA)
b3 = []
for name, v_each, meas, Tpre in [
        ('C-2 (250 km/s each)', 2.5e5, '>0.5 keV, >60% conversion [M]', (0.0, 0.2, 0.3)),
        ('C-2W (1000 km/s relative)', 5.0e5, '>1.5 keV [M]', (0.0, 0.2, 0.5))]:
    for eta in (0.6, 1.0):
        for tp in Tpre:
            b3.append(dict(case=name, eta=eta, T_pre_keV=tp,
                           Tt_model=ph.merge_Tt_keV(v_each, 2.0141, eta, tp),
                           measured=meas))
out['B3_merging'] = b3
out['B3_v_needed'] = {f'Tt1={T}keV': dict(v_each_eta06=ph.v_for_Tt(T, 2.0141, 0.6),
                                           v_each_eta1=ph.v_for_Tt(T, 2.0141, 1.0))
                      for T in (1.0, 1.5, 3.0, 5.0)}

# ---- B4: Slough confinement scaling vs C-2 (merged, near-classical)
b4 = []
for xs_ in (0.6, 0.7, 0.8):
    for E_ in (2.0, 3.0, 5.0):
        b4.append(dict(x_s=xs_, elong=E_, r_s=0.5, n=1e20,
                       tauN_slough_ms=1e3*ph.tau_N_slough(E_, xs_, 0.5, 1e20)))
t = [d['tauN_slough_ms'] for d in b4]
out['B4_C2_confinement'] = dict(cases=b4, tauN_range_ms=[min(t), max(t)],
    measured='diamagnetic lifetime up to 2 ms; flux decay well above LSX theta-pinch scaling; '
             'n=2 onset ~0.9 ms (C-2, PRL 105 045003) [M]',
    reading='ratio lifetime/tau_N ~ 1.5-6 -> f_tau band 1-3 (lifetime is an upper bound on tau_N)')

# ---- B5: circuit ring-back, analytic vs ODE
b5 = []
for (L, C, R) in [(60e-9, 10e-6, 5e-3), (60e-9, 10e-6, 2e-3), (1e-6, 1e-3, 1e-3)]:
    a = ringback_analytic(L, C, R)
    o = ringback_ode(L, C, R, 20e3)
    b5.append(dict(L=L, C=C, R=R, Q=a['Q'], eta_analytic=a['eta'], eta_ode=o['eta'],
                   I_peak_ode=o['I_peak'], t_half=o['t_half']))
out['B5_ringback'] = b5
out['B5_Q_needed'] = {str(eta): np.pi/(-np.log(eta)) for eta in (0.8, 0.9, 0.95, 0.98)}

# ---- B6: model run at C-2-like and IPA-like inputs vs reported state (context)
mC2 = Machine(fuel='DD', n1=1e20/0.755, Tt1=0.55, TiTe=4.5, x_s1=0.7, E1=3.0,
              r_w=0.5/0.7, CR=1.0001, t_d=1e-3, t_r=1e-6)
rC2 = simulate(mC2)
out['B6_C2_state'] = dict(B1_model=rC2['B1'], tauN1_ms=rC2['tauN1']*1e3,
                          psi_model_mWb=1e3*ph.psi_slough(0.7, 0.5/0.7, rC2['B1']),
                          psi_measured_mWb='~15 [M]',
                          note='C-2 inputs r_s 0.5 m, n_e 1e20, Tt 0.55 keV; x_s, E assumed')
dump('benchmarks.json', out)
for k, v in out.items():
    print(k, v if not isinstance(v, list) else v[:2])
