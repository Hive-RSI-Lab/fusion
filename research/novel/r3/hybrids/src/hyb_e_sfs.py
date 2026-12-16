"""Hybrid E: long-column sheared-flow-stabilised (SFS) Z pinch + magnetic-nozzle direct converter on the end
outflow + Be/FLiBe blanket.

Parent: research/novel/r3/sfs-long-column (round-3 sibling). Its 0-D model (Bennett column on a fixed adiabat
K = T a^(4/3)/N^(2/3), radius floor, flux-hold flat top, inductive recovery of the field energy at efficiency r)
is copied verbatim into src/e_sfs/ (model.py, phys.py, data/stageB_fdep.json); only the data path was changed.

What the hybrid adds (the loss it attacks): the column's axial outflow (end enthalpy E_end = 5 N T v_z per unit
time, the flow kinetic energy E_flow that the gas injection supplies, and the column thermal energy U_end
left at the end of the pulse) leaves through the electrode ends. The parent sends E_end and U_end to the
thermal cycle at eta_th = 0.40 and drops E_flow. Here a magnetic-nozzle / grid direct converter (DEC) at each
end takes E_dc = E_end + E_flow + f_cap U_end and returns eta_dc E_dc as electricity; (1 - eta_dc) E_dc is heat
to the coolant. The blanket raises the neutron energy multiplier from the lab default 1.2 to 1.59 (r2 blanket-gain).

Plant ledger: lab conventions of reactor/plant.py via src/ledger.py (house loads: cryo floor 1 MW (no SC) x cryo_mult,
pumping 1 % P_th, fuel cycle 0.0076 P_fus, magnet/pulsed-power supplies 2 MW, site floor and footprint scaling,
0.0435 P_th). Rep rate f is chosen per design point on a grid (0.01-10 Hz); house loads are sized at the nominal
point and held at the adverse corner (same machine, same f).

Adverse corner: heating wall-plug 0.40, cryo x2 (plant.py r2_corner) + the sibling's adverse physics (fusion yield
factor y = 0.3, carbon 1 % per fuel ion) + recovery r 0.5 and driver wall-plug 0.5 (sibling) + DEC 0.34 [N assumption,
below the 48 % net single-stage DEC measured on TMX ends, Barr & Moir 1983]; nominal DEC 0.60 [X, below the
65 % anticipated for a 2-stage Venetian-blind collector, Barr et al. UCRL-75174 (1973), a design projection] with half of U_end captured + blanket multiplier back to 1.2.
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'e_sfs'))
import common as C  # noqa: E402
import ledger as L  # noqa: E402
import model as M  # noqa: E402
import phys as P  # noqa: E402

FD = M.FdepTable()
F_GRID = np.exp(np.linspace(np.log(0.01), np.log(10.0), 41))
R_BLANKET = 1.5      # m, blanket inner radius outside a thin return-current cage [assumption, 1-2 m]
NW_MAX = 3.0         # MW/m2 average neutron wall load at R_BLANKET (lab convention)
L_END = 5.0          # m, length of each end tank holding the nozzle DEC [assumption]
V_MAX = 3e6          # V, peak driver voltage (sibling)

NOM = dict(y=1.0, c=0.0, r=0.8, eta_wp=0.9, eta_h=L.ETA_H_NOM, eta_dc=0.60, f_cap=1.0, M_n=1.59, cryo=1.0)
ADV = dict(y=0.3, c=0.01, r=0.5, eta_wp=0.5, eta_h=L.ETA_H_ADV, eta_dc=0.34, f_cap=0.5, M_n=1.2, cryo=L.CRYO_ADV)
PAR_NOM = dict(NOM, eta_dc=0.0, f_cap=0.0)          # same Be/FLiBe blanket (M_n 1.59) as the hybrid (review issue 6)
PAR_ADV = dict(ADV, eta_dc=0.0, f_cap=0.0, M_n=1.2)

SP = C.Space([('I_pk', 3e5, 8e6, 'log'), ('ell', 0.5, 10.0, 'log'), ('tau', 1e-6, 1e-5, 'log'),
              ('T_pk', 10.0, 60.0), ('t_sw', 1e-6, 1e-5)])


def sim(x, K, ph):
    n = len(x['I_pk'])
    p = dict(I_pk=x['I_pk'], ell=x['ell'], tau=x['tau'], T_pk=x['T_pk'], t_sw=x['t_sw'], f_end=np.full(n, 0.51),
             K=np.full(n, K), sync_rj=np.ones(n, bool), clamp=np.ones(n, bool), yfac=np.full(n, ph['y']),
             form=np.ones(n), vz_abs=np.full(n, np.nan), c_imp=np.full(n, ph['c']))
    return M.simulate(p, FD)


def pulse(acc, ph):
    """per-pulse energies in MJ: (E_fus, E_th, E_dc_el, E_drive_el, E_heater_el)"""
    En = acc['E_fus'] * (P.E_NEUT / P.E_FUS)
    E_dc = acc['E_end'] + acc['E_flow'] + ph['f_cap'] * acc['U_end']
    if ph['eta_dc'] == 0:      # parent: E_end, U_end to heat, E_flow dropped (sibling convention)
        E_dc = 0 * E_dc
        E_th = ph['M_n'] * En + acc['E_alpha_esc'] + acc['E_brem'] + acc['E_sync'] + acc['E_end'] + acc['E_Rend'] + acc['U_end']
    else:
        E_th = (ph['M_n'] * En + acc['E_alpha_esc'] + acc['E_brem'] + acc['E_sync'] + acc['E_Rend']
                + (1 - ph['f_cap']) * acc['U_end'] + (1 - ph['eta_dc']) * E_dc)
    E_drv = acc['E_src'] + acc['E_form'] + acc['E_flow']
    E_drive_el = np.maximum(E_drv - ph['r'] * acc['E_conv'], 0) / ph['eta_wp']
    return dict(E_fus=acc['E_fus'] / 1e6, E_th=E_th / 1e6, E_dc=ph['eta_dc'] * E_dc / 1e6, E_drv=E_drive_el / 1e6,
                E_heat=acc['E_make'] / ph['eta_h'] / 1e6, E_n=En / 1e6)


def plant(e, f, ph, footprint, held=None):
    """MW at rep rate f (broadcast). Same gross/recirc structure as ledger.balance."""
    P_fus, P_th = f * e['E_fus'], f * e['E_th']
    if held is None:
        held = L.house(P_fus, P_th, footprint, sc=False, cryo_mult=1.0)
    else:
        held = dict(held, cryo=held['cryo'] * ph['cryo'])
    gross = L.A['eta_th'] * (P_th + L.A['f_pump_heat'] * held['pump']) + f * e['E_dc']
    recirc = f * (e['E_drv'] + e['E_heat']) + sum(held.values())
    return dict(P_fus=P_fus, P_th=P_th, gross=gross, recirc=recirc, net=gross - recirc, Q=gross / recirc), held


def make(K, nom, adv, mode, wallcap=True):
    def f(x):
        an, aa = sim(x, K, nom), sim(x, K, adv)
        en, ea = pulse(an, nom), pulse(aa, adv)
        ok = M.valid(an) & M.valid(aa) & (an['Vpk'] <= V_MAX)
        fp = L.footprint_linear(x['ell'] + 2 * L_END, R_BLANKET + 1.0)
        F = F_GRID[None, :]
        e2n = {k: v[:, None] for k, v in en.items()}
        e2a = {k: v[:, None] for k, v in ea.items()}
        bn, held = plant(e2n, F, nom, fp[:, None])
        ba, _ = plant(e2a, F, adv, fp[:, None], held)
        nw = F * e2n['E_n'] / (2 * np.pi * R_BLANKET * x['ell'][:, None])
        okf = ok[:, None] & (bn['P_fus'] <= 5000) & ((nw <= NW_MAX) | (not wallcap))
        o = np.minimum(bn['Q'] / 3, ba['Q']) if mode == 'robust' else bn['Q']
        o = np.where(okf, o, -np.inf)
        j = np.argmax(o, axis=1)
        i = np.arange(len(j))
        obj = o[i, j]
        g = lambda d, k: d[k][i, j] if np.ndim(d[k]) == 2 else d[k]
        aux = dict(Qn=g(bn, 'Q'), netn=g(bn, 'net'), Qa=g(ba, 'Q'), neta=g(ba, 'net'), Pf=g(bn, 'P_fus'), Pf_a=g(ba, 'P_fus'),
                   f_Hz=F_GRID[j], nw=nw[i, j], nw_at_5cm=nw[i, j] * R_BLANKET / 0.05, house=sum(np.broadcast_to(v, o.shape)[i, j] for v in held.values()),
                   E_fus_MJ=en['E_fus'], E_dc_MJ=en['E_dc'], E_drv_el_MJ=en['E_drv'], E_heat_el_MJ=en['E_heat'], E_th_MJ=en['E_th'],
                   E_end_MJ=an['E_end'] / 1e6, E_flow_MJ=an['E_flow'] / 1e6, U_end_MJ=an['U_end'] / 1e6,
                   Vpk_MV=an['Vpk'] / 1e6, pulseQ_nom=(L.A['eta_th'] * en['E_th'] + en['E_dc']) / np.maximum(en['E_drv'] + en['E_heat'], 1e-12))
        return obj, aux
    return f


def bench():
    """Reproduce the sibling track's anchor design point (research/novel/r3/sfs-long-column/results/layers.json,
    anchor|best_r0.8, eta_wp 0.9: Q_plant 2.594 nominal at 0.4283 Hz, net +100.0 MWe; adverse r0.5 y0.3 c0.01
    eta_wp 0.5: 0.5713, -67.96 MWe) with this file's pulse()/plant() in parent mode, the sibling's blanket
    multiplier 1.15 and the sibling's house-load dict. Then the same machine on this track's ledger (lab house loads)."""
    x = {k: np.array([v]) for k, v in dict(I_pk=6e6, ell=2.0, tau=1e-5, T_pk=48.0, t_sw=1e-5).items()}
    f = 0.4283
    pn = dict(PAR_NOM, M_n=M.MBLK); pa = dict(PAR_ADV, M_n=M.MBLK, cryo=1.0, eta_h=0.5)
    an, aa = sim(x, M.K_ANCH, pn), sim(x, M.K_ANCH, pa)
    en, ea = pulse(an, pn), pulse(aa, pa)
    P_th = f * en['E_th'][0]; P_fus = f * en['E_fus'][0]
    sib_house = dict(pump=0.01 * P_th, fuel=max(2.0, 15.2 / 2000 * P_fus), ctrl=2.0, cryo=1.0,
                     site_fixed=max(5.0, 9.6 * (P_th / 708.0) ** (2 / 3)), site_var=0.0435 * P_th)
    bn, _ = plant(en, f, pn, None, sib_house)
    ba, _ = plant(ea, f, pa, None, sib_house)
    fp = L.footprint_linear(2.0 + 2 * L_END, R_BLANKET + 1.0)
    ln, held = plant(en, f, pn, fp)
    la, _ = plant(ea, f, dict(pa, cryo=L.CRYO_ADV, eta_h=L.ETA_H_ADV), fp, held)
    ref = dict(Qn=2.594, netn=100.0, Qa=0.5713, neta=-67.96)
    got = dict(Qn=float(bn['Q'][0]), netn=float(bn['net'][0]), Qa=float(ba['Q'][0]), neta=float(ba['net'][0]))
    return dict(reference=ref, reproduced=got, rel_err={k: got[k] / ref[k] - 1 for k in ref},
                valid=bool(M.valid(an)[0]), Vpk_MV=float(an['Vpk'][0] / 1e6),
                lab_ledger_same_machine=dict(Qn=float(ln['Q'][0]), netn=float(ln['net'][0]), Qa=float(la['Q'][0]),
                                             neta=float(la['net'][0]), house=float(sum(np.ravel(v)[0] for v in held.values()))),
                pulse_MJ={k: float(v[0]) for k, v in en.items()},
                end_energies_MJ=dict(E_end=float(an['E_end'][0] / 1e6), E_flow=float(an['E_flow'][0] / 1e6),
                                     U_end=float(an['U_end'][0] / 1e6), E_src=float(an['E_src'][0] / 1e6),
                                     E_conv=float(an['E_conv'][0] / 1e6)))


CASES = {}
for _adb in ('anchor', 'fuze', 'meas'):
    CASES[f'E_robust_{_adb}'] = (_adb, NOM, ADV, 'robust', True)
    CASES[f'parent_robust_{_adb}'] = (_adb, PAR_NOM, PAR_ADV, 'robust', True)
CASES['E_nominal_anchor'] = ('anchor', NOM, ADV, 'nomonly', True)
CASES['E_robust_anchor_no_wallcap'] = ('anchor', NOM, ADV, 'robust', False)
CASES['E_robust_meas_no_wallcap'] = ('meas', NOM, ADV, 'robust', False)
CASES['parent_robust_anchor_no_wallcap'] = ('anchor', PAR_NOM, PAR_ADV, 'robust', False)


def run_case(k):
    adb, n, a, mode, wc = CASES[k]
    r = C.search(make(M.K_BY_NAME[adb], n, a, mode, wc), SP, n_lhs=2000, top=8, gens=15, lam=40, polish=False, batch=500)
    r['spearman'] = C.spearman(SP, r.pop('U'), r.pop('O'))
    r.pop('best_u')
    b = r['best_aux']
    if np.isfinite(r['best_obj']):
        print(f"{k:32s} Qn {b['Qn']:.2f} net {b['netn']:.0f} | Qa {b['Qa']:.2f} net {b['neta']:.0f} | Pf {b['Pf']:.0f} f {b['f_Hz']:.2f} Hz "
              f"nw {b['nw']:.2f} (at 5 cm {b['nw_at_5cm']:.0f}) house {b['house']:.1f} pulse: Efus {b['E_fus_MJ']:.3f} Edc {b['E_dc_MJ']:.3f} "
              f"Edrv {b['E_drv_el_MJ']:.3f} Eheat {b['E_heat_el_MJ']:.3f} |", {q: float(f'{v:.3g}') for q, v in r['best_x'].items()},
              r['n_eval'], r['n_feasible'], flush=True)
    else:
        print(k, 'no feasible point', r['n_eval'], flush=True)
    C.dump(f'hyb_E_parts/{k}.json', dict(adiabat=adb, mode=mode, wallcap=wc, **r))


def merge():
    import json
    d = os.path.join(C.RES, 'hyb_E_parts')
    res = dict(benchmark=bench(), nominal=NOM, adverse=ADV, parent_nominal=PAR_NOM, parent_adverse=PAR_ADV,
               R_blanket=R_BLANKET, nw_max=NW_MAX, L_end=L_END, V_max=V_MAX)
    for k in CASES:
        fn = os.path.join(d, k + '.json')
        res[k] = json.load(open(fn)) if os.path.exists(fn) else 'missing'
    C.dump('hyb_E.json', res)
    print(res['benchmark']['rel_err'])


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if arg == 'merge':
        merge()
    elif arg == 'all':
        for k in CASES:
            run_case(k)
        merge()
    else:
        run_case(arg)
