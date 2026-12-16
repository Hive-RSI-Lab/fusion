"""Hybrid F: plasma-jet-driven cylindrical liner imploding onto a mirror-confined, pre-magnetised central-cell target.

Parent losses attacked
  PJMIF (r2): the unmagnetised target loses heat by conduction to the cold liner, so the gain needed (G ~ 10 at
  eta_gun 0.24) sits only at the optimistic LH17 point.  Mirror (r2): steady confinement is too short at affordable
  plug power.  Hybrid: the mirror supplies a magnetised target (conduction cut by (omega tau)^2, alphas held by field),
  the liner supplies the short, dense burn the mirror cannot reach.
Inherited losses (kept in the model): axial end loss through the mirror throats (mirror ratio collapses as the
  compressed field B0 (a0/a)^2 approaches the fixed throat field), conduction to the liner, bremsstrahlung,
  incomplete alpha capture (Larmor radius vs radius, loss cone, slowing time vs dwell time), gun wall-plug.

Model: 0-D cylindrical thin shell (per metre of column), single temperature T (Ti = Te), DT 50:50.
  m' a'' = 2 pi a (p + B^2 / 2 mu0),   B = B0 (a0/a)^2 (flux frozen),   p = 2 n T
  dU'/dt = -p dV'/dt + f_dep P_alpha' - P_brem' - U'/tau_cond - (5/3) U'/tau_end,   dN'/dt = -N'/tau_end
  tau_end = R_eff l / (2 v_ti),  R_eff = max(1, B_throat / B(t))   (gas-dynamic outflow, the best case for a mirror)
Limits (plain): thin shell = upper bound on liner/target coupling (no liner thickness, no Rayleigh-Taylor, no mix);
  0-D profiles; no axial compression; no electron-ion lag.  eta_c (coupling) scales the liner kinetic energy that does
  work.  A real liner (r3/pjmif: spreads to ~15 cm thick) does worse, so the model can only promote too easily.
"""
import os
import sys
import json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import common as C          # noqa: E402
import ledger as L          # noqa: E402
from fus import sigv, keV, MeV, mu0   # noqa: E402

e = 1.602176634e-19
amu = 1.66053907e-27
m_i = 2.5 * amu
m_e = 9.1093837e-31
E_FUS, E_ALPHA = 17.59 * MeV, 3.52 * MeV
RHO_ALPHA_B = 0.2695        # alpha Larmor radius x B  [T m], 3.5 MeV, from p = sqrt(2 m E)
V_ALPHA = 1.30e7            # m/s, 3.5 MeV alpha
R_ALPHA_AREAL = 3.0         # kg/m^2 (0.3 g/cm^2) alpha range in DT near 10 keV [X] Atzeni & Meyer-ter-Vehn 2004
LN_LAMBDA = 15.0
R_CH = 3.0                  # m, chamber / blanket first-wall radius (guns at this radius)   [N] assumption
L_END = 5.0                 # m, each mirror end cell (throat coil + end tank) [N]
NW_MAX = 3.0                # MW/m^2 neutron wall load cap at R_CH
F_GRID = np.exp(np.linspace(np.log(0.01), np.log(10.0), 41))   # Hz
MAX_STEPS = 6000
CFL = 0.01

ETA_C_CAL = 0.439   # [N] coupling that reproduces LH17 case 2b (no alpha) G 0.577; see bench_lh17
ETA_C_CLIFF = 0.34  # [N] last coupling below the model's ignition cliff on LH17 case 2a (G 0.84 at 0.34, 32.7 at 0.35)
NOM = dict(eta_gun=0.5, eta_c=ETA_C_CAL, eta_form=0.5, M_n=1.59, eta_h=L.ETA_H_NOM, cryo=1.0, bohm=False, ends=True)
ADV = dict(eta_gun=0.24, eta_c=ETA_C_CLIFF, eta_form=0.5, M_n=1.2, eta_h=L.ETA_H_ADV, cryo=L.CRYO_ADV, bohm=True, ends=True)

SPEC = [('a0', 0.03, 1.0, 'log'), ('ell', 0.5, 30.0, 'log'), ('n0', 1e19, 3e26, 'log'), ('T0', 0.1, 5.0, 'log'),
        ('B0', 0.05, 12.0, 'log'), ('Rm0', 1.5, 20.0, 'log'), ('vL', 2e4, 1.5e5, 'log'), ('mL', 1e-4, 3.0, 'log')]


