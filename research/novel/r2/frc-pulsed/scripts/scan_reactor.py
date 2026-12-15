"""Reactor scans: Q_eng for D-T, D-He3, catalysed D-D vs compression ratio,
recovery efficiency and rep rate; parameter corners; tornado; requirement
map (Tt1 x f_tau needed for Q_eng = 1); tilt limit check.
Writes results/scan_grid.csv, results/corners.json, results/tornado.json,
results/requirement_map.csv, results/tilt.json, results/nominal_history.csv."""
import csv, itertools, os, sys
from dataclasses import replace, asdict
from _common import dump, np, RES
from frc.shot import Machine, run, ledger
from frc import physics as ph

FUELS = ['DT', 'DHe3', 'catDD']
CRS = [1.5, 2, 3, 4, 5.3, 7, 10]
ETAS = [0.5, 0.7, 0.8, 0.9, 0.95, 0.98]
REPS = [0.1, 1.0, 10.0]
DWELLS = (0.0, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2)
QUICK = os.environ.get('FRC_QUICK') == '1'
if QUICK:
    DWELLS = (1e-4, 1e-3, 1e-2)

# engineering/physics corners (all values are assumptions within the scanned
# ranges stated in the README, except where tagged)
NOMINAL = dict()                       # Machine defaults
OPT_ENG = dict(eta_form=0.6, tau_LR=0.1, eta_th=0.45, P_fixed=0.5e6,
               Lc_fac=1.0, f_aux=0.03, eta_ch=0.95)
CORNERS = {
    'nominal': dict(phys=dict(), eng=dict(), CRmax=5.3, tilt='rot',
                    note='Tt1 1 keV, f_tau 1, CR <= 5.3 (Ma 2025 with rotation)'),
    'pessimistic_tilt': dict(phys=dict(), eng=dict(), CRmax=3.6, tilt='norot',
                    note='no rotation: Ma 2025 CR ~3.6 at the fastest ramp'),
    'optimistic_measured': dict(
        phys=dict(Tt1=1.5, TiTe=5.0, f_tau=3.0, rho_mult=0.5),
        eng=dict(OPT_ENG, eta_rec=0.98), CRmax=7.0, tilt='rot',
        note='Tt1 1.5 keV (C-2W merged [M]), f_tau 3 (C-2 vs scaling), CR 7 (FRX-C/LSM-era [M])'),
    'optimistic_measured_25T': dict(
        phys=dict(Tt1=1.5, TiTe=5.0, f_tau=3.0, rho_mult=0.5, B2max=25.0),
        eng=dict(OPT_ENG, eta_rec=0.98), CRmax=7.0, tilt='rot',
        note='optimistic_measured with a 25 T coil cap instead of 15 T (review check, not the kill corner)'),
    'helion_claims_X': dict(
        phys=dict(Tt1=3.0, TiTe=10.0, f_tau=3.0, rho_mult=0.5),
        eng=dict(OPT_ENG, eta_rec=0.98), CRmax=10.0, tilt=None,
        note='Trenta Ti>8 keV/Te 1 keV [X] read as post-compression; 95%+ recovery [X]'),
}
N1S = [1e21, 3e21, 1e22, 3e22]   # 3e22 added after review (25 T cap binds only there)
TRS = [5e-6, 20e-6]
RWS = [0.2, 0.4, 0.6]


def best_over(m, CRs, dwells=DWELLS, n1s=None, rws=None, trs=None):
    """Run every combination, return list of (res, machine)."""
    ms = [replace(m, n1=n1, r_w=rw, CR=CR, t_d=td, t_r=tr)
          for n1, rw, CR, td, tr in itertools.product(n1s or [m.n1], rws or [m.r_w], CRs,
                                                      dwells, trs or [m.t_r])]
    rs = POOL.map(_safe_run, ms, chunksize=4)
    return [(r, mm) for r, mm in zip(rs, ms) if r is not None]


