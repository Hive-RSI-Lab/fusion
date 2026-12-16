"""Round-3 long-column SFS model: the round-2 floor-enforced 0-D model, copied and extended.

Origin: research/novel/r2/sfs-pinch/src/stage_a_qmap.py (working-tree version with the second-pass
"formation on the calibrated adiabat" fix; a verbatim snapshot is kept beside this file as
stage_a_qmap_r2_snapshot.py) and research/novel/r2/sfs-pinch/review/trueclamp.py (copy kept as
trueclamp_r2_original.py). The round-2 files are not edited.

Physics is unchanged from round 2 (see the r2 README):
  Bennett   mu0 I^2/(8 pi) = 2 N k T, N fixed per run;
  4W g + 6W Idot/I = P_net,  L Idot - Lam I g = V - R I,
  P_net = I^2 R_p + f_dep P_alpha - P_br - P_sync - P_end.
  Radius floor (reviewer's model, clamp = 1): in every phase a >= a_ad(I) = a_pk_ad (I_pk/I)^1.5; on the
  floor with P_net < 0 the column moves along the adiabat and a heater supplies -P_net (E_make).

Round-3 additions (all switchable; defaults reproduce round 2):
  form      0 = legacy formation (I0 = 0.1 I_pk, a0 capped at 0.4 b; the reviewer's runs),
            1 = formation on the adiabat (r2 second-pass fix; I0 raised until a_ad(I0) <= 0.4 b).
  vz_abs    absolute axial end-loss speed, m/s (nan = f_end v_A as in round 2).
  c_imp     carbon atoms per fuel ion in the column (electrode erosion); dilutes fuel at fixed Bennett
            pressure and raises bremsstrahlung and resistivity by Z_eff.
  FdepTable(extrap=True) extends f_dep beyond the table's X range (X = ell/(v_alpha tau_s) > 5, reached
            by long low-current columns) with a power-law approach to 1 fitted to the last two points.
"""
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phys as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # hybrids copy: data lives in e_sfs/data
DATA = os.path.join(ROOT, 'data')
RES = os.path.join(ROOT, 'results')

# ---- round-2 assumptions, unchanged ----
ETA_TH, MBLK, ETA_CH, F_AUX = 0.40, 1.15, 0.90, 0.05
L_EXT = 20e-9
R_EXT = 0.2e-3
B_WALL = 0.05
I0_FRAC = 0.1
BETA_RJ_HARM = 10.0
A_COLLAPSE = 5e-6
N_VALID = 1e28

# adiabat constants K = T a^(4/3) / N^(2/3)  (T keV, a m, N 1/m)
K_FUZE = 1.0 * (3e-3) ** (4 / 3) / (6.2e18) ** (2 / 3)          # FuZE 200 kA, 1 keV, 3 mm [M] (r2)
N_ANCH = P.bennett_N(2e6, 32.0)
K_ANCH = 32.0 * (120e-6) ** (4 / 3) / N_ANCH ** (2 / 3)          # Shumlak 2 MA anchor [X] (r2)
# round 3: FuZE 250 kA pinch, Levitt et al. PRL 132 155101 (2024): a = 6 mm, n = 5e16 cm^-3, T = 1.5 keV [M]
A_LEV, N_LEV, T_LEV, I_LEV = 6e-3, 5e22, 1.5, 250e3
NL_LEV = N_LEV * np.pi * A_LEV ** 2
K_MEAS = T_LEV * A_LEV ** (4 / 3) / NL_LEV ** (2 / 3)
K_BY_NAME = {'fuze': K_FUZE, 'anchor': K_ANCH, 'meas': K_MEAS}


