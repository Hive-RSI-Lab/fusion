"""Stage A: 0-D circuit + Bennett + power-balance model of a pulsed SFS D-T Z-pinch
with field-energy recovery. Current I(t) and radius a(t) are both free.

State per run: I, ln a, fuel fraction phi; ion line density N fixed (flow
replenishes what leaves the ends). T is slaved to I by the Bennett relation
  mu0 I^2/(8 pi) = 2 N k T        (Te = Ti = T, Z = 1).
Plasma energy (U = 3 N k T ell) and circuit give a 2x2 linear system:
  4W g + 6W Idot/I = P_net                      (g = adot/a, W = N k T ell)
  L Idot - Lam I g = V - R I                    (Lam = mu0 ell/2pi)
=> Idot (L + 1.5 Lam) = V - R I + Lam I P_net/(4W).
P_net = I^2 R_p + f_dep P_alpha - P_brem - P_sync - P_end.

Driver programme (per run): rise at constant V_r until I = I_pk; flux-hold
flat-top (V = I R) for tau_p; ramp-down at constant -V_rec into a converter
until I = I_0 (energy E_conv returned at efficiency r).
"""
import json
import os
import sys
import time
import itertools
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phys as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'results')

# ---- assumptions [N] (ranges scanned or stated in README) ----
ETA_TH, MBLK, ETA_CH, F_AUX = 0.40, 1.15, 0.90, 0.05   # same constants as round 1
L_EXT = 20e-9         # driver + feed inductance, H (sensitivity 10-50 nH)
R_EXT = 0.2e-3        # driver + feed resistance, ohm
B_WALL = 0.05         # return-current radius b, m (sensitivity 0.02-0.10)
I0_FRAC = 0.1         # formation current / I_pk; ramp-down ends here
BETA_RJ_HARM = 10.0   # RJ bound up to 10th cyclotron harmonic
A_COLLAPSE = 5e-6     # a below this: radiative/burn collapse -> run invalid
N_VALID = 1e28        # n above this flagged as beyond-model

# adiabat constants K = T a^(4/3) / N^(2/3)  (T keV, a m, N 1/m)
K_FUZE = 1.0 * (3e-3) ** (4 / 3) / (6.2e18) ** (2 / 3)          # 200 kA, 1 keV, 3 mm [M]
N_ANCH = P.bennett_N(2e6, 32.0)
K_ANCH = 32.0 * (120e-6) ** (4 / 3) / N_ANCH ** (2 / 3)          # Shumlak 2 MA anchor [X]


class FdepTable:
    def __init__(self, path):
        d = json.load(open(path))
        self.X = np.log(np.array(d['X_grid']))
        self.I = np.log(np.array(d['I_grid']))
        self.T = np.array(d['T_grid'])
        self.f = np.array(d['fdep'])          # [I, T, X]

    def __call__(self, I, T, X):
        li = np.clip(np.log(I), self.I[0], self.I[-1])
        lx = np.clip(np.log(np.maximum(X, 1e-12)), self.X[0], self.X[-1])
        tt = np.clip(T, self.T[0], self.T[-1])
        # bilinear in (logI, logX) for each T, then linear in T
        i = np.clip(np.searchsorted(self.I, li) - 1, 0, len(self.I) - 2)
        x = np.clip(np.searchsorted(self.X, lx) - 1, 0, len(self.X) - 2)
        wi = (li - self.I[i]) / (self.I[i + 1] - self.I[i])
        wx = (lx - self.X[x]) / (self.X[x + 1] - self.X[x])
        out = 0
        wt = (tt - self.T[0]) / (self.T[1] - self.T[0])
        for j, wj in ((0, 1 - wt), (1, wt)):
            f00 = self.f[i, j, x]; f01 = self.f[i, j, x + 1]
            f10 = self.f[i + 1, j, x]; f11 = self.f[i + 1, j, x + 1]
            out = out + wj * ((1 - wi) * ((1 - wx) * f00 + wx * f01) + wi * ((1 - wx) * f10 + wx * f11))
        return np.clip(out, 0.0, 1.0)


