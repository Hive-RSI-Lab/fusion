"""Reviewer check: does the `clamped` Stage A case really keep the column on its formation adiabat?

The track's simulate() applies the clamp only when phase >= 1 (flat-top / ramp). During the
current rise (phase 0) losses at fixed N still compress the column below a_ad(I). This script
loads the track's own stage_a_qmap.py source (read-only), patches only the clamp rule, and reruns.

Variants
  track  : the track's code unchanged.
  floorC : the floor a >= a_ad(I) holds in every phase. Where the column sits on the floor and
           P_net < 0, it moves along the adiabat (g = -1.5 Idot/I), the circuit sets Idot,
           and the missing power -P_net is supplied by an external heater whose energy E_make
           is charged to the driver (E_drv += E_make).
  floorF : same dynamics, but E_make is free (not charged): an upper bound on Q for a column
           held on its formation adiabat.
Usage: python trueclamp.py point | grid [yfac ...] | yscan yfac ...
"""
import os
import sys
import types
import json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
RES = os.path.join(HERE, '..', 'results')
sys.path.insert(0, SRC)


def load(variant):
    src = open(os.path.join(SRC, 'stage_a_qmap.py')).read()
    if variant != 'track':
        old = """        cl = clamp[ii] & (ph >= 1) & (a <= a_ad) & (g < 0)
        if cl.any():
            Id_c = Pnet * Ii / (6 * W)
            Idot = np.where(cl, Id_c, Idot)
            V = np.where(cl, L * Id_c + R * Ii, V)
            g = np.where(cl, 0.0, g)
"""
        new = """        cl = clamp[ii] & (a <= a_ad) & (Pnet < 0)
        if cl.any():
            Id_c = (V - R * Ii) / (L + 1.5 * Lam[ii])
            Idot = np.where(cl, Id_c, Idot)
            g = np.where(cl, -1.5 * Id_c / Ii, g)
        Pmake = np.where(cl, -Pnet, 0.0)
"""
        assert old in src
        src = src.replace(old, new)
        old2 = "        acc['burn_reac'][ii] += Rreac * dt\n"
        assert old2 in src
        src = src.replace(old2, old2 + "        acc['E_make'][ii] += Pmake * dt\n")
        old3 = "'E_fus_flat', 'burn_reac')}"
        assert old3 in src
        src = src.replace(old3, "'E_fus_flat', 'burn_reac', 'E_make')}")
        old4 = "    lhs = acc['E_src'] - acc['E_conv']\n"
        assert old4 in src
        src = src.replace(old4, "    lhs = acc['E_src'] - acc['E_conv'] + acc['E_make']\n")
    m = types.ModuleType('qmap_' + variant)
    m.__file__ = os.path.join(SRC, 'stage_a_qmap.py')
    exec(compile(src, m.__file__, 'exec'), m.__dict__)
    return m


def ledger(A, acc, r, charge):
    P = A.P
    En = acc['E_fus'] * (P.E_NEUT / P.E_FUS)
    E_heat = (A.MBLK * En + acc['E_alpha_esc'] + acc['E_brem'] + acc['E_sync'] + acc['E_end'] + acc['E_Rend']
              + acc['U_end'])
    E_drv = acc['E_src'] + acc['E_form'] + acc['E_flow'] + (acc.get('E_make', 0) if charge else 0)
    return (A.ETA_TH * E_heat + r * acc['E_conv']) / (E_drv / A.ETA_CH + A.F_AUX * A.ETA_TH * E_heat)


def valid(acc):
    return ((acc['fail'] == 0) & (acc['a_min'] >= 10e-6) & (acc['n_max'] <= 1e28)
            & (acc['g_vA_max'] <= 0.3) & (acc['burnup'] <= 0.5))


def point():
    out = {}
    for adb in ('fuze', 'anchor'):
        for tsw in (1e-6, 2e-6, 5e-6, 10e-6):
            for variant in ('track', 'floor'):
                A = load('track' if variant == 'track' else 'floor')
                fdep = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))
                p = {k: np.array([v]) for k, v in dict(I_pk=1.5e6, ell=0.75, tau=10e-6, T_pk=32.0, f_end=0.2,
                                                         t_sw=tsw).items()}
                p['K'] = np.array([A.K_FUZE if adb == 'fuze' else A.K_ANCH])
                p['sync_rj'] = np.array([True]); p['clamp'] = np.array([True]); p['yfac'] = np.array([1.0])
                acc = A.simulate(p, fdep)
                key = f'{adb} t_sw={tsw*1e6:g}us {variant}'
                row = dict(a_pk_ad_um=1e6 * float(acc['a_pk_ad'][0]), a_min_um=1e6 * float(acc['a_min'][0]),
                           n_max=float(acc['n_max'][0]), E_fus_MJ=float(acc['E_fus'][0]) / 1e6,
                           E_src_MJ=float(acc['E_src'][0]) / 1e6, valid=bool(valid(acc)[0]),
                           fail=int(acc['fail'][0]), closure=float(acc['closure'][0]))
                if variant == 'track':
                    row['Q_r0.6'] = float(ledger(A, acc, 0.6, False)[0])
                else:
                    row['E_make_MJ'] = float(acc['E_make'][0]) / 1e6
                    row['Q_r0.6_floorC'] = float(ledger(A, acc, 0.6, True)[0])
                    row['Q_r0.6_floorF'] = float(ledger(A, acc, 0.6, False)[0])
                out[key] = row
                print(key, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}))
    json.dump(out, open(os.path.join(HERE, 'trueclamp_point.json'), 'w'), indent=1)