def sv(T):
    return np.where(T > 0.2, sigv(np.clip(T, 0.2, 100.0)), 0.0)


def chi(n, T, B, bohm):
    """Cross-field heat diffusivity m^2/s: Braginskii ions + electrons with (omega tau)^2 interpolation; Bohm floor if asked."""
    TeV = T * 1e3
    ncc = n * 1e-6
    tau_e = 3.44e5 * TeV ** 1.5 / (ncc * LN_LAMBDA)
    tau_i = 2.09e7 * TeV ** 1.5 / (ncc * LN_LAMBDA) * np.sqrt(2.5)
    vi2, ve2 = T * keV / m_i, T * keV / m_e
    xi, xe = e * B / m_i * tau_i, e * B / m_e * tau_e
    chi_c = 3.9 * vi2 * tau_i / (1 + 1.95 * xi ** 2) + 3.16 * ve2 * tau_e / (1 + 0.68 * xe ** 2)
    if bohm:
        chi_c = np.maximum(chi_c, T * keV / (16 * e * np.maximum(B, 1e-6)))
    return chi_c


def f_alpha(n, T, a, B, ell, Reff, cs):
    """Share of alpha power deposited in the fuel while it burns [N]."""
    b = a * B / RHO_ALPHA_B
    fB = b ** 2 / (4 + b ** 2)
    x = n * m_i * a / R_ALPHA_AREAL
    frho = x / (1 + x)
    tau_s = 0.37 * np.maximum(T / 10.0, 0.05) ** 1.5 / (n / 1e20)        # alpha slowing on electrons, lnL 17 [X] NRL
    trap = np.sqrt(np.clip(1 - 1 / Reff, 0, 1))
    fax = trap + (1 - trap) * np.minimum(1.0, ell / (V_ALPHA * tau_s))
    t_dw = a / np.maximum(cs, 1.0)                                       # hydrodynamic dwell time
    ftime = 1 / (1 + tau_s / t_dw)
    return (1 - (1 - fB * fax) * (1 - frho)) * ftime


def implode(x, ph, Bscale=1.0):
    """Integrate the thin-shell implosion. Returns per-metre and per-pulse energies (J)."""
    a0, ell, n0, T0 = (np.asarray(x[k], float) for k in ('a0', 'ell', 'n0', 'T0'))
    B0 = np.asarray(x['B0'], float) * Bscale
    Bth = np.asarray(x['B0'], float) * np.asarray(x['Rm0'], float) * Bscale
    vL, mL = np.asarray(x['vL'], float), np.asarray(x['mL'], float)
    a = a0.copy()
    v = -vL * np.sqrt(ph['eta_c'])
    Np = n0 * np.pi * a0 ** 2
    U = 3 * Np * T0 * keV
    Y = np.zeros_like(a)
    Ebr = np.zeros_like(a)
    Eend = np.zeros_like(a)
    amin = a.copy()
    Tmax = T0.copy()
    act = np.ones(a.shape, bool)
    t = np.zeros_like(a)
    for _ in range(MAX_STEPS):
        if not act.any():
            break
        A2 = np.pi * a ** 2
        n = Np / A2
        T = np.maximum(U / (3 * Np * keV), 1e-3)
        B = B0 * (a0 / a) ** 2
        p = 2 * n * T * keV
        vti = np.sqrt(2 * T * keV / m_i)
        cs = np.sqrt(10 / 3 * T * keV / m_i)
        Reff = np.maximum(1.0, np.where(B > 0, Bth / np.maximum(B, 1e-9), 1.0))
        tau_end = np.where(ph['ends'], Reff * ell / (2 * vti), 1e30)
        tau_c = a ** 2 / (4 * chi(n, T, B, ph['bohm']))
        Pfus = n ** 2 / 4 * sv(T) * E_FUS * A2
        Pal = 0.2 * Pfus * f_alpha(n, T, a, B, ell, Reff, cs)
        Pbr = 5.35e-37 * n ** 2 * np.sqrt(T) * A2
        Pend = 5 / 3 * U / tau_end
        S = Pal - Pbr - U / tau_c - Pend
        acc = 2 * np.pi * a * (p + B ** 2 / (2 * mu0)) / mL
        dV = 2 * np.pi * a * v
        rate = np.abs(S - p * dV) / np.maximum(U, 1e-30)
        dt = CFL * np.minimum.reduce([a / (np.abs(v) + 1e2), 1 / np.maximum(rate, 1e-30), tau_end, np.sqrt(a / np.maximum(acc, 1e-30))])
        dt = np.where(act, dt, 0.0)
        Y += Pfus * dt
        Ebr += Pbr * dt
        Eend += Pend * dt
        U = np.maximum(U + (S - p * dV) * dt, 1e-30)
        Np = Np * np.exp(-dt / tau_end)
        v = v + acc * dt
        a = np.maximum(a + v * dt, 1e-5)
        t += dt
        amin = np.minimum(amin, a)
        Tmax = np.maximum(Tmax, U / (3 * Np * keV))
        done = ((v > 0) & (a > 2 * amin)) | (U / (3 * Np * keV) < 0.05) | (a <= 1.1e-5)
        act &= ~done
    ok = ~act
    EL = 0.5 * mL * vL ** 2 * ell                   # liner kinetic energy at the target edge, per pulse
    Et0 = 3 * n0 * np.pi * a0 ** 2 * ell * T0 * keV  # target thermal energy
    return dict(E_fus=Y * ell, E_L=EL, E_t0=Et0, E_br=Ebr * ell, E_end=Eend * ell, CR=a0 / amin, Tmax=Tmax,
                G=Y * ell / EL, ok=ok, t_imp=t, Bmax=B0 * (a0 / amin) ** 2)