def simulate(p, fdep, dt_max=2e-9, max_steps=400000, current_hold=False, record=None):
    """p: dict of equal-length arrays: I_pk, ell, tau, T_pk, f_end, t_sw, K, sync_rj(bool),
    optional fdep_override (array, nan = use table)."""
    n = len(p['I_pk'])
    Ipk = p['I_pk']; ell = p['ell']; tau = p['tau']; Tpk = p['T_pk']
    fend = p['f_end']; tsw = p['t_sw']; K = p['K']; rj = p['sync_rj']
    fo = p.get('fdep_override', np.full(n, np.nan))
    clamp = p.get('clamp', np.zeros(n, bool))   # radius floor: a >= a_ad(I) in every phase (see below)
    yfac = p.get('yfac', np.ones(n))            # reactivity multiplier (FuZE yield calibration)
    N = P.bennett_N(Ipk, Tpk)
    Lam = P.MU0 * ell / (2 * np.pi)
    Lint = P.MU0 * ell / (8 * np.pi)
    a_pk_ad = (K * N ** (2 / 3) / Tpk) ** 0.75
    # formation state on the calibrated adiabat (revised after review, second pass): the column forms at
    # I0 with a0 = a_ad(I0) = a_pk_ad (I_pk/I0)^1.5. The old code took I0 = 0.1 I_pk and capped a0 at 0.4 b;
    # where the cap bound (FuZE adiabat, high I_pk, low T_pk) the column started BELOW its calibrated
    # adiabat (lower entropy than FuZE) and every FuZE floor point with Q > 1.33 came from such starts.
    # Now I0 is raised until a_ad(I0) fits inside 0.4 b. The ramp-down still ends at I_stop = 0.1 I_pk.
    I_stop = I0_FRAC * Ipk
    I0 = np.maximum(I_stop, Ipk * (a_pk_ad / (0.4 * B_WALL)) ** (2 / 3))
    I0 = np.minimum(I0, 0.9 * Ipk)
    a0 = a_pk_ad * (Ipk / I0) ** 1.5
    a0 = np.minimum(a0, 0.4 * B_WALL)
    I = I0.copy(); la = np.log(a0); phi = np.ones(n); t = np.zeros(n)
    phase = np.zeros(n, int)                # 0 rise, 1 flat, 2 ramp, 3 done
    t_ph = np.zeros(n)
    Ltot_pk_ad = L_EXT + Lint + Lam * np.log(B_WALL / a_pk_ad) + 1.5 * Lam
    V_r = Ltot_pk_ad * (Ipk - I0) / tsw
    V_rec = np.zeros(n)
    acc = {k: np.zeros(n) for k in ('E_src', 'E_conv', 'E_fus', 'E_alpha_esc', 'E_alpha_dep', 'E_brem', 'E_sync',
                                     'E_end', 'E_Rend', 'E_Rext', 'E_ohm', 'E_flow', 'Vpk', 'n_max', 'T_max',
                                     'I_max', 'g_vA_max', 'g_vA_rise', 'E_fus_flat', 'burn_reac', 'E_make')}
    acc['a_min'] = np.full(n, np.inf)
    acc['fdep_mean_num'] = np.zeros(n)
    acc['t_rise'] = np.zeros(n); acc['t_ramp'] = np.zeros(n)
    acc['fail'] = np.zeros(n, int)
    T0 = P.bennett_T(I0, N)
    U0 = 3 * N * T0 * P.KEV * ell
    Emag0 = 0.5 * (L_EXT + Lint + Lam * np.log(B_WALL / a0)) * I0 ** 2
    acc['E_form'] = U0 + Emag0
    active = np.arange(n)
    step = 0
    while active.size and step < max_steps:
        step += 1
        ii = active
        Ii = I[ii]; a = np.exp(la[ii]); Ni = N[ii]; li = ell[ii]; ph = phase[ii]
        T = P.bennett_T(Ii, Ni)
        ne = Ni / (np.pi * a ** 2)
        vol = np.pi * a ** 2 * li
        sv = P.sigv_dt(T)
        Pfus = yfac[ii] * (phi[ii] * ne) ** 2 / 4 * sv * P.E_FUS * vol
        Pal = Pfus * (P.E_ALPHA / P.E_FUS)
        X = li / (P.V_ALPHA * P.tau_s_alpha(ne, T))
        fd = np.where(np.isnan(fo[ii]), fdep(Ii, T, X), fo[ii])
        Pbr = P.p_brem(ne, T) * vol
        Ba = P.MU0 * Ii / (2 * np.pi * a)
        Psy = P.p_sync_thin(ne, Ba ** 2 / 2, T) * vol
        Psy_rj = P.p_sync_rj_surface(Ba, T, BETA_RJ_HARM) * 2 * np.pi * a * li
        Psy = np.where(rj[ii], np.minimum(Psy, Psy_rj), Psy)
        vA = P.v_alfven_bennett(T)
        vz = fend[ii] * vA
        Pend = 5 * Ni * T * P.KEV * vz
        Rp = P.eta_spitzer(ne, T) * li / (np.pi * a ** 2)
        Rend = P.MU0 * vz / (8 * np.pi)
        R = R_EXT + Rp + Rend
        W = Ni * T * P.KEV * li
        Pnet = Ii ** 2 * Rp + fd * Pal - Pbr - Psy - Pend
        L = L_EXT + Lint[ii] + Lam[ii] * np.log(B_WALL / a)
        V = np.where(ph == 0, V_r[ii], np.where(ph == 1, R * Ii, -V_rec[ii]))
        if current_hold:
            # flat-top: programme V so that Idot = 0
            Vh = R * Ii - Lam[ii] * Ii * Pnet / (4 * W)
            V = np.where(ph == 1, Vh, V)
        Idot = (V - R * Ii + Lam[ii] * Ii * Pnet / (4 * W)) / (L + 1.5 * Lam[ii])
        g = (Pnet - 6 * W * Idot / Ii) / (4 * W)
        # radius floor (revised after review): in EVERY phase (rise, flat-top, ramp) the column may not go
        # below its formation adiabat a_ad(I) = a_pk_ad (I_pk/I)^1.5. On the floor with P_net < 0 the column
        # moves along the adiabat (g = -1.5 Idot/I, so 4Wg + 6W Idot/I = 0) and a heater supplies -P_net.
        # The circuit then gives Idot = (V - R I)/(L + 1.5 Lam). The heater energy is booked as E_make and
        # charged to the driver in ledger() (charge=False gives the free-heater upper bound).
        # The original code applied this only for ph >= 1, so loss-driven contraction during the rise
        # compressed the column ~9x below its adiabat (REVIEW.md section 2).
        a_ad = a_pk_ad[ii] * (Ipk[ii] / Ii) ** 1.5
        cl = clamp[ii] & (a <= a_ad) & (Pnet < 0)
        if cl.any():
            Id_c = (V - R * Ii) / (L + 1.5 * Lam[ii])
            Idot = np.where(cl, Id_c, Idot)
            g = np.where(cl, -1.5 * Id_c / Ii, g)
        Pmake = np.where(cl, -Pnet, 0.0)
        Rreac = Pfus / P.E_FUS
        dphi = -2 * Rreac / (Ni * li) + (1 - phi[ii]) * vz / li
        # adaptive dt
        dt = np.full(ii.size, dt_max)
        dt = np.minimum(dt, 0.01 / np.maximum(np.abs(g), 1e-30))
        dt = np.minimum(dt, 0.01 * Ii / np.maximum(np.abs(Idot), 1e-30))
        dt = np.minimum(dt, 0.02 * np.maximum(phi[ii], 0.02) / np.maximum(np.abs(dphi), 1e-30))
        # do not overshoot the flat-top end
        rem = np.where(ph == 1, tau[ii] - (t[ii] - t_ph[ii]), np.inf)
        dt = np.maximum(np.minimum(dt, np.maximum(rem, 0) + 1e-15), 1e-14)
        # accumulate
        acc['E_src'][ii] += np.where(ph < 2, V * Ii, 0) * dt
        acc['E_conv'][ii] += np.where(ph == 2, -V * Ii, 0) * dt
        acc['E_fus'][ii] += Pfus * dt
        acc['E_fus_flat'][ii] += np.where(ph == 1, Pfus, 0) * dt
        acc['E_alpha_esc'][ii] += (1 - fd) * Pal * dt
        acc['E_alpha_dep'][ii] += fd * Pal * dt
        acc['fdep_mean_num'][ii] += fd * Pal * dt
        acc['E_brem'][ii] += Pbr * dt
        acc['E_sync'][ii] += Psy * dt
        acc['E_end'][ii] += Pend * dt
        acc['E_Rend'][ii] += Rend * Ii ** 2 * dt
        acc['E_Rext'][ii] += R_EXT * Ii ** 2 * dt
        acc['E_ohm'][ii] += Rp * Ii ** 2 * dt
        acc['E_flow'][ii] += 0.5 * P.M_DT * Ni * vz ** 3 * dt
        acc['burn_reac'][ii] += Rreac * dt
        acc['E_make'][ii] += Pmake * dt
        acc['Vpk'][ii] = np.maximum(acc['Vpk'][ii], np.abs(V))
        acc['n_max'][ii] = np.maximum(acc['n_max'][ii], ne)
        acc['T_max'][ii] = np.maximum(acc['T_max'][ii], T)
        acc['I_max'][ii] = np.maximum(acc['I_max'][ii], Ii)
        acc['a_min'][ii] = np.minimum(acc['a_min'][ii], a)
        gv = np.abs(g) * a / vA
        acc['g_vA_max'][ii] = np.maximum(acc['g_vA_max'][ii], np.where(ph > 0, gv, 0))
        acc['g_vA_rise'][ii] = np.maximum(acc['g_vA_rise'][ii], np.where(ph == 0, gv, 0))
        if record is not None:
            record(step, ii, t[ii], Ii, a, T, V, Pfus, fd, ph)
        # advance (explicit Euler with small relative steps)
        I[ii] = Ii + Idot * dt
        la[ii] = la[ii] + g * dt
        phi[ii] = np.clip(phi[ii] + dphi * dt, 0, 1)
        t[ii] = t[ii] + dt
        # phase logic
        tn = t[ii]
        rise_done = (ph == 0) & (I[ii] >= Ipk[ii])
        rise_fail = (ph == 0) & (tn > 5 * tsw[ii])
        acc['t_rise'][ii[rise_done]] = tn[rise_done]
        phase[ii[rise_done]] = 1; t_ph[ii[rise_done]] = tn[rise_done]
        flat_done = (ph == 1) & (tn - t_ph[ii] >= tau[ii] * (1 - 1e-9))
        jj = ii[flat_done]
        if jj.size:
            aj = np.exp(la[jj])
            Lj = L_EXT + Lint[jj] + Lam[jj] * np.log(B_WALL / aj)
            V_rec[jj] = (Lj + 1.5 * Lam[jj]) * I[jj] / tsw[jj]
            phase[jj] = 2; t_ph[jj] = tn[flat_done]
        ramp_done = (ph == 2) & ((I[ii] <= I_stop[ii]) | (np.exp(la[ii]) >= 0.5 * B_WALL))
        acc['t_ramp'][ii[ramp_done]] = tn[ramp_done] - t_ph[ii[ramp_done]]
        coll = np.exp(la[ii]) < A_COLLAPSE
        bad = rise_fail | coll | (I[ii] <= 0)
        acc['fail'][ii[rise_fail]] = 1
        acc['fail'][ii[coll]] = 2
        phase[ii[ramp_done | bad]] = 3
        active = active[phase[active] < 3]
    acc['fail'][phase < 3] = 3                       # step cap
    a_end = np.exp(la); T_end = P.bennett_T(np.maximum(I, 1), N)
    acc['U_end'] = 3 * N * T_end * P.KEV * ell
    acc['Emag_end'] = 0.5 * (L_EXT + Lint + Lam * np.log(B_WALL / a_end)) * I ** 2
    acc['I_end'] = I; acc['a_end'] = a_end
    acc['I0'] = I0; acc['a0'] = a0
    acc['N'] = N; acc['a_pk_ad'] = a_pk_ad; acc['V_r'] = V_r; acc['V_rec'] = V_rec
    acc['fdep_eff'] = acc['fdep_mean_num'] / np.maximum(acc['E_fus'] * 0.2, 1e-30)
    acc['E_field_pk_ad'] = 0.5 * (L_EXT + Lint + Lam * np.log(B_WALL / a_pk_ad)) * Ipk ** 2
    acc['burnup'] = 2 * acc['burn_reac'] / (N * ell + N * fend * P.v_alfven_bennett(Tpk) * (tau + 2 * tsw))
    # energy closure: E_src - E_conv + E_make = dEmag + dU + Rext + Rend + brem + sync + end - alpha_dep
    lhs = acc['E_src'] - acc['E_conv'] + acc['E_make']
    rhs = (acc['Emag_end'] + acc['U_end'] - acc['E_form'] + acc['E_Rext'] + acc['E_Rend'] + acc['E_brem']
           + acc['E_sync'] + acc['E_end'] - acc['E_alpha_dep'])
    acc['closure'] = (lhs - rhs) / np.maximum(acc['E_src'], 1e-30)
    return acc