class FdepTable:
    def __init__(self, path=os.path.join(DATA, 'stageB_fdep.json'), extrap=False):
        d = json.load(open(path))
        self.X = np.log(np.array(d['X_grid']))
        self.I = np.log(np.array(d['I_grid']))
        self.T = np.array(d['T_grid'])
        self.f = np.array(d['fdep'])          # [I, T, X]
        self.extrap = extrap

    def _interp(self, li, tt, lx):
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
        return out

    def __call__(self, I, T, X):
        li = np.clip(np.log(I), self.I[0], self.I[-1])
        lx_raw = np.log(np.maximum(X, 1e-12))
        lx = np.clip(lx_raw, self.X[0], self.X[-1])
        tt = np.clip(T, self.T[0], self.T[-1])
        out = self._interp(li, tt, lx)
        if self.extrap:
            # beyond the last X: 1 - f = (1 - f_last) (X_last/X)^p, p from the last two table points
            f1 = out
            f0 = self._interp(li, tt, np.full_like(lx, self.X[-2]))
            p = np.log(np.maximum(1 - f0, 1e-6) / np.maximum(1 - f1, 1e-6)) / (self.X[-1] - self.X[-2])
            beyond = lx_raw > self.X[-1]
            ext = 1 - (1 - f1) * np.exp(-np.maximum(p, 0) * (lx_raw - self.X[-1]))
            out = np.where(beyond, ext, out)
        return np.clip(out, 0.0, 1.0)