def implode_sph(E0, uL, rhoT, T0, RT, B0, a_end, bohm=False, alpha=True):
    """Spherical thin-shell version of implode() with the same closures (chi, f_alpha, brems, a^2/(4 chi)), for the
    benchmark against the LH17 1-D PJMIF model (Langendorf & Hsu 2017, Table II, case 2). Liner mass from E0 = M u^2/2.
    End loss through field-line holes of area a_end x 4 pi a^2 (LH17 A_end/A0): N rate = 3 vbar a_end /(4 a)."""
    E0, uL, rhoT, T0, RT, B0, a_end = (np.atleast_1d(np.asarray(z, float)) for z in (E0, uL, rhoT, T0, RT, B0, a_end))
    M = 2 * E0 / uL ** 2
    a = RT.copy(); v = -uL.copy()
    n0 = rhoT / m_i
    Np = n0 * 4 / 3 * np.pi * RT ** 3
    U = 3 * Np * T0 * keV
    Y = np.zeros_like(a); amin = a.copy(); Tmax = T0.copy()
    act = np.ones(a.shape, bool)
    for _ in range(20 * MAX_STEPS):
        if not act.any():
            break
        V = 4 / 3 * np.pi * a ** 3
        n = Np / V
        T = np.maximum(U / (3 * Np * keV), 1e-3)
        B = B0 * (RT / a) ** 2
        p = 2 * n * T * keV
        vbar = np.sqrt(8 * T * keV / (np.pi * m_i))
        cs = np.sqrt(10 / 3 * T * keV / m_i)
        r_end = 3 * vbar * a_end / (4 * a)
        tau_c = a ** 2 / (4 * chi(n, T, B, bohm))
        Pfus = n ** 2 / 4 * sv(T) * E_FUS * V
        fa = f_alpha(n, T, a, B, 1e9, np.full_like(a, 1e9), cs) if alpha else 0.0
        Pal = 0.2 * Pfus * fa
        Pbr = 5.35e-37 * n ** 2 * np.sqrt(T) * V
        S = Pal - Pbr - U / tau_c - 5 / 3 * U * r_end
        dV = 4 * np.pi * a ** 2 * v
        acc = 4 * np.pi * a ** 2 * (p + B ** 2 / (2 * mu0)) / M
        rate = np.abs(S - p * dV) / np.maximum(U, 1e-30)
        dt = CFL * np.minimum.reduce([a / (np.abs(v) + 1e2), 1 / np.maximum(rate, 1e-30), 1 / np.maximum(r_end, 1e-30),
                                      np.sqrt(a / np.maximum(acc, 1e-30))])
        dt = np.where(act, dt, 0.0)
        Y += Pfus * dt
        U = np.maximum(U + (S - p * dV) * dt, 1e-30)
        Np = Np * np.exp(-r_end * dt)
        v = v + acc * dt
        a = np.maximum(a + v * dt, 1e-6)
        amin = np.minimum(amin, a)
        Tmax = np.maximum(Tmax, U / (3 * Np * keV))
        act &= ~(((v > 0) & (a > 2 * amin)) | (U / (3 * Np * keV) < 0.05))
    return dict(G=Y / E0, CR=RT / amin, Tmax=Tmax)