def grid(yfacs):
    A = load('floor')
    fdep = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))
    axes = dict(A.AXES_CAL, yfac=yfacs)
    p, cols = A.build_grid(axes)
    acc = A.simulate(p, fdep)
    ok = valid(acc)
    res = {}
    for charge, tag in ((True, 'floorC'), (False, 'floorF')):
        Q = ledger(A, acc, 0.6, charge)
        for adb in ('fuze', 'anchor'):
            for fe in (0.2, 0.5):
                for y in yfacs:
                    m = ok & (np.array(cols['adiabat']) == adb) & np.isclose(p['f_end'], fe) & np.isclose(p['yfac'], y)
                    m3 = m & (acc['Vpk'] <= 3e6)
                    if not m3.any():
                        res[f'{tag} {adb} f_end={fe} y={y}'] = None
                        continue
                    k = np.where(m3)[0][np.argmax(Q[m3])]
                    r = dict(Q=float(Q[k]), I_pk=float(p['I_pk'][k]), ell=float(p['ell'][k]), tau=float(p['tau'][k]),
                             T_pk=float(p['T_pk'][k]), t_sw=float(p['t_sw'][k]), Vpk_MV=float(acc['Vpk'][k]) / 1e6,
                             a_min_um=1e6 * float(acc['a_min'][k]), a_pk_ad_um=1e6 * float(acc['a_pk_ad'][k]),
                             n_max=float(acc['n_max'][k]), E_make_over_E_src=float(acc['E_make'][k] / acc['E_src'][k]),
                             n_valid=int(m.sum()))
                    # long-column view: best at ell >= 3 m, tau <= 3 us
                    ml = m3 & (p['ell'] >= 3) & (p['tau'] <= 3e-6)
                    r['Q_best_ell>=3_tau<=3us'] = float(Q[ml].max()) if ml.any() else None
                    res[f'{tag} {adb} f_end={fe} y={y}'] = r
                    print(f'{tag} {adb} f_end={fe} y={y}', json.dumps(r))
    print('fails', np.bincount(acc['fail'], minlength=4).tolist(), 'n', len(ok), 'valid', int(ok.sum()),
          'max|closure| valid', float(np.abs(acc['closure'][ok]).max()) if ok.any() else None)
    json.dump(res, open(os.path.join(HERE, 'trueclamp_grid.json'), 'w'), indent=1)


def yscan(yfacs):
    """Best charged-floor Q (r=0.6, Vpk<=3 MV, valid) per adiabat and y, f_end=0.2, split by column length."""
    A = load('floor')
    fdep = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))
    axes = dict(A.AXES_CAL, f_end=[0.2], yfac=yfacs)
    p, cols = A.build_grid(axes)
    acc = A.simulate(p, fdep)
    ok = valid(acc) & (acc['Vpk'] <= 3e6)
    out = {}
    for charge, tag in ((True, 'floorC'), (False, 'floorF')):
        Q = ledger(A, acc, 0.6, charge)
        for adb in ('fuze', 'anchor'):
            for y in yfacs:
                m = ok & (np.array(cols['adiabat']) == adb) & np.isclose(p['yfac'], y)
                row = {}
                for lab, mm in (('all', m), ('ell=0.75', m & np.isclose(p['ell'], 0.75)),
                                ('ell=0.75_I=1.5MA_tau=10us', m & np.isclose(p['ell'], 0.75) & np.isclose(p['I_pk'], 1.5e6) & np.isclose(p['tau'], 10e-6)),
                                ('ell=5', m & np.isclose(p['ell'], 5.0)),
                                ('ell=5_tau<=3us', m & np.isclose(p['ell'], 5.0) & (p['tau'] <= 3e-6)),
                                ('ell<=5_tau<=3us', m & (p['tau'] <= 3e-6))):
                    row[lab] = float(Q[mm].max()) if mm.any() else None
                out[f'{tag} {adb} f_end=0.2 y={y}'] = row
                print(f'{tag} {adb} y={y}', json.dumps({k: (round(v, 3) if v is not None else None) for k, v in row.items()}))
    fn = os.path.join(HERE, 'trueclamp_yscan.json')
    prev = json.load(open(fn)) if os.path.exists(fn) else {}
    prev.update(out)
    json.dump(prev, open(fn, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'point':
        point()
    elif sys.argv[1] == 'yscan':
        yscan([float(x) for x in sys.argv[2:]])
    else:
        grid([float(x) for x in sys.argv[2:]] or [1.0, 0.15])