def simulate(p, fdep, dt_max=2e-9, max_steps=400000, record=None):
    """p: dict of equal-length arrays: I_pk, ell, tau, T_pk, f_end, t_sw, K, sync_rj(bool), clamp(bool),
    yfac; optional form (0 legacy / 1 adiabat, default 1), vz_abs (nan = f_end v_A), c_imp (default 0)."""
    n = len(p['I_pk'])
    Ipk = p['I_pk']; ell = p['ell']; tau = p['tau']; Tpk = p['T_pk']
    fend = p['f_end']; tsw = p['t_sw']; K = p['K']; rj = p['sync_rj']
    fo = p.get('fdep_override', np.full(n, np.nan))
    clamp = p.get('clamp', np.zeros(n, bool))
    yfac = p.get('yfac', np.ones(n))
    form = p.get('form', np.ones(n))
    vz_abs = p.get('vz_abs', np.full(n, np.nan))
    c = p.get('c_imp', np.zeros(n))
    # carbon impurity at fixed Bennett pressure: particles per fuel ion = 2 + 7c (ions + electrons, C6+)
    f_fuel = 2.0 / (2.0 + 7.0 * c)
    zeff = (1 + 36 * c) / (1 + 6 * c)
    brem_fac = (1 + 36 * c) * (1 + 6 * c) * f_fuel ** 2      # Z_eff n_e^2 / n^2
    fus_fac = f_fuel ** 2                                      # n_fuel^2 / n^2
    N = P.bennett_N(Ipk, Tpk)
    Lam = P.MU0 * ell / (2 * np.pi)
    Lint = P.MU0 * ell / (8 * np.pi)
    a_pk_ad = (K * N ** (2 / 3) / Tpk) ** 0.75
    I_stop = I0_FRAC * Ipk
    I0_new = np.minimum(np.maximum(I_stop, Ipk * (a_pk_ad / (0.4 * B_WALL)) ** (2 / 3)), 0.9 * Ipk)
    I0 = np.where(form > 0.5, I0_new, I_stop)
    a0 = np.minimum(a_pk_ad * (Ipk / I0) ** 1.5, 0.4 * B_WALL)
    I = I0.copy(); la = np.log(a0); phi = np.ones(n); t = np.zeros(n)
    phase = np.zeros(n, int)
    t_ph = np.zeros(n)
    Ltot_pk_ad = L_EXT + Lint + Lam * np.log(B_WALL / a_pk_ad) + 1.5 * Lam
    V_r = Ltot_pk_ad * (Ipk - I0) / tsw
    V_rec = np.zeros(n)
    acc = {k: np.zeros(n) for k in ('E_src', 'E_conv', 'E_fus', 'E_alpha_esc', 'E_alpha_dep', 'E_brem', 'E_sync',
                                     'E_end', 'E_Rend', 'E_Rext', 'E_ohm', 'E_flow', 'Vpk', 'n_max', 'T_max',
                                     'I_max', 'g_vA_max', 'g_vA_rise', 'E_fus_flat', 'burn_reac', 'E_make',
                                     'charge_C', 'X_max', 'vz_flat')}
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
        ne = Ni / (np.pi * a ** 2)           # Bennett-equivalent (pure-fuel) density
        vol = np.pi * a ** 2 * li
        sv = P.sigv_dt(T)
        Pfus = yfac[ii] * fus_fac[ii] * (phi[ii] * ne) ** 2 / 4 * sv * P.E_FUS * vol
        Pal = Pfus * (P.E_ALPHA / P.E_FUS)
        X = li / (P.V_ALPHA * P.tau_s_alpha(ne, T))
        fd = np.where(np.isnan(fo[ii]), fdep(Ii, T, X), fo[ii])
        Pbr = brem_fac[ii] * P.p_brem(ne, T) * vol
        Ba = P.MU0 * Ii / (2 * np.pi * a)
        Psy = P.p_sync_thin(ne, Ba ** 2 / 2, T) * vol
        Psy_rj = P.p_sync_rj_surface(Ba, T, BETA_RJ_HARM) * 2 * np.pi * a * li
        Psy = np.where(rj[ii], np.minimum(Psy, Psy_rj), Psy)
        vA = P.v_alfven_bennett(T)
        vz = np.where(np.isnan(vz_abs[ii]), fend[ii] * vA, vz_abs[ii])
        Pend = 5 * Ni * T * P.KEV * vz
        Rp = P.eta_spitzer(ne, T, zeff[ii]) * li / (np.pi * a ** 2)
        Rend = P.MU0 * vz / (8 * np.pi)
        R = R_EXT + Rp + Rend
        W = Ni * T * P.KEV * li
        Pnet = Ii ** 2 * Rp + fd * Pal - Pbr - Psy - Pend
        L = L_EXT + Lint[ii] + Lam[ii] * np.log(B_WALL / a)
        V = np.where(ph == 0, V_r[ii], np.where(ph == 1, R * Ii, -V_rec[ii]))
        Idot = (V - R * Ii + Lam[ii] * Ii * Pnet / (4 * W)) / (L + 1.5 * Lam[ii])
        g = (Pnet - 6 * W * Idot / Ii) / (4 * W)
        a_ad = a_pk_ad[ii] * (Ipk[ii] / Ii) ** 1.5
        cl = clamp[ii] & (a <= a_ad) & (Pnet < 0)
        if cl.any():
            Id_c = (V - R * Ii) / (L + 1.5 * Lam[ii])
            Idot = np.where(cl, Id_c, Idot)
            g = np.where(cl, -1.5 * Id_c / Ii, g)
        Pmake = np.where(cl, -Pnet, 0.0)
        Rreac = Pfus / P.E_FUS
        dphi = -2 * Rreac / (Ni * li) + (1 - phi[ii]) * vz / li
        dt = np.full(ii.size, dt_max)
        dt = np.minimum(dt, 0.01 / np.maximum(np.abs(g), 1e-30))
        dt = np.minimum(dt, 0.01 * Ii / np.maximum(np.abs(Idot), 1e-30))
        dt = np.minimum(dt, 0.02 * np.maximum(phi[ii], 0.02) / np.maximum(np.abs(dphi), 1e-30))
        rem = np.where(ph == 1, tau[ii] - (t[ii] - t_ph[ii]), np.inf)
        dt = np.maximum(np.minimum(dt, np.maximum(rem, 0) + 1e-15), 1e-14)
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
        acc['charge_C'][ii] += np.abs(Ii) * dt
        acc['X_max'][ii] = np.maximum(acc['X_max'][ii], X)
        acc['vz_flat'][ii] = np.where(ph == 1, vz, acc['vz_flat'][ii])
        acc['Vpk'][ii] = np.maximum(acc['Vpk'][ii], np.abs(V))
        acc['n_max'][ii] = np.maximum(acc['n_max'][ii], ne)
        acc['T_max'][ii] = np.maximum(acc['T_max'][ii], T)
        acc['I_max'][ii] = np.maximum(acc['I_max'][ii], Ii)
        acc['a_min'][ii] = np.minimum(acc['a_min'][ii], a)
        gv = np.abs(g) * a / vA
        acc['g_vA_max'][ii] = np.maximum(acc['g_vA_max'][ii], np.where(ph > 0, gv, 0))
        acc['g_vA_rise'][ii] = np.maximum(acc['g_vA_rise'][ii], np.where(ph == 0, gv, 0))
        if record is not None:
            record(step, ii, t[ii], Ii, a, T, V, Pfus, fd, ph, ne * f_fuel[ii] * phi[ii])
        I[ii] = Ii + Idot * dt
        la[ii] = la[ii] + g * dt
        phi[ii] = np.clip(phi[ii] + dphi * dt, 0, 1)
        t[ii] = t[ii] + dt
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
    acc['fail'][phase < 3] = 3
    a_end = np.exp(la); T_end = P.bennett_T(np.maximum(I, 1), N)
    acc['U_end'] = 3 * N * T_end * P.KEV * ell
    acc['Emag_end'] = 0.5 * (L_EXT + Lint + Lam * np.log(B_WALL / a_end)) * I ** 2
    acc['I_end'] = I; acc['a_end'] = a_end
    acc['I0'] = I0; acc['a0'] = a0
    acc['N'] = N; acc['a_pk_ad'] = a_pk_ad; acc['V_r'] = V_r; acc['V_rec'] = V_rec
    acc['fdep_eff'] = acc['fdep_mean_num'] / np.maximum(acc['E_fus'] * 0.2, 1e-30)
    acc['E_field_pk_ad'] = 0.5 * (L_EXT + Lint + Lam * np.log(B_WALL / a_pk_ad)) * Ipk ** 2
    vz_pk = np.where(np.isnan(vz_abs), fend * P.v_alfven_bennett(Tpk), vz_abs)
    acc['burnup'] = 2 * acc['burn_reac'] / (N * f_fuel * (ell + vz_pk * (tau + 2 * tsw)))
    lhs = acc['E_src'] - acc['E_conv'] + acc['E_make']
    rhs = (acc['Emag_end'] + acc['U_end'] - acc['E_form'] + acc['E_Rext'] + acc['E_Rend'] + acc['E_brem']
           + acc['E_sync'] + acc['E_end'] - acc['E_alpha_dep'])
    acc['closure'] = (lhs - rhs) / np.maximum(acc['E_src'], 1e-30)
    return acc