LH17 = dict(   # Langendorf & Hsu, PoP 24 032704 (2017), Tables I-II, case 2: E0 27.7 MJ, u 55 km/s, rho_T 6e-5 g/cc,
    # T 100 eV, R_T 3.5 cm, B 10.8 T (beta 10), Xe liner 1 cm.  [M]-class? no: [X] (their 1-D model, HELIOS-checked)
    case2a=dict(kw=dict(), A_end=0.005, ref=dict(G=22.0, CR=12.5, Ti=20.8)),
    case2b_no_alpha=dict(kw=dict(alpha=False), A_end=0.005, ref=dict(G=0.577, CR=28.0, Ti=3.99)),
    case2c_bohm=dict(kw=dict(bohm=True), A_end=0.005, ref=dict(G=0.84, CR=23.7, Ti=3.94)),
    case2d_ends_x2=dict(kw=dict(), A_end=0.010, ref=dict(G=2.41, CR=14.5, Ti=4.98)))


def _sph(ec, c):
    E0, u = 27.7e6, 5.5e4
    M = 2 * E0 / u ** 2
    ue = u * np.sqrt(ec)
    r = implode_sph(0.5 * M * ue ** 2, ue, 6e-2, 0.1, 0.035, 10.8, c['A_end'], **c['kw'])
    return dict(G=float(r['G'][0] * ec), CR=float(r['CR'][0]), T_keV=float(r['Tmax'][0]))   # G per liner KE E0


def bench_lh17():
    """LH17 (Langendorf & Hsu 2017, arXiv 1612.07368) Table II/III spherical cases, thin-shell model at full coupling
    (eta_c 1) and at the calibrated coupling eta_c = ETA_C_CAL (fitted to case 2b, no alpha heating)."""
    out = {}
    for k, c in LH17.items():
        out[k] = dict(model_eta_c_1=_sph(1.0, c), model_eta_c_cal=_sph(ETA_C_CAL, c),
                      model_eta_c_cliff=_sph(ETA_C_CLIFF, c), LH17=c['ref'])
    out['eta_c_scan_case2a'] = {f'{ec:.2f}': _sph(ec, LH17['case2a'])['G'] for ec in np.arange(0.30, 0.46, 0.01)}
    return out


def pulse(r, ph):
    E_n = L.F_N * r['E_fus']
    E_th = ph['M_n'] * E_n + (r['E_fus'] - E_n) + r['E_L'] + r['E_t0']    # every joule ends on the wall
    E_drv = r['E_L'] / ph['eta_gun']
    E_heat = r['E_t0'] / (ph['eta_h'] * ph['eta_form'])
    return dict(E_fus=r['E_fus'] / 1e6, E_n=E_n / 1e6, E_th=E_th / 1e6, E_drv=E_drv / 1e6, E_heat=E_heat / 1e6)


def plant(en, f, ph, footprint, size, held=None):
    P_fus, P_th = f * en['E_fus'], f * en['E_th']
    if held is None:
        held = L.house(P_fus, P_th, footprint, size=size, sc=True)
    else:
        held = dict(held, cryo=held['cryo'] * ph['cryo'])
    gross = L.A['eta_th'] * (P_th + L.A['f_pump_heat'] * held['pump'])
    recirc = f * (en['E_drv'] + en['E_heat']) + sum(held.values())
    return dict(P_fus=P_fus, gross=gross, recirc=recirc, net=gross - recirc, Q=gross / recirc), held


