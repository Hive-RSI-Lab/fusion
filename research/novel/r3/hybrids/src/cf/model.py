"""Hybrid A (alpha-channelled centrifugal mirror) and hybrid B (rotating end cells on a tandem central cell).

Operating points come from MCTrans++ (Bosch-Hale reactivity, fuel dilution; patched so that a fraction of the confined
alpha power is withheld from electron heating).  Energy accounting for A, per unit length (MCTrans is linear in L):
  eps        = fraction of ALL born alpha power turned into E x B potential energy (Fetterman & Fisch definition)
  heat kept  = (1 - f_prompt - eps) P_alpha                      -> inside MCTrans (Te, Ti, Mach re-solved)
  P_need     = P_visc + x max(P_par, Gamma m u_e^2) + P_cx       -> rotation drive, exhaust at the throat radius x = 1/R_m
  P_electrode= max(0, P_need - eps P_alpha)                      -> electrode supply at 0.9
  P_wave     = w_loss eps P_alpha                                -> RF made good at heating wall-plug
Left out, all favourable to the concept: insulator neutron leakage, critical-ionisation-velocity power, wall load on end plates."""
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import mct            # noqa: E402
import ledger as L    # noqa: E402

M_I = 2.5 * 1.66053907e-27
KEV = 1.602176634e-16
ETA_EL = 0.9
IMP = dict(O3=(3.0, (8 - 3) / 7), Ar3=(3.0, (18 - 3) / 17), O2=(2.0, 6 / 7), O15=(1.5, 6.5 / 7))
REF_L = 20.0


def point(V, Bt, Rm, s, w, gap, aux, eps, imp, pickup=0, par_fudge=None, perp_fudge=None):
    """V volts, Bt throat T, s density scale (n20 = 0.6 s (B/3)^2), aux MW per 20 m at s=1,B=3. Returns W per 20 m."""
    Bm = Bt / Rm
    n20 = 0.6 * s * (Bm / 3.0) ** 2
    zeff, f = IMP[imp]
    fp = 1 - math.sqrt(1 - 1 / Rm)
    eps = min(eps, 1 - fp)
    auxP = aux * (n20 / 0.6) ** 2
    env = {'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': f, 'MCT_ALPHA_CHANNEL': eps / (1 - fp)}
    if pickup:
        env['MCT_PICKUP_HEATING'] = 1
    r, _ = mct.run(mct.config(V, Bm, Bt, n20, w, gap=gap, length=REF_L, zeff=zeff, aux=auxP,
                              par_fudge=par_fudge, perp_fudge=perp_fudge), env, 'hyb', 'a')
    need = ('P_drive_visc', 'P_drive_par_code', 'P_drive_cx', 'P_alpha_fus', 'P_neutron', 'beta_pct', 'rho_star', 'MachA')
    if not r['_ok'] or any(k not in r for k in need) or r['Te_keV'] < 5:
        return None
    Rmid = gap + w / 2
    ue = r['u_ms'] * r['R_exhaust'] / Rmid
    Ppar = max(r['P_drive_par_code'], r['fuel_rate'] * M_I * ue ** 2)
    r.update(Rmid=Rmid, Bm=Bm, n20=n20, P_need=r['P_drive_visc'] + Ppar / Rm + r['P_drive_cx'], P_par_x=Ppar / Rm,
             P_aux=auxP * 1e6, P_fus=r['P_alpha_fus'] + r['P_neutron'], eps=eps,
             valid=(r['rho_star'] <= 0.2 and r['beta_pct'] <= 60 and r['MachA'] <= 2))
    return r