def _safe_run(mm):
    try:
        return run(mm)
    except Exception as ex:   # noqa
        print('fail', mm, ex, file=sys.stderr)
        return None


def tilt_info(r, m):
    ramp = (r['CR_eff']-1)*r['tA1']/m.t_r        # B_w0 per t_A (mean ramp)
    return dict(tA1_us=r['tA1']*1e6, ramp_per_tA=ramp,
                CR_lim_norot=ph.tilt_CR_limit(ramp, False),
                CR_lim_rot=ph.tilt_CR_limit(ramp, True),
                CR_lim_norot_H=ph.tilt_CR_limit(ramp, False, ph.A_H),
                CR_lim_rot_H=ph.tilt_CR_limit(ramp, True, ph.A_H))


def summary(r, m):
    pk = r['peak']
    d = dict(fuel=m.fuel, CR=m.CR, CR_eff=r['CR_eff'], n1=m.n1, r_w=m.r_w,
             t_d=m.t_d, t_r=m.t_r, eta_rec=m.eta_rec, f_rep=m.f_rep,
             Tt1=m.Tt1, f_tau=m.f_tau, B1=r['B1'], B2=r['B2'], W1_MJ=r['W1']/1e6,
             Ti_pk=pk['Ti'], Te_pk=pk['Te'], n_pk=pk['nm'], x_s_pk=pk['x'],
             r_s_pk=pk['rs'], l_s_pk=pk['ls'], tauN_pk_ms=pk['tau']*1e3,
             E_fus_MJ=r['E_fus']/1e6, E_circ_MJ=r['E_circ']/1e6,
             E_form_MJ=r['E_form']/1e6, dwell_loss_MJ=r['dwell_loss']/1e6,
             W_in_MJ=r['W_in']/1e6, W_out_MJ=r['W_out']/1e6,
             Q_fus_circ=r['Q_fus_circ'], Q_plasma=r['Q_plasma'], Q_eng=r['Q_eng'],
             Q_eng_nofus=r['Q_eng_nofus'], E_heat_MJ=r['E_heat']/1e6, recirc_MJ=r['recirc']/1e6,
             P_net_MW=r['P_net']/1e6, closure_rel=r['closure']/r['W1'],
             s_star=r['s_star_peak'])
    d.update(tilt_info(r, m))
    return d


def relevel(r, m, **kw):
    mm = replace(m, **kw)
    rr = dict(r); rr.update(ledger(r, mm))
    return rr, mm


NPROC = int(os.environ.get('FRC_NPROC', '4'))     # <= 4 cores per run
import multiprocessing as mp
POOL = mp.get_context('fork').Pool(NPROC)

# ---------------- 1. main grid: nominal physics, nominal engineering --------
rows = []
grid_best = {}
for fuel in FUELS:
    m0 = Machine(fuel=fuel)
    sims = best_over(m0, CRS)
    for CR in CRS:
        sub = [(r, m) for r, m in sims if m.CR == CR]
        for eta in ETAS:
            for rep in REPS:
                cand = [relevel(r, m, eta_rec=eta, f_rep=rep) for r, m in sub]
                rb, mb = max(cand, key=lambda x: x[0]['Q_eng'])
                s = summary(rb, mb)
                rows.append(s)
