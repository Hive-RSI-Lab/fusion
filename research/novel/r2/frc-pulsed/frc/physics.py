"""FRC equilibrium, confinement scaling, compression laws and collisional
physics used by the 0-D pulse model.

Sources (all opened, see README footnotes):
  Slough DOE final report DE-FG02-07ER54929, OSTI 1038663, eqs (1)-(10):
    radial pressure balance n0 k T = B_ext^2/2mu0, axial <beta> = 1 - x_s^2/2,
    particle-confinement scaling tau_N = 3.2e-15 eps^0.5 x_s^0.8 r_s^2.1 n^0.6,
    flux psi_p ~ pi x_s^3 r_c^2 B  (pi read from the context of eq. (11)).
  Spencer, Tuszewski & Linford 1983 adiabatic laws, as tabulated in
    Ma et al. arXiv 2209.08280 Table 1 (flux-profile index eps in (0,1)).
Collisional formulas (Spitzer equilibration, electron drag slowing down, Stix
ion/electron split, Rider-type relativistic bremsstrahlung) are textbook forms
used without re-opening a source; README lists them as assumptions (+-20%).
"""
import numpy as np
from scipy.optimize import brentq
from .constants import mu0, e, keV, me, amu, ION


def beta_avg(x_s):
    return 1.0 - 0.5*np.asarray(x_s)**2


def tau_N_slough(E, x_s, r_s, n_m):
    """Slough eq.(3); E = l_s/2r_s, r_s [m], n [m^-3] -> s."""
    return 3.2e-15*np.sqrt(E)*x_s**0.8*r_s**2.1*n_m**0.6


def psi_slough(x_s, r_c, B):
    """Slough eq.(9) with the factor pi: poloidal flux [Wb]."""
    return np.pi*x_s**3*r_c**2*B


def spencer_ratios(CR, eps=0.25, x_s1=0.8):
    """Spencer adiabatic ratios (state2/state1) at fixed flux, particles and
    entropy for wall-field ratio CR = B_w2/B_w1. Returns dict.
    B_w ~ x_s^-(3+eps); p ~ x_s^-2(3+eps); n ~ x_s^-6(3+eps)/5 <b>^-2(1-eps)/5;
    T ~ x_s^-4(3+eps)/5 <b>^2(1-eps)/5;  l ~ x_s^2(4+3eps)/5 <b>^-(3+2eps)/5."""
    xr = CR**(-1.0/(3+eps))
    x2 = x_s1*xr
    br = beta_avg(x2)/beta_avg(x_s1)
    a = 3+eps
    return dict(x_s=xr, B=CR, p=xr**(-2*a),
                n=xr**(-6*a/5)*br**(-2*(1-eps)/5),
                T=xr**(-4*a/5)*br**(2*(1-eps)/5),
                l=xr**(2*(4+3*eps)/5)*br**(-(3+2*eps)/5))


def rigid_rotor_g(beta):
    """1-D rigid-rotor profile n = n_m sech^2(K u), u = 2r^2/r_s^2-1 uniform in
    area. Choose K so <n>/n_m = tanh(K)/K equals <beta> (uniform T), return
    peaking g = <n^2>/<n>^2 = K (tanhK - tanh^3K/3) / tanh^2 K."""
    beta = float(np.clip(beta, 0.3, 0.999))
    K = brentq(lambda k: np.tanh(k)/k - beta, 1e-4, 50.0)
    t = np.tanh(K)
    return K*(t - t**3/3.0)/t**2


def mass(sp):
    return ION[sp][0]*amu


def P_brem(ne, Te_keV, Zeff):
    """W/m^3. 5.35e-37 ne^2 sqrt(Te) with Rider-type relativistic and e-e terms."""
    th = Te_keV/511.0
    return 5.35e-37*ne**2*np.sqrt(Te_keV)*(Zeff*(1+0.7936*th+1.874*th**2)
                                           + 3/np.sqrt(2)*th)