def make(nom, adv, mode, Bscale=1.0, wallcap=True):
    def fn(x):
        rn, ra = implode(x, nom, Bscale), implode(x, adv, Bscale)
        en, ea = pulse(rn, nom), pulse(ra, adv)
        beta0 = 2 * x['n0'] * x['T0'] * keV / np.maximum((x['B0'] * Bscale) ** 2 / (2 * mu0), 1e-30)
        ok = rn['ok'] & ra['ok'] & ((beta0 <= 1.0) | (Bscale == 0)) & (x['B0'] * x['Rm0'] <= 25.0)
        fp = L.footprint_linear(x['ell'] + 2 * L_END, R_CH + 1.0)
        size = L.cold_solenoid(R_CH + 0.5, x['ell'] + 2 * L_END) / L.COLD_REF
        F = F_GRID[None, :]
        e2n = {k: v[:, None] for k, v in en.items()}
        e2a = {k: v[:, None] for k, v in ea.items()}
        bn, held = plant(e2n, F, nom, fp[:, None], size[:, None])
        ba, _ = plant(e2a, F, adv, fp[:, None], size[:, None], held)
        nw = F * e2n['E_n'] / (2 * np.pi * R_CH * x['ell'][:, None])
        okf = ok[:, None] & (bn['P_fus'] <= 5000) & ((nw <= NW_MAX) | (not wallcap))
        o = np.minimum(bn['Q'] / 3, ba['Q']) if mode == 'robust' else bn['Q']
        o = np.where(okf, o, -np.inf)
        j = np.argmax(o, axis=1)
        i = np.arange(len(j))
        g = lambda d, k: d[k][i, j]
        aux = dict(Qn=g(bn, 'Q'), netn=g(bn, 'net'), Qa=g(ba, 'Q'), neta=g(ba, 'net'), Pf=g(bn, 'P_fus'), f_Hz=F_GRID[j],
                   nw=nw[i, j], house=sum(np.broadcast_to(v, o.shape)[i, j] for v in held.values()),
                   G_nom=rn['G'], G_adv=ra['G'], CR_nom=rn['CR'], Tmax_nom=rn['Tmax'], Bmax_nom=rn['Bmax'],
                   E_L_MJ=rn['E_L'] / 1e6, E_fus_MJ=rn['E_fus'] / 1e6, E_end_MJ=rn['E_end'] / 1e6, E_br_MJ=rn['E_br'] / 1e6,
                   E_t0_MJ=rn['E_t0'] / 1e6, beta0=beta0)
        return o[i, j], aux
    return fn


def bench():
    """(1) Bosch-Hale <sigma v>(10 keV) = 1.136e-22 m^3/s [Bosch & Hale 1992, Table VIII].
    (2) ideal ignition temperature, P_alpha = P_brem, 4.3 keV [Atzeni & Meyer-ter-Vehn 2004, sec. 2.3; Z=1].
    (3) adiabatic, lossless, unburnt implosion: stagnation radius from energy conservation
        1/2 m' v^2 = U0' ((a0/a)^{4/3} - 1) + E_B0' ((a0/a)^2 - 1) (cylindrical, gamma 5/3, frozen flux) vs the ODE."""
    out = {}
    out['sigv10'] = dict(model=float(sv(np.array(10.0))), ref=1.136e-22)
    out['sigv10']['rel_err'] = out['sigv10']['model'] / 1.136e-22 - 1
    T = np.linspace(2, 8, 60001)
    d = 0.2 * 0.25 * sv(T) * E_FUS - 5.35e-37 * np.sqrt(T)
    Tig = float(T[np.argmin(np.abs(d))])
    out['ideal_ignition_keV'] = dict(model=Tig, ref=4.3, rel_err=Tig / 4.3 - 1)
    # adiabatic check: switch off burn, losses
    x = dict(a0=np.array([0.1, 0.3]), ell=np.array([1.0, 1.0]), n0=np.array([1e22, 1e23]), T0=np.array([0.2, 0.3]),
             B0=np.array([2.0, 5.0]), Rm0=np.array([1.5, 1.5]), vL=np.array([5e4, 1e5]), mL=np.array([1e-3, 1e-2]))
    ph = dict(NOM, ends=False, bohm=False)
    keep_chi = globals()['chi']
    globals()['chi'] = lambda n, T, B, bohm: np.full_like(n, 1e-12)
    keep_sv = globals()['sv']
    globals()['sv'] = lambda T: np.zeros_like(T)
    r = implode(x, ph)
    globals()['chi'], globals()['sv'] = keep_chi, keep_sv
    from scipy.optimize import brentq
    U0 = 3 * x['n0'] * np.pi * x['a0'] ** 2 * x['T0'] * keV
    EB0 = x['B0'] ** 2 / (2 * mu0) * np.pi * x['a0'] ** 2
    EK = 0.5 * x['mL'] * x['vL'] ** 2
    CRa = [brentq(lambda c: U0[k] * (c ** (4 / 3) - 1) + EB0[k] * (c ** 2 - 1) - EK[k], 1.0001, 1e5) for k in range(2)]
    out['adiabatic_CR'] = dict(model=[float(c) for c in r['CR']], analytic=CRa,
                               rel_err=[float(r['CR'][k] / CRa[k] - 1) for k in range(2)])
    # brems loss check against the NRL formulary coefficient (1.69e-32 W cm^3 eV^-1/2)
    out['brem_coeff'] = dict(model=5.35e-37, ref=1.69e-32 * 1e-6 * np.sqrt(1e3), rel_err=5.35e-37 / (1.69e-32 * 1e-6 * np.sqrt(1e3)) - 1)
    out['LH17_spherical'] = bench_lh17()
    return out