with open(os.path.join(RES, 'scan_grid.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print('wrote results/scan_grid.csv', len(rows))
grid_max = {fuel: max((x for x in rows if x['fuel'] == fuel), key=lambda x: x['Q_eng'])
            for fuel in FUELS}

# ---------------- 2. corners (optimise n1, r_w, CR<=CRmax, t_d) -------------
corners = {}
for cname, c in CORNERS.items():
    corners[cname] = dict(note=c['note'], CRmax=c['CRmax'], tilt=c['tilt'],
                          phys=c['phys'], eng=c['eng'])
    for fuel in FUELS:
        m0 = replace(Machine(fuel=fuel), **c['phys'], **c['eng'])
        CRs = [x for x in CRS if x <= c['CRmax']]
        sims = best_over(m0, CRs, n1s=N1S, rws=RWS, trs=TRS)
        n_all = len(sims)
        # tilt (Ma et al. 2025, transferred via t_A): drop shots whose effective
        # CR exceeds the heating-stop CR for their ramp rate
        best = {'n_runs': n_all}
        if c['tilt']:
            key = 'CR_lim_rot' if c['tilt'] == 'rot' else 'CR_lim_norot'
            # review check: t_A of the Ma set-up with hydrogen instead of deuterium
            simsH = [(r, m) for r, m in sims if r['CR_eff'] <= tilt_info(r, m)[key + '_H'] + 1e-9]
            cH = [relevel(r, m, f_rep=1.0) for r, m in simsH]
            best['Q_eng_1Hz_tilt_H'] = max((x[0]['Q_eng'] for x in cH), default=float('nan'))
            best['n_tilt_ok_H'] = len(simsH)
            sims = [(r, m) for r, m in sims if r['CR_eff'] <= tilt_info(r, m)[key] + 1e-9]
        best['n_tilt_ok'] = len(sims)
        for rep in REPS:
            cand = [relevel(r, m, f_rep=rep) for r, m in sims]
            rb, mb = max(cand, key=lambda x: x[0]['Q_eng'])
            best[f'{rep:g}Hz'] = summary(rb, mb)
        # also the maximum fusion yield/circulating energy over the corner
        rq = max(sims, key=lambda x: x[0]['Q_fus_circ'])
        best['max_Q_fus_circ'] = rq[0]['Q_fus_circ']
        # the machine with the largest fusion contribution, at 1 Hz
        cf = [relevel(r, m, f_rep=1.0) for r, m in sims]
        rf, mf = max(cf, key=lambda x: x[0]['Q_eng'] - (x[0]['Q_eng_nofus']
                                                        if np.isfinite(x[0]['Q_eng_nofus']) else 0))
        best['max_fusion_part_1Hz'] = summary(rf, mf)
        corners[cname][fuel] = best
        print(cname, fuel, {k: round(v['Q_eng'], 4) for k, v in best.items() if isinstance(v, dict)},
              'tilt-ok', best['n_tilt_ok'], '/', n_all)
dump('corners.json', corners)

# ---------------- 3. tornado (DT, CR 5.3, eta 0.95, 1 Hz) -------------------
base = Machine(fuel='DT', CR=5.3, eta_rec=0.95, f_rep=1.0)
TOR = dict(Tt1=(0.6, 1.5), TiTe=(2.0, 5.5), f_tau=(0.5, 3.0), x_s1=(0.6, 0.9),
           E1=(3.0, 10.0), n1=(1e21, 1e22), r_w=(0.2, 0.6), eps=(0.0, 1.0),
           rho_mult=(0.5, 2.0), Lc_fac=(1.0, 1.5), eta_form=(0.15, 0.6),
           tau_LR=(5e-3, 0.1), eta_th=(0.35, 0.5), P_fixed=(0.5e6, 5e6),
           t_r=(5e-6, 50e-6), eta_rec=(0.9, 0.98), B2max=(10.0, 25.0))


def bestQ(m):
    # generous to the concept: best dwell by Q_eng (includes recovered loss heat)
    return max(r['Q_eng'] for r, _ in best_over(m, [m.CR]))


q0 = bestQ(base)
tor = dict(base=q0, items={})
for k, (lo, hi) in TOR.items():
    tor['items'][k] = dict(lo=lo, hi=hi, Q_lo=bestQ(replace(base, **{k: lo})),
                           Q_hi=bestQ(replace(base, **{k: hi})))
dump('tornado.json', tor)

# tornado 2: around the D-T threshold point of the requirement map, where
# fusion (not recycled loss heat) dominates Q_eng
base2 = replace(Machine(fuel='DT', CR=5.3, Tt1=5.0, f_tau=10.0, TiTe=5.0, r_w=0.6,
                        n1=1e22, t_r=5e-6, f_rep=1.0), **dict(OPT_ENG, eta_rec=0.98))
TOR2 = dict(TOR, Tt1=(3.0, 8.0), f_tau=(3.0, 30.0), eta_rec=(0.9, 0.995),
            tau_LR=(0.02, 0.3), eta_form=(0.3, 0.8), M_blanket=(1.0, 1.3),
            CR=(3.6, 7.0), eta_dc=(0.0, 0.99), ls_cap=(1.0, 1.5))
q2 = bestQ(base2)
tor2 = dict(base=q2, base_machine=asdict(base2), items={})
for k, (lo, hi) in TOR2.items():
    tor2['items'][k] = dict(lo=lo, hi=hi, Q_lo=bestQ(replace(base2, **{k: lo})),
                            Q_hi=bestQ(replace(base2, **{k: hi})))
dump('tornado_threshold.json', tor2)
print('threshold tornado base', round(q2, 3))

# ---------------- 3b. coil field cap x direct conversion at the threshold point
# review issue 1: the round-1 "Q_eng 12 at 25 T" came from alpha-heated plasma
# growing past the coil length during the dwell and its p dV work being
# returned at sqrt(eta_rec). Here: length cap on/off x eta_dc.
fcd = []
for B in (10.0, 15.0, 20.0, 25.0, 30.0):
    for cap in (1.0, None):
        sims = best_over(replace(base2, B2max=B, ls_cap=cap), [base2.CR])
        for dc_name, dc in (('sqrt(eta_rec)', None), ('0.9', 0.9), ('0', 0.0)):
            cand = [relevel(r, mm, eta_dc=dc) for r, mm in sims]
            rb, mb = max(cand, key=lambda x: x[0]['Q_eng'])
            fcd.append(dict(B2max=B, ls_cap=cap, eta_dc=dc_name, Q_eng=rb['Q_eng'],
                            t_d=mb.t_d, CR_eff=rb['CR_eff'], Ti_pk=rb['peak']['Ti'],
                            E_fus_MJ=rb['E_fus']/1e6, E_circ_MJ=rb['E_circ']/1e6,
                            W_in_MJ=rb['W_in']/1e6, W_out_MJ=rb['W_out']/1e6,
                            E_dc_MJ=rb['E_dc']/1e6, E_end_trans_MJ=rb['E_trans']/1e6,
                            dwell_loss_MJ=rb['dwell_loss']/1e6, recirc_MJ=rb['recirc']/1e6))
dump('field_cap_dc.json', dict(base_machine=asdict(base2), rows=fcd))

# ---------------- 4. requirement map: Tt1 x f_tau for Q_eng >= 1 ------------
TT = [1, 2, 3, 5, 8, 12, 20]
FT = [1, 3, 10, 30, 100]
req = []
for fuel in FUELS:
    for CR in (3.0, 5.3, 7.0):
        for Tt in TT:
            for ft in FT:
                m = replace(Machine(fuel=fuel, CR=CR, Tt1=Tt, f_tau=ft, TiTe=5.0))
                sims = best_over(m, [CR], dwells=(1e-4, 1e-3, 1e-2), rws=[0.4, 0.6])
                for eng_name, eng in (('nominal', dict()), ('optimistic', dict(OPT_ENG, eta_rec=0.98))):
                    cand = [relevel(r, mm, **eng) for r, mm in sims]
                    rb, mb = max(cand, key=lambda x: x[0]['Q_eng'])
                    req.append(dict(fuel=fuel, CR=CR, Tt1=Tt, f_tau=ft, eng=eng_name,
                                    Q_eng=rb['Q_eng'], Q_eng_nofus=rb['Q_eng_nofus'], Q_fus_circ=rb['Q_fus_circ'],
                                    Ti_pk=rb['peak']['Ti'], r_w=mb.r_w, t_d=mb.t_d,
                                    CR_eff=rb['CR_eff']))
with open(os.path.join(RES, 'requirement_map.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(req[0].keys()))
    w.writeheader(); w.writerows(req)
print('wrote results/requirement_map.csv', len(req))

# ---------------- 4b. global D-T requirement map (review issues 2-3) ----------
# best over n1, CR (3.6, 5.3), t_r, r_w and dwell, with the Ma 2025 tilt limit
# (rotation) applied, at two coil caps and two direct-conversion efficiencies
reqg = []
GN1 = [5e21, 1e22, 3e22]
TTG = [1, 1.5, 2, 3, 4, 5, 8, 12, 20]
for B in (15.0, 25.0):
    for Tt in TTG:
        for ft in FT:
            m = replace(Machine(fuel='DT', Tt1=Tt, f_tau=ft, TiTe=5.0, B2max=B),
                        **dict(OPT_ENG, eta_rec=0.98))
            sims = best_over(m, [3.6, 5.3], dwells=(1e-4, 1e-3, 3e-3, 1e-2), n1s=GN1,
                             rws=[0.4, 0.6], trs=[5e-6, 20e-6])
            sims = [(r, mm) for r, mm in sims if r['CR_eff'] >= 1.0
                    and r['CR_eff'] <= tilt_info(r, mm)['CR_lim_rot'] + 1e-9]
            for dc_name, dc in (('sqrt(eta_rec)', None), ('0', 0.0)):
                for n1 in GN1 + ['best']:
                    sub = [x for x in sims if n1 == 'best' or x[1].n1 == n1]
                    if not sub:
                        continue
                    cand = [relevel(r, mm, eta_dc=dc) for r, mm in sub]
                    rb, mb = max(cand, key=lambda x: x[0]['Q_eng'])
                    reqg.append(dict(B2max=B, eta_dc=dc_name, n1=n1, Tt1=Tt, f_tau=ft,
                                     Q_eng=rb['Q_eng'], Q_eng_nofus=rb['Q_eng_nofus'],
                                     Q_fus_circ=rb['Q_fus_circ'], Ti_pk=rb['peak']['Ti'],
                                     n1_best=mb.n1, CR=mb.CR, CR_eff=rb['CR_eff'], r_w=mb.r_w,
                                     t_r=mb.t_r, t_d=mb.t_d))
with open(os.path.join(RES, 'requirement_map_global.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(reqg[0].keys()))
    w.writeheader(); w.writerows(reqg)
print('wrote results/requirement_map_global.csv', len(reqg))

# ---------------- 5. tilt: CR limit vs rise time for the nominal machine -----
tilt = []
for tr in (2e-6, 5e-6, 10e-6, 20e-6, 50e-6, 100e-6):
    m = Machine(fuel='DT', CR=5.3, t_r=tr, t_d=1e-3)
    r = run(m)
    d = tilt_info(r, m); d['t_r_us'] = tr*1e6; d['Q_eng'] = r['Q_eng']
    tilt.append(d)
dump('tilt.json', dict(by_rise_time=tilt, tA_ma2022_us=ph.tA_ma2022()*1e6,
                       tA_ma2022_H_us=ph.tA_ma2022(ph.A_H)*1e6,
                       ma2025_points=dict(ramp_Bw0_per_us=ph.MA_RAMP.tolist(),
                                          CR=ph.MA_CR.tolist(), CR_rot=ph.MA_CR_ROT)))

# ---------------- 6. nominal history for the README / closure ---------------
r = run(Machine(fuel='DT'), history=True)
with open(os.path.join(RES, 'nominal_history.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(r['history'][0].keys()))
    w.writeheader(); w.writerows(r['history'])
nom = {k: v for k, v in r.items() if k != 'history'}
dump('nominal_DT.json', nom)