def ledger(acc, r, charge=True):
    """Q_eng (round-1 form): (eta_th E_heat + r E_conv)/(E_drv/eta_ch + f_aux eta_th E_heat).
    E_heat = M*E_n + escaped alphas + radiation + end enthalpy + Poynting into the end
    electrode + residual plasma energy. Driver-internal R losses are not recovered.
    charge=True: the floor heater energy E_make is drawn from the driver (default, verdict ledger).
    charge=False: the heater is free (upper bound only)."""
    En = acc['E_fus'] * (P.E_NEUT / P.E_FUS)
    E_heat = (MBLK * En + acc['E_alpha_esc'] + acc['E_brem'] + acc['E_sync'] + acc['E_end'] + acc['E_Rend']
              + acc['U_end'])
    E_drv = acc['E_src'] + acc['E_form'] + acc['E_flow'] + (acc['E_make'] if charge else 0.0)
    Q = (ETA_TH * E_heat + r * acc['E_conv']) / (E_drv / ETA_CH + F_AUX * ETA_TH * E_heat)
    # alternative 'net draw' form: recovered energy offsets the draw
    Qnet = (1 - F_AUX) * ETA_TH * E_heat / np.maximum(E_drv / ETA_CH - r * acc['E_conv'], 1e-9)
    Qnet = np.where(E_drv / ETA_CH - r * acc['E_conv'] > 0, Qnet, np.inf)
    return Q, Qnet, E_heat, E_drv