def plant(r, Lm, gap, w, held=None, M_n=1.2, w_loss=0.05, eta_h=0.5, eta_th=0.40):
    """Plant balance for one state at column length Lm."""
    k = Lm / REF_L * 1e-6
    Pa, Pf = r['P_alpha_fus'] * k, r['P_fus'] * k
    Pch = min(r['eps'] * Pa, r['P_need'] * k)
    Pel = r['P_need'] * k - Pch
    Pw = w_loss * Pch
    Paux = r['P_aux'] * k + Pw
    r_coil = gap + w + 1.25
    if held is None:
        Pth = float(L.thermal(Pf, Paux, M_n, Pel))
        foot = L.footprint_linear(Lm + 10.0, r_coil)                       # 5 m expander/insulator per end [A]
        size = L.cold_solenoid(r_coil, Lm + 4.0) / L.COLD_REF
        held = {a: float(b) for a, b in L.house(Pf, Pth, foot, size).items()}
    b = L.balance(Pf, Paux, eta_h, held, M_n=M_n, eta_th=eta_th, P_drv_elec=Pel / ETA_EL, P_extra_th=Pel)
    Qp = Pf / max(Pel + Paux, 1e-9)
    nw = r['P_neutron'] * k / (2 * math.pi * (gap + w + 0.3) * Lm)
    return dict(Q=float(b['Q_eng']), net=float(b['P_net']), Qp=Qp, P_fus=Pf, Pel=Pel, Pch=Pch, Paux=Paux, nw=nw,
                house=sum(held.values()), recirc=float(b['P_recirc'])), held


NOM = dict(imp='O15', eps_cap=0.39, M_n=1.2, eta_h=L.ETA_H_NOM)
ADV = dict(imp='O3', eps_cap=0.20, M_n=1.2, eta_h=L.ETA_H_ADV)   # + cryo x2 via L.adverse_held


def evaluate(x, nom=NOM, adv=ADV, want=False):
    """x = dict(V,Bt,Rm,s,w,gap,aux,eps,L). Returns (score, nominal dict, adverse dict)."""
    def st(sc):
        return point(x['V'], x['Bt'], x['Rm'], x['s'], x['w'], x['gap'], x['aux'], min(x['eps'], sc['eps_cap']), sc['imp'],
                     sc.get('pickup', 0), sc.get('par_fudge'), sc.get('perp_fudge'))
    r = st(nom)
    if r is None or not r['valid']:
        return -np.inf, None, None, None, None
    pn, held = plant(r, x['L'], x['gap'], x['w'], None, nom['M_n'], eta_h=nom['eta_h'])
    if pn['nw'] > 3.0 or pn['P_fus'] > 5000:
        return -np.inf, None, None, None, None
    ra = st(adv) if adv is not None else None
    pa = plant(ra, x['L'], x['gap'], x['w'], L.adverse_held(held), adv['M_n'], eta_h=adv['eta_h'])[0] if (ra is not None) else dict(Q=0.0, net=float('nan'), Qp=0.0)
    return min(pn['Q'] / 3, pa['Q']) if adv is not None else pn['Q'], pn, pa, r, ra


def rotating_endcell(r, F, Lc, Le):
    """Hybrid B: end cells in the MCTrans state r (field B_e, length Le total) joined to a central cell at field F B_e.
    Isorotation: Omega is a flux function, so u^2 ~ 1/B, plasma radius and width ~ B^-1/2; along a collisional line
    n_c/n_e = exp[-(W_e/(Ti+Te)) (1 - 1/F)], W_e = m u_e^2/2.  Volume per length ~ 1/F.
    Viscous heat density ~ n^2 T^-1/2 (u/w)^2 / B^2 with u/w flux-invariant.  Temperatures equal along the line."""
    k = 1e-6 / REF_L
    W = 0.5 * M_I * r['u_ms'] ** 2 / KEV
    g = math.exp(-2 * W / (r['Ti_keV'] + r['Te_keV']) * (1 - 1 / F))
    fus = r['P_fus'] * k * (Le + Lc * g / F)
    visc = r['P_drive_visc'] * k * (Le + Lc * g / F ** 3)
    par = (r['P_par_x']) * k * (Le + Lc * math.sqrt(g) / F)         # loss ~ particles on the line (kindest case: same tau)
    cx = r['P_drive_cx'] * k * Le
    aux = r['P_aux'] * k * (Le + Lc * g / F)
    return dict(P_fus=fus, P_drive=visc + par + cx, P_aux=aux, n_ratio=math.sqrt(g), W_over_T=W / (r['Ti_keV'] + r['Te_keV']))