def P_ie(ne, nions, Ti_keV, Te_keV, lnL=17.0):
    """Power density electrons -> ions [W/m^3] (Spitzer, Wesson form):
    3 me ne k(Te-Ti) lnL sum(n_s Z_s^2/m_s) / (1.09e16 Te^1.5)."""
    s = sum(n*ION[sp][1]**2/mass(sp) for sp, n in nions.items())
    return 3*me*ne*(Te_keV-Ti_keV)*keV*lnL*s/(1.09e16*max(Te_keV, 1e-3)**1.5)


def tau_slow(A, Z, ne, Te_keV, lnL=17.0):
    """Fast-ion slowing-down time on electrons [s] (NRL, ne in m^-3)."""
    return 6.27e14*A*(Te_keV*1e3)**1.5/(Z**2*ne*lnL)


def E_crit_keV(A, Te_keV, ne, nions):
    s = sum(n*ION[sp][1]**2/(ne*ION[sp][0]) for sp, n in nions.items())
    return 14.8*A*Te_keV*s**(2/3)


def stix_fi(x):
    """Fraction of fast-ion energy given to ions, x = E0/Ec (Stix 1972)."""
    x = max(x, 1e-6)
    sx = np.sqrt(x)
    return (1/x)*((1/3)*np.log((1 - sx + x)/(1 + sx)**2)
                  + (2/np.sqrt(3))*(np.arctan((2*sx - 1)/np.sqrt(3)) + np.pi/6))


def larmor(E_MeV, A, Z, B):
    m = A*amu
    p = np.sqrt(2*m*E_MeV*1e6*e)
    return p/(Z*e*B)


def merge_Tt_keV(v_each, A=2.0141, eta_merge=0.6, T_pre_keV=0.0):
    """Total temperature (Ti+Te) after merging two FRCs each moving at v_each.
    Kinetic energy per ion (1/2) m v^2, fraction eta_merge to thermal
    (C-2: >60%, Binderbauer PRL 105 045003). (3/2) N k Tt = eta E_k."""
    Ek = 0.5*A*amu*v_each**2
    return T_pre_keV + eta_merge*Ek*(2/3)/keV


def v_for_Tt(Tt_keV, A=2.0141, eta_merge=0.6):
    return np.sqrt(Tt_keV*keV*1.5/(eta_merge*0.5*A*amu))


# --- Tilt limit under compression, Ma et al. 2025 (arXiv 2506.20443) -------
# NIMROD: heating stops (tilt) at CR > 1.6, < 3, ~3.6 for ramp 0.03, 0.12,
# 0.24 B_w0/us without rotation; with double-peaked rotation (M_A ~ 0.52) at
# 0.24 B_w0/us compression proceeds to CR ~ 5.3. Experiments (FRX-C/LSM)
# reached CR ~ 6-7. The ramp is transferred to other machines in units of
# B_w0 per Alfven time t_A = r_w/V_A, taking t_A of the Ma et al. 2022 set-up
# (r_w = 0.3 m, B_w = 0.4 T, n0 = 1e21, ion species assumed deuterium).
MA_RAMP = np.array([0.03, 0.12, 0.24])     # B_w0/us
MA_CR = np.array([1.6, 3.0, 3.6])
MA_CR_ROT = 5.3


def tA_ma2022(A=2.0141):
    vA = 0.4/np.sqrt(mu0*1e21*A*amu)
    return 0.3/vA


A_H, A_D = 1.00784, 2.0141


def tilt_CR_limit(ramp_per_tA, rotation=False, A_ref=A_D):
    """Max CR before tilt ends heating. ramp in B_w0 per t_A (linear ramp).
    A_ref: ion mass behind t_A of the Ma 2022/2025 set-up. The papers do not
    state the species; deuterium is assumed (t_A 1.54 us), hydrogen gives
    1.09 us and is run as a check."""
    r_us = ramp_per_tA/(tA_ma2022(A_ref)*1e6)     # equivalent Ma ramp B_w0/us
    cr = float(np.interp(r_us, MA_RAMP, MA_CR))   # flat beyond the last point
    if rotation:
        cr *= MA_CR_ROT/MA_CR[-1]
    return cr