def E_heat(acc):
    En = acc['E_fus'] * (P.E_NEUT / P.E_FUS)
    return (MBLK * En + acc['E_alpha_esc'] + acc['E_brem'] + acc['E_sync'] + acc['E_end'] + acc['E_Rend']
            + acc['U_end'])


def ledger(acc, r, charge=True):
    """Reviewer's (r2 trueclamp) ledger, kept for kill-criterion continuity:
    Q = (eta_th E_heat + r E_conv) / (E_drv/eta_ch + f_aux eta_th E_heat),
    E_drv = E_src + E_form + E_flow (+ E_make if the floor heater is charged)."""
    Eh = E_heat(acc)
    E_drv = acc['E_src'] + acc['E_form'] + acc['E_flow'] + (acc['E_make'] if charge else 0.0)
    return (ETA_TH * Eh + r * acc['E_conv']) / (E_drv / ETA_CH + F_AUX * ETA_TH * Eh)


def valid(acc):
    """Reviewer's validity cuts (trueclamp.valid)."""
    return ((acc['fail'] == 0) & (acc['a_min'] >= 10e-6) & (acc['n_max'] <= N_VALID)
            & (acc['g_vA_max'] <= 0.3) & (acc['burnup'] <= 0.5))


def one(**kw):
    """single-run parameter dict with r2 defaults (floor on, RJ sync, y = 1, adiabat formation)."""
    d = dict(I_pk=1.5e6, ell=0.75, tau=10e-6, T_pk=32.0, f_end=0.2, t_sw=2e-6, K=K_FUZE, sync_rj=True,
             clamp=True, yfac=1.0, form=1.0, vz_abs=np.nan, c_imp=0.0)
    d.update(kw)
    return {k: np.array([v]) for k, v in d.items()}


def stack(dicts):
    return {k: np.concatenate([d[k] for d in dicts]) for k in dicts[0]}