AXES = dict(
    I_pk=[0.5e6, 0.75e6, 1e6, 1.5e6, 2e6, 3e6, 4e6, 6e6],
    ell=[0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0],
    tau=[1e-6, 2e-6, 3e-6, 5e-6, 10e-6],
    T_pk=[12.0, 16.0, 24.0, 32.0, 48.0],
    f_end=[0.05, 0.1, 0.2, 0.3, 0.5],
    t_sw=[1e-6, 2e-6, 5e-6, 10e-6],
    adiabat=['anchor', 'fuze'],
    sync=['rj', 'thin'],
    clamp=[0],
    yfac=[1.0],
)
# first grid (clamp 0): loss-driven contraction below the formation adiabat allowed ("collapse fork",
# not the verdict model after review). Second grid (clamp 1, verdict model): radius floor = formation
# adiabat in every phase, heater charged, and the reactivity multiplied by y (FuZE yield benchmark:
# model/measured ~ 7-350x at 200 kA, 1e3-1e4x at 370 kA)
AXES_CAL = dict(AXES, f_end=[0.1, 0.2, 0.5], sync=['rj'], clamp=[1], yfac=[1.0, 0.3, 0.15, 0.03])
R_LIST = [0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9]


def build_grid(axes):
    keys = list(axes)
    combos = list(itertools.product(*[axes[k] for k in keys]))
    cols = {k: [c[i] for c in combos] for i, k in enumerate(keys)}
    p = {k: np.array(cols[k], dtype=float) for k in ('I_pk', 'ell', 'tau', 'T_pk', 'f_end', 't_sw')}
    p['K'] = np.where(np.array(cols['adiabat']) == 'anchor', K_ANCH, K_FUZE)
    p['sync_rj'] = np.array(cols['sync']) == 'rj'
    p['clamp'] = np.array(cols['clamp']) == 1
    p['yfac'] = np.array(cols['yfac'], float)
    return p, cols