CASES = {
    'F_robust': dict(mode='robust'),
    'F_nominal': dict(mode='nominal'),
    'parent_noB_robust': dict(mode='robust', Bscale=0.0),        # same liner, unmagnetised target = PJMIF-like parent
    'parent_noB_nominal': dict(mode='nominal', Bscale=0.0),
    'F_closed_ends_nominal': dict(mode='nominal', ends=False),   # idealised: no axial loss (upper bound)
    'F_robust_no_wallcap': dict(mode='robust', wallcap=False),
}


def run_case(k, n_lhs=2000, gens=15):
    c = CASES[k]
    nom, adv = dict(NOM), dict(ADV)
    if c.get('ends') is False:
        nom['ends'] = adv['ends'] = False
    SP = C.Space(SPEC)
    f = make(nom, adv, c['mode'], c.get('Bscale', 1.0), c.get('wallcap', True))
    r = C.search(f, SP, n_lhs=n_lhs, top=8, gens=gens, lam=40, polish=False, batch=500)
    rho = C.spearman(SP, r['U'], r['O'])
    out = dict(case=k, spec=c, best_x=r['best_x'], best_obj=r['best_obj'], best=r['best_aux'], n_eval=r['n_eval'],
               n_feasible=r['n_feasible'], n_feasible_lhs=r['n_feasible_lhs'], spearman=rho)
    os.makedirs(os.path.join(C.RES, 'hyb_F_parts'), exist_ok=True)
    C.dump(os.path.join('hyb_F_parts', k + '.json'), out)
    b = r['best_aux']
    print(k, 'obj %.3f Qn %.3f (%+.0f) Qa %.3f (%+.0f) G %.2f/%.2f Pf %.0f f %.2f Hz x %s'
          % (r['best_obj'], b['Qn'], b['netn'], b['Qa'], b['neta'], b['G_nom'], b['G_adv'], b['Pf'], b['f_Hz'],
             {kk: round(v, 4) for kk, v in r['best_x'].items()}), 'evals', r['n_eval'], 'feasible', r['n_feasible'], flush=True)


def merge():
    d = os.path.join(C.RES, 'hyb_F_parts')
    parts = {}
    for k in CASES:
        p = os.path.join(d, k + '.json')
        if os.path.exists(p):
            parts[k] = json.load(open(p))
    C.dump('hyb_F.json', dict(benchmark=bench(), corners=dict(nom=NOM, adv=ADV), cases=parts,
                              n_eval_total=sum(v['n_eval'] for v in parts.values())))
    print('merged', list(parts))


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'bench'
    if arg == 'bench':
        print(json.dumps(bench(), indent=1, default=float))
    elif arg == 'merge':
        merge()
    elif arg == 'all':
        for k in CASES:
            run_case(k)
        merge()
    elif arg == 'smoke':
        SP = C.Space(SPEC)
        U = np.random.default_rng(0).random((300, SP.d))
        o, aux = make(NOM, ADV, 'nominal')(SP.dict(SP.x(U)))
        m = np.isfinite(o)
        print('feasible', m.sum(), 'best Qn', np.nanmax(np.where(m, o, np.nan)), 'G max', np.nanmax(aux['G_nom']))
    else:
        run_case(arg)