KEYS_OUT = ['E_src', 'E_conv', 'E_form', 'E_fus', 'E_fus_flat', 'E_alpha_esc', 'E_brem', 'E_sync', 'E_end',
            'E_Rend', 'E_ohm', 'E_flow', 'U_end', 'Vpk', 'V_r', 'V_rec', 'a_min', 'n_max', 'T_max', 'I_max',
            'fdep_eff', 'burnup', 'g_vA_max', 'g_vA_rise', 'closure', 'fail', 't_rise', 't_ramp', 'a_pk_ad',
            'E_field_pk_ad', 'E_make', 'I0', 'a0']


def full_grid(quick=False):
    axes = dict(AXES)
    axes2 = dict(AXES_CAL)
    if quick:
        q = dict(I_pk=[1e6, 2e6, 4e6], ell=[0.75, 2.0, 5.0], tau=[1e-6, 3e-6], T_pk=[16.0, 32.0],
                 f_end=[0.1, 0.2], t_sw=[2e-6], adiabat=['anchor', 'fuze'], sync=['rj'])
        axes.update(q); axes2.update(q); axes2.update(f_end=[0.2])
    p, cols = build_grid(axes)
    p2, cols2 = build_grid(axes2)
    for k in p:
        p[k] = np.concatenate([p[k], p2[k]])
    for k in cols:
        cols[k] = list(cols[k]) + list(cols2[k])
    return axes, p, cols


def header(axes):
    return (list(axes) + KEYS_OUT + [f'Q_r{r:g}' for r in R_LIST] + [f'Qnet_r{r:g}' for r in R_LIST]
            + [f'Qfree_r{r:g}' for r in R_LIST])


def run_rows(axes, p, cols, idx, fdep):
    """simulate the runs idx of the grid; return csv rows (first field = run index) and a digest."""
    sub = {k: v[idx] for k, v in p.items()}
    t0 = time.time()
    acc = simulate(sub, fdep)
    wall = time.time() - t0
    Qs = {}
    for r in R_LIST:
        Q, Qn, Eh, Ed = ledger(acc, r)
        Qf, _, _, _ = ledger(acc, r, charge=False)
        Qs[r] = (Q, Qn, Qf)
    rows = []
    for j, k in enumerate(idx):
        row = [int(k)] + [cols[a][k] for a in axes]
        row += [f'{acc[x][j]:.5g}' for x in KEYS_OUT]
        row += [f'{Qs[r][0][j]:.4g}' for r in R_LIST] + [f'{Qs[r][1][j]:.4g}' for r in R_LIST]
        row += [f'{Qs[r][2][j]:.4g}' for r in R_LIST]
        rows.append(row)
    ok = acc['fail'] == 0
    msg = (f'{len(idx)} runs in {wall:.1f} s; fails: {np.bincount(acc["fail"], minlength=4).tolist()} '
           f'max |closure| {float(np.nanmax(np.abs(acc["closure"][ok]))) if ok.any() else None}')
    return rows, msg


def main():
    """python stage_a_qmap.py                 whole grid in one process -> results/stageA_runs.csv
       python stage_a_qmap.py --part k/N      runs k, k+N, k+2N, ... -> $SFS_PARTS/stageA_part<k>of<N>.csv
       python stage_a_qmap.py --merge N       join the N parts (in run order) -> results/stageA_runs.csv
       The parts let the grid go through the scheduler's short lane in pieces; the merged file is the
       same as the one-process file."""
    import csv
    quick = '--quick' in sys.argv
    axes, p, cols = full_grid(quick)
    n = len(p['I_pk'])
    os.makedirs(RES, exist_ok=True)
    fn = os.path.join(RES, 'stageA_runs_quick.csv' if quick else 'stageA_runs.csv')
    parts_dir = os.environ.get('SFS_PARTS', os.path.join(RES, 'parts'))
    if '--merge' in sys.argv:
        N = int(sys.argv[sys.argv.index('--merge') + 1])
        # parts are interleaved (run i is line i//N of part i%N): stream them round-robin
        fs = [open(os.path.join(parts_dir, f'stageA_part{k}of{N}.csv')) for k in range(N)]
        rds = [csv.reader(f) for f in fs]
        for rd in rds:
            next(rd)
        ifail = 1 + len(axes) + KEYS_OUT.index('fail')
        fail = np.zeros(4, int)
        with open(fn, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(header(axes))
            for i in range(n):
                r = next(rds[i % N])
                assert int(r[0]) == i, 'parts incomplete or out of order'
                fail[int(float(r[ifail]))] += 1
                w.writerow(r[1:])
        for rd in rds:
            assert next(rd, None) is None, 'extra rows in parts'
        for f in fs:
            f.close()
        print(f'merged {N} parts, {n} runs; fails: {fail.tolist()}')
        return
    fdep = FdepTable(os.path.join(RES, 'stageB_fdep.json'))
    if '--part' in sys.argv:
        k, N = (int(x) for x in sys.argv[sys.argv.index('--part') + 1].split('/'))
        idx = np.arange(n)[k::N]
        rows, msg = run_rows(axes, p, cols, idx, fdep)
        os.makedirs(parts_dir, exist_ok=True)
        out = os.path.join(parts_dir, f'stageA_part{k}of{N}.csv')
        with open(out + '.tmp', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['run'] + header(axes))
            w.writerows(rows)
        os.replace(out + '.tmp', out)
        print(f'part {k}/{N}:', msg)
        return
    rows, msg = run_rows(axes, p, cols, np.arange(n), fdep)
    with open(fn, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header(axes))
        for r in rows:
            w.writerow(r[1:])
    print(msg)


if __name__ == '__main__':
    main()
