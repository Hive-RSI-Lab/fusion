"""1.5-D whole-pulse transport and current diffusion for the inductive ARC (W4 deep simulation).

numpy only, 100 radial cells, implicit (backward Euler) in time. Runs the whole pulse: current
ramp-up, L-H transition, burn access and flat-top until the solenoid flux budget is used up.

Equations (rho = r/a, elliptical flux surfaces of areal elongation kappa, large aspect ratio):
  poloidal flux   d psi/dt = eta S_I/(kappa^2 a^2 mu0) (1/rho) d/drho(rho dpsi/drho) - 2 pi R0 eta j_ni
                  I(rho) = S_I rho psi' / (kappa mu0 R0), S_I = (1+kappa^2)/2 (Ampere, elliptic surfaces)
                  q = 2 pi B0 kappa a^2 rho / psi' * f_q(rho), f_q = 1 + (S_q/S_I - 1) rho^2, S_q = ITER q95
                  shape factor (ITER Physics Basis, NF 39 (1999) 2175, Uckan form) [interpolation invented]
                  edge BC psi'(1) = kappa mu0 R0 Ip(t) / S_I
  energy          1.5 d(n_tot T)/dt = (1/V') d/drho(V' G n_tot chi dT/drho) + Q_ohm + Q_alpha + Q_aux
                                       - Q_brems - Q_sync,   G = <|grad rho|^2> = (1+kappa^2)/(2 kappa^2 a^2)
                  T_e = T_i [invented simplification: equilibration time ~0.3 s at 1e20, 15 keV]
  resistivity     Spitzer x Sauter neoclassical correction with collisionality,
                  Sauter, Angioni, Lin-Liu, Phys. Plasmas 6 (1999) 2834, Eqs. 13a-b, 18a-c
  bootstrap       Sauter 1999 Eqs. 12, 14-17 (L31, L32, L34, alpha), assembled as TORAX
                  (_src/neoclassical/bootstrap_current/base.py), coefficients checked line by line
                  against the installed TORAX sauter.py
  confinement     chi = chi0 + 0.02 + chi_stiff max(0, R/L_T - R/L_Tc) inside the pedestal (critical-gradient
                  form of Garbet et al. PPCF 46 (2004) 1351, chi_stiff 5 m2/s, R/L_Tc 6 [extrapolated]);
                  chi0 is chosen every step so the stored energy obeys dW/dt = P_net - W/tau with
                  tau = H98 x IPB98(y,2) (H-mode, ITER Physics Basis 1999) or
                  ITER89-P (L-mode, Yushmanov et al. NF 30 (1990) 1999). H98 is calibrated so the
                  flat-top gives the design 525 MW with the 5 MW control heating.
  L-H             Martin et al. J. Phys. Conf. Ser. 123 (2008) 012033 Eq. 3; H->L back-transition at
                  0.8 P_LH [invented hysteresis]. H-mode pedestal: T(rho 0.92) relaxes to T_ped
                  with 3 s time constant [invented].
  sawteeth        Porcelli, Boucher, Rosenbluth PPCF 38 (1996) 2163 condition 3 in the form
                  s1 > s_crit = (dW_core + dW_fast)/(c_rho rho_hat), dW_core = 9 pi eps1^2 (13/144 - beta_p1^2)
                  (Bussac), dW_fast = c_f eps1^1.5 beta_palpha* (alpha stabilisation); crash = Kadomtsev-like
                  flattening of T and current inside rho_mix = 1.4 rho_q1 (energy and I(rho_mix) kept)
                  [extrapolated form; c_rho, c_f invented O(1), scanned]
Run from the repo root:  .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/transport.py
"""
import os
import sys

import numpy as np
from scipy.linalg import solve_banded

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
sys.path.insert(0, os.path.join(HERE, ".."))
import physics as ph  # noqa: E402

MU0 = 4e-7 * np.pi
EV = 1.602176634e-19
E1 = 1e3 * EV            # J per keV

DEFAULT = dict(
    R0=4.40, a=1.13, kappa=1.636, kappa_sep=1.84, delta=0.375, B0=9.2,     # proposer's R0 4.35 -> refuter 4.40
    Ip=7.8, Ip0=0.5, dIdt=0.1, t0=5.0,                                     # MA, MA/s [extrapolated, BASE]
    n_start=0.35, n_ramp=0.85, n_flat=1.30, dndt_H=0.5 / 60.0,             # 1e20 m^-3 [invented schedule]
    Zeff=1.5, f_dil=0.85,
    P_ramp=13.6, P_access=50.0, P_ctrl=5.0, P_fus_target=525.0,            # MW absorbed
    H98=None, H89=1.0, T_ped=6.5, rho_ped=0.92, T_sep=0.1, tau_ped=3.0,    # T_ped [invented, EPED-like ~B^2 guess]
    chi_stiff=5.0, RLTc=6.0,                                               # stiff ITG-like term [extrapolated]
    hyst=0.8, Rw=0.6, chi_a=0.0,                                            # chi shape 1 + chi_a rho^2 [invented]
    c_rho=1.0, c_f=1.0, s_min=0.05, rho_mix_fac=1.4, sawteeth=True,
    li0=0.5, C_E0=0.45,                                                    # start-up flux to 0.5 MA
    ec_q1=0.0, ec_q1_off=0.04, ec_q1_w=0.04, ec_IperP=0.040,               # pacing ECCD near q=1: MW, d rho, width, A/W
    N=100, dt_ramp=0.25, dt_flat=0.5, t_max=9000.0,
    flux_budget=None,                                                      # Wb; None -> model.py budget at R0
)


def sq_shape(p):
    eps = p["a"] / p["R0"]
    k, d = p["kappa_sep"], p["delta"]
    return (1 + k ** 2 * (1 + 2 * d ** 2 - 1.2 * d ** 3)) / 2 * (1.17 - 0.65 * eps) / (1 - eps ** 2) ** 2


def ft_fit(eps):
    return 1 - (1 - eps) ** 2 / (np.sqrt(1 - eps ** 2) * (1 + 1.46 * np.sqrt(eps)))


def sauter(ft, nue, nui, Z):
    """Sauter 1999 conductivity ratio and bootstrap coefficients (as coded in TORAX sauter.py)."""
    sq = np.sqrt(nue)
    X33 = ft / (1 + (0.55 - 0.1 * ft) * sq + 0.45 * (1 - ft) * nue / Z ** 1.5)
    sig = 1 - (1 + 0.36 / Z) * X33 + 0.59 / Z * X33 ** 2 - 0.23 / Z * X33 ** 3
    X31 = ft / (1 + (1 - 0.1 * ft) * sq + 0.5 * (1 - ft) * nue / Z)
    L31 = (1 + 1.4 / (Z + 1)) * X31 - 1.9 / (Z + 1) * X31 ** 2 + 0.3 / (Z + 1) * X31 ** 3 + 0.2 / (Z + 1) * X31 ** 4
    Xe = ft / (1 + 0.26 * (1 - ft) * sq + 0.18 * (1 - 0.37 * ft) * nue / np.sqrt(Z))
    Xi = ft / (1 + (1 + 0.6 * ft) * sq + 0.85 * (1 - 0.37 * ft) * nue * (1 + Z))
    F32ee = ((0.05 + 0.62 * Z) / (Z * (1 + 0.44 * Z)) * (Xe - Xe ** 4)
             + 1 / (1 + 0.22 * Z) * (Xe ** 2 - Xe ** 4 - 1.2 * (Xe ** 3 - Xe ** 4)) + 1.2 / (1 + 0.5 * Z) * Xe ** 4)
    F32ei = (-(0.56 + 1.93 * Z) / (Z * (1 + 0.44 * Z)) * (Xi - Xi ** 4)
             + 4.95 / (1 + 2.48 * Z) * (Xi ** 2 - Xi ** 4 - 0.55 * (Xi ** 3 - Xi ** 4)) - 1.2 / (1 + 0.5 * Z) * Xi ** 4)
    L32 = F32ee + F32ei
    X34 = ft / (1 + (1 - 0.1 * ft) * sq + 0.5 * (1 - 0.5 * ft) * nue / Z)
    L34 = (1 + 1.4 / (Z + 1)) * X34 - 1.9 / (Z + 1) * X34 ** 2 + 0.3 / (Z + 1) * X34 ** 3 + 0.2 / (Z + 1) * X34 ** 4
    a0 = -1.17 * (1 - ft) / (1 - 0.22 * ft - 0.19 * ft ** 2)
    sqi = np.sqrt(nui)
    alpha = ((a0 + 0.25 * (1 - ft ** 2) * sqi) / (1 + 0.5 * sqi) + 0.315 * nui ** 2 * ft ** 6) / (1 + 0.15 * nui ** 2 * ft ** 6)
    return sig, L31, L32, L34, alpha


class Grid:
    def __init__(self, p):
        N = p["N"]
        self.N = N
        self.h = 1.0 / N
        self.r = (np.arange(N) + 0.5) / N          # cell centres
        self.rf = np.arange(N + 1) / N             # faces
        self.dV = 4 * np.pi ** 2 * p["R0"] * p["kappa"] * p["a"] ** 2 * self.r * self.h
        self.dA = self.dV / (2 * np.pi * p["R0"])
        self.Vpf = 4 * np.pi ** 2 * p["R0"] * p["kappa"] * p["a"] ** 2 * self.rf
        self.G = (1 + p["kappa"] ** 2) / (2 * p["kappa"] ** 2 * p["a"] ** 2)
        self.Sq = sq_shape(p)
        # Ampere's law on elliptical surfaces: I(rho) = S_I rho psi' / (kappa mu0 R0), S_I = (1 + kappa^2)/2
        # (large-aspect-ratio elliptic cross-section, kappa = areal elongation). The ITER q95 shape factor S_q also
        # carries toroidal and triangularity enhancement of q, which does not change the current-flux
        # relation; it enters q only, as q = q_ell(rho) * f_q(rho), f_q = 1 + (S_q/S_I - 1) rho^2
        # [invented interpolation; gives the ITER-formula q95 at the edge and the elliptic q on axis].
        self.SI = (1 + p["kappa"] ** 2) / 2
        self.fq_c = 1 + (self.Sq / self.SI - 1) * self.r ** 2
        self.fq_f = 1 + (self.Sq / self.SI - 1) * self.rf ** 2


def n_shape(r):
    return 0.4 + 0.75 * (1 - r ** 2) ** 0.25          # volume average 1.0 [invented, flat H-mode-like]


def tridiag_solve(lo, di, up, rhs):
    ab = np.zeros((3, len(di)))
    ab[0, 1:] = up[:-1]
    ab[1] = di
    ab[2, :-1] = lo[1:]
    return solve_banded((1, 1), ab, rhs)


def neo(p, g, T, ne, psi_p_face):
    """Resistivity (cells), bootstrap current density (cells) and q (faces)."""
    R0, a, Z = p["R0"], p["a"], p["Zeff"]
    eps = np.maximum(g.r * a / R0, 1e-4)
    ft = ft_fit(eps)
    Te = np.maximum(T, 0.02) * 1e3
    ni = p["f_dil"] * ne
    psi_c = 0.5 * (psi_p_face[1:] + psi_p_face[:-1])
    q = 2 * np.pi * p["B0"] * p["kappa"] * a ** 2 * g.r / np.maximum(psi_c, 1e-9) * g.fq_c
    lnLe = 31.3 - np.log(np.sqrt(ne) / Te)
    lnLi = 30.0 - np.log(np.sqrt(ni) / Te ** 1.5)
    nue = 6.921e-18 * q * R0 * ne * Z * lnLe / (Te ** 2 * eps ** 1.5)
    nui = 4.90e-18 * q * R0 * ni * lnLi / (Te ** 2 * eps ** 1.5)
    sig, L31, L32, L34, alpha = sauter(ft, nue, nui, Z)
    NZ = 0.58 + 0.74 / (0.76 + Z)
    sig_sp = 1.9012e4 * Te ** 1.5 / (Z * NZ * lnLe)
    eta = 1 / (sig_sp * sig)
    # bootstrap (TORAX base.py form, F/B0 ~ R0); gradients on cells by central differences
    pe = ne * Te * EV
    pi_ = ni * Te * EV
    dln = lambda f: np.gradient(np.log(f), g.r)   # noqa: E731
    dlnn, dlnT = dln(ne), dln(Te)
    brk = L31 * pe * dlnn + L31 * pi_ * dlnn + (L31 + L32) * pe * dlnT + (L31 + alpha * L34) * pi_ * dlnT
    jbs = -2 * np.pi * R0 * brk / np.maximum(psi_c, 1e-9)
    return eta, jbs, q


class Pulse:
    def __init__(self, **kw):
        p = dict(DEFAULT)
        p.update(kw)
        self.p = p
        self.g = Grid(p)
        g = self.g
        self.L_ext = MU0 * p["R0"] * (np.log(8 * p["R0"] / (p["a"] * np.sqrt(p["kappa"]))) - 2.0)
        if p["flux_budget"] is None:
            p["flux_budget"] = flux_budget(p)
        # initial state: 0.5 MA, flat-ish current, 0.3 keV
        self.t = p["t0"]
        self.T = 0.3 * (1 - 0.8 * g.r ** 2) + 0.05
        Ip = p["Ip0"] * 1e6
        prof = 1 - g.rf ** 2                                    # parabolic j -> I(rho) = Ip(2rho^2 - rho^4)
        Ir = Ip * (2 * g.rf ** 2 - g.rf ** 4)
        psi_p = Ir * p["kappa"] * MU0 * p["R0"] / (g.SI * np.maximum(g.rf, 1e-9))
        psi_p[0] = 0.0
        del prof
        self.psi = np.concatenate([[0.0], np.cumsum(psi_p[1:-1] * g.h)])   # cell values, psi(axis)~0
        self.psi_b0 = self.psi_edge()
        self.flux0 = (self.L_ext + MU0 * p["R0"] * p["li0"] / 2 + p["C_E0"] * MU0 * p["R0"]) * Ip
        self.chi0 = 1.0
        self.W_prev_set = False
        self.chi_s = None
        self.lock_H = False                                     # calibration only: no H-L back-transition
        self.mode = "L"
        self.T_ped_now = None
        self.Pl_s = None
        self.W_prev = None
        self.t_last_crash = None
        self.crashes = []
        self.hist = []
        self.n_avg = p["n_start"]
        self.P_aux = p["P_ramp"]
        self.phase = "ramp"
        self.t_LH = None
        self.t_access_end = None
        self.t_flat_end = None
        self.flux_at_access = None
        self.E_aux_access = 0.0
        self.j_ec = np.zeros(g.N)

    # ------------------------------------------------------------ helpers
    def Ip(self, t):
        p = self.p
        return min(p["Ip"], p["Ip0"] + p["dIdt"] * max(t - p["t0"], 0.0))

    def psi_prime_face(self):
        g, p = self.g, self.p
        pf = np.zeros(g.N + 1)
        pf[1:-1] = np.diff(self.psi) / g.h
        pf[-1] = p["kappa"] * MU0 * p["R0"] * self.Ip(self.t) * 1e6 / g.SI
        return pf

    def psi_edge(self):
        pf = self.psi_prime_face()
        return self.psi[-1] + pf[-1] * self.g.h / 2

    def current_profile(self):
        g, p = self.g, self.p
        I_f = g.SI * g.rf * self.psi_prime_face() / (p["kappa"] * MU0 * p["R0"])
        j = np.diff(I_f) / g.dA
        return I_f, j

    def ne(self):
        return self.n_avg * 1e20 * n_shape(self.g.r)

    # ------------------------------------------------------------ sources
    def sources(self, T, ne, eta, j, jni):
        p, g = self.p, self.g
        nD = 0.5 * p["f_dil"] * ne
        pfus = ph.fusion_power_density("DT", nD, nD, np.maximum(T, 0.05))
        palpha = pfus * 3.52 / 17.59
        q_ohm = np.maximum(eta * (j - jni) * j, 0.0)
        aux_shape = np.exp(-((g.r - 0.25) / 0.2) ** 2)
        aux_shape /= np.sum(aux_shape * g.dV)
        q_aux = self.P_aux * 1e6 * aux_shape
        q_br = ph.brems_stott(ne, np.maximum(T, 0.05), p["Zeff"])
        T0 = max(T[0], 0.1)
        Tav = np.sum(T * g.dV) / np.sum(g.dV)
        aT = max(T0 / Tav - 1, 0.3)
        Psyn = ph.p_syn_albajar(p["R0"], p["a"], p["kappa"], p["B0"], ne[0], T0, p["Rw"], 0.3, aT)
        sh = ne * T ** 2
        q_syn = Psyn * sh / np.sum(sh * g.dV)
        return pfus, palpha, q_ohm, q_aux, q_br, q_syn

    def tau_target(self, P_L_MW):
        p = self.p
        nl19 = self.n_avg * 10 * 1.0
        P_L_MW = max(P_L_MW, 1.0)
        Ip = self.Ip(self.t)
        if self.mode == "H":
            return p["H98"] * ph.tau_ipb98(Ip, p["B0"], P_L_MW, nl19, 2.5, p["R0"], p["a"], p["kappa"])
        return p["H89"] * 0.048 * 2.5 ** 0.5 * Ip ** 0.85 * p["R0"] ** 1.2 * p["a"] ** 0.3 * p["kappa"] ** 0.5 \
            * (self.n_avg) ** 0.1 * p["B0"] ** 0.2 * P_L_MW ** -0.5

    def p_lh(self):
        p = self.p
        S = 4 * np.pi ** 2 * p["R0"] * p["a"] * np.sqrt((1 + p["kappa"] ** 2) / 2)
        return 0.0488 * self.n_avg ** 0.717 * p["B0"] ** 0.803 * S ** 0.941

    # ------------------------------------------------------------ one step
    def step(self, dt, energy_only=False):
        p, g = self.p, self.g
        ne_old = self.ne()
        self.update_schedule(dt)
        ne = self.ne()
        ntot = ne * (1 + p["f_dil"])
        ntot_old = ne_old * (1 + p["f_dil"])
        pf = self.psi_prime_face()
        eta, jbs, q = neo(p, g, self.T, ne, pf)
        I_f, j = self.current_profile()
        jni = jbs + self.j_ec
        pfus, palpha, q_ohm, q_aux, q_br, q_syn = self.sources(self.T, ne, eta, j, jni)
        Q = palpha + q_ohm + q_aux - q_br - q_syn
        # --- energy: implicit diffusion with a fixed chi shape; the amplitude chi0 is chosen each step so
        #     that the stored energy obeys the 0-D balance dW/dt = P_net - W / tau_scaling, i.e.
        #     W_new = W + (tau P_net - W) dt / (tau + dt)  (tau from IPB98(y,2) or ITER89-P times H).
        N = g.N
        nf = np.interp(g.rf, g.r, ntot)
        shape = (1 + p["chi_a"] * g.rf ** 2)
        A = 1.5 * E1 * ntot * g.dV / dt
        rhs0 = 1.5 * E1 * ntot_old * self.T * g.dV / dt + Q * g.dV
        ip = int(np.searchsorted(g.r, p["rho_ped"]))
        if self.mode == "H":
            self.T_ped_now += (p["T_ped"] - self.T_ped_now) * min(dt / p["tau_ped"], 1.0)

        # critical-gradient (stiff) term, lagged one step and under-relaxed:
        # chi_s = chi_stiff * max(0, R/L_T - RLTc)  (Garbet et al. 2004 PPCF 46 1351 form) [extrapolated]
        Tf = np.interp(g.rf, g.r, self.T)
        dTf = np.zeros(N + 1)
        dTf[1:-1] = (self.T[1:] - self.T[:-1]) / (g.h * p["a"] * np.sqrt(p["kappa"]))
        RLT = -p["R0"] * dTf / np.maximum(Tf, 0.05)
        chi_s_new = p["chi_stiff"] * np.maximum(RLT - p["RLTc"], 0.0) * (g.rf < p["rho_ped"])
        # smooth over +-0.04 in rho: a lagged critical-gradient chi otherwise locks into a numerical staircase
        chi_s_new = np.convolve(np.pad(chi_s_new, 4, mode="edge"), np.ones(9) / 9, mode="valid")
        chi_s_new *= (g.rf < p["rho_ped"])
        self.chi_s = chi_s_new if self.chi_s is None else self.chi_s + 0.3 * (chi_s_new - self.chi_s)

        def solve_T(c0):
            chi = c0 * shape + 0.02 + self.chi_s
            c = E1 * g.Vpf * g.G * nf * chi / g.h
            lo = np.zeros(N)
            up = np.zeros(N)
            di = A.copy()
            rhs = rhs0.copy()
            di[:-1] += c[1:-1]
            up[:-1] = -c[1:-1]
            di[1:] += c[1:-1]
            lo[1:] = -c[1:-1]
            di[-1] += 2 * c[-1]
            rhs[-1] += 2 * c[-1] * p["T_sep"]
            if self.mode == "H":
                lo[ip], up[ip], di[ip], rhs[ip] = 0.0, 0.0, 1.0, self.T_ped_now
            Tn = np.maximum(tridiag_solve(lo, di, up, rhs), 0.02)
            return Tn, float(np.sum(1.5 * E1 * ntot * Tn * g.dV))

        W_old = float(np.sum(1.5 * E1 * ntot_old * self.T * g.dV))
        Pin = np.sum((palpha + q_ohm + q_aux) * g.dV)
        Prad = np.sum((q_br + q_syn) * g.dV)
        P_net = (Pin - Prad) / 1e6
        self.Pl_s = P_net if self.Pl_s is None else self.Pl_s + (P_net - self.Pl_s) * min(dt / 1.0, 1.0)
        tau_t = self.tau_target(max(P_net, 1.0))
        W_goal = W_old + (tau_t * max(P_net, 0.0) * 1e6 - W_old) * dt / (tau_t + dt)
        # bracket chi0 in log space and bisect (W decreases monotonically with chi0)
        lo_c, hi_c = 1e-3, 50.0
        c0 = self.chi0
        for _ in range(30):
            Tn, W = solve_T(c0)
            if abs(W / W_goal - 1) < 2e-3:
                break
            if W > W_goal:
                lo_c = c0
            else:
                hi_c = c0
            c0 = np.sqrt(lo_c * hi_c) if hi_c < 49.9 else min(c0 * 3, 50.0)
            if hi_c / lo_c < 1.001:
                break
        self.chi0 = float(c0)
        dWdt = (W - W_old) / dt
        self.W_prev = W
        P_L = P_net - dWdt / 1e6
        P_lh_loss = (Pin - dWdt) / 1e6
        self.T = Tn
        # --- L-H transition (Martin 2008); loss power P_in - dW/dt
        Plh = self.p_lh()
        if self.mode == "L" and P_lh_loss > Plh and self.Ip(self.t) >= 0.95 * p["Ip"]:
            self.mode = "H"
            self.T_ped_now = float(np.interp(p["rho_ped"], g.r, self.T))
            self.t_LH = self.t if self.t_LH is None else self.t_LH
        elif self.mode == "H" and not self.lock_H and P_lh_loss < p["hyst"] * Plh and self.Pl_s < p["hyst"] * Plh:
            self.mode = "L"
        # --- poloidal flux: implicit, eta at new T
        if not energy_only:
            eta, jbs, q = neo(p, g, self.T, ne, pf)
            self.update_ec(q)
            jni = jbs + self.j_ec
            D = eta * g.SI / (p["kappa"] ** 2 * p["a"] ** 2 * MU0)
            psi_b_old = self.psi_edge()
            self.t += dt
            pf_edge = p["kappa"] * MU0 * p["R0"] * self.Ip(self.t) * 1e6 / g.SI
            k = D / (g.r * g.h ** 2)
            lo = np.zeros(N)
            up = np.zeros(N)
            di = np.ones(N) / dt
            rhs = self.psi / dt - 2 * np.pi * p["R0"] * eta * jni
            di[:-1] += k[:-1] * g.rf[1:-1]
            up[:-1] = -k[:-1] * g.rf[1:-1]
            di[1:] += k[1:] * g.rf[1:-1]
            lo[1:] = -k[1:] * g.rf[1:-1]
            rhs[-1] += D[-1] * pf_edge * 1.0 / (g.r[-1] * g.h)
            self.psi = tridiag_solve(lo, di, up, rhs)
            V_edge = (self.psi_edge() - psi_b_old) / dt
        else:
            self.t += dt
            V_edge = 0.0
            jbs = jbs
        # --- sawteeth
        crash = None
        if p["sawteeth"] and not energy_only:
            crash = self.sawtooth(ne, palpha)
        # --- record
        I_f, j = self.current_profile()
        Ip = I_f[-1]
        Ibs = np.sum(jbs * g.dA)
        Iec = np.sum(self.j_ec * g.dA)
        Pfus = np.sum(pfus * g.dV) / 1e6
        flux = self.flux0 + (self.psi_edge() - self.psi_b0) + self.L_ext * (self.Ip(self.t) - p["Ip0"]) * 1e6
        Vtot = np.sum(g.dV)
        pav = np.sum(ntot * self.T * E1 * g.dV) / Vtot
        Bp_a = MU0 * Ip / (2 * np.pi * p["a"] * np.sqrt((1 + p["kappa"] ** 2) / 2))
        betap = 2 * MU0 * pav / Bp_a ** 2
        betaN = 100 * 2 * MU0 * pav / p["B0"] ** 2 * p["a"] * p["B0"] / (Ip / 1e6)
        _, _, qq = neo(p, g, self.T, ne, self.psi_prime_face())
        pfc = self.psi_prime_face()
        Bp2 = pfc[1:] ** 2 * g.G / (4 * np.pi ** 2 * p["R0"] ** 2)
        Bp2c = 0.5 * (Bp2 + np.roll(Bp2, 1))
        Bp2c[0] = Bp2[0] / 2
        li3 = 2 * np.sum(Bp2c * g.dV) / (MU0 ** 2 * Ip ** 2 * p["R0"])
        self.hist.append((self.t, Ip / 1e6, V_edge, flux, Pfus, self.P_aux, 1 if self.mode == "H" else 0,
                          self.n_avg, self.T[0], W / 1e6, Ibs / Ip, (Ibs + Iec) / Ip, qq[0], li3, betap, betaN,
                          self.chi0, self.Pl_s, Plh, 1.0 if crash else 0.0))
        self.last = dict(q=qq, eta=eta, jbs=jbs, j=j, ne=ne, ntot=ntot, T=self.T.copy(), palpha=palpha, W=W)
        return V_edge

    # ------------------------------------------------------------ schedule (heating, density, phases)
    def update_schedule(self, dt):
        p = self.p
        t = self.t
        t_ramp_end = p["t0"] + (p["Ip"] - p["Ip0"]) / p["dIdt"]
        if self.phase == "ramp":
            f = min(max((t - p["t0"]) / (t_ramp_end - p["t0"]), 0.0), 1.0)
            self.n_avg = p["n_start"] + (p["n_ramp"] - p["n_start"]) * f
            self.P_aux = p["P_ramp"]
            if t >= t_ramp_end:
                self.phase = "access"
                self.t_ramp_end = t
        elif self.phase == "access":
            self.P_aux = p["P_access"]
            self.E_aux_access += self.P_aux * dt
            if self.mode == "H":
                self.n_avg = min(p["n_flat"], self.n_avg + p["dndt_H"] * dt)
            Pfus = self.hist[-1][4] if self.hist else 0.0
            if self.mode == "H" and Pfus >= 0.95 * p["P_fus_target"] and self.n_avg >= p["n_flat"] - 1e-6:
                self.phase = "flat"
                self.t_access_end = t
                self.flux_at_access = self.hist[-1][3]
        else:
            self.P_aux = p["P_ctrl"]
            if self.mode == "H":
                self.n_avg = min(p["n_flat"], self.n_avg + p["dndt_H"] * dt)

    def update_ec(self, q):
        """Sawtooth-pacing ECCD just outside q=1 (co-current), tracking the q=1 surface."""
        p, g = self.p, self.g
        self.j_ec[:] = 0.0
        if p["ec_q1"] <= 0 or self.phase != "flat":
            return
        r1 = rho_q1(g.r, q)
        if r1 is None:
            return
        rd = r1 + p["ec_q1_off"]
        sh = np.exp(-((g.r - rd) / p["ec_q1_w"]) ** 2)
        I = p["ec_q1"] * 1e6 * p["ec_IperP"]
        self.j_ec[:] = I * sh / np.sum(sh * g.dA)

    # ------------------------------------------------------------ Porcelli trigger and crash
    def sawtooth(self, ne, palpha):
        p, g = self.p, self.g
        pf = self.psi_prime_face()
        q_f = 2 * np.pi * p["B0"] * p["kappa"] * p["a"] ** 2 * g.rf[1:] / np.maximum(pf[1:], 1e-9) * g.fq_f[1:]
        rf = g.rf[1:]
        r1 = rho_q1(rf, q_f)
        if r1 is None or r1 < 0.05:
            return None
        i1 = int(np.searchsorted(rf, r1))
        dq = np.gradient(q_f, rf)
        s1 = float(np.interp(r1, rf, rf * dq / q_f))
        R0, a, kap = p["R0"], p["a"], p["kappa"]
        r1m = r1 * a
        eps1 = r1m / R0
        I_f, _ = self.current_profile()
        I1 = float(np.interp(r1, g.rf, I_f))
        Bp1 = MU0 * I1 / (2 * np.pi * r1m * np.sqrt((1 + kap ** 2) / 2))
        ptot = self.last["ntot"] * self.T * E1
        inside = g.r < r1
        p_in = np.sum(ptot[inside] * g.dV[inside]) / np.sum(g.dV[inside])
        p1 = float(np.interp(r1, g.r, ptot))
        betap1 = 2 * MU0 * (p_in - p1) / Bp1 ** 2
        # alpha pressure: slowing-down, p = (1/3) P_alpha tau_s  [extrapolated]
        Te_eV = np.maximum(self.T, 0.05) * 1e3
        lnL = 31.3 - np.log(np.sqrt(ne) / Te_eV)
        tau_s = 6.27e8 * 4 * Te_eV ** 1.5 / (4 * ne * 1e-6 * lnL)
        pa = palpha * tau_s / 3
        x = g.r / r1
        dpa = np.gradient(pa, x)
        m = inside
        betapa = -2 * MU0 / Bp1 ** 2 * np.sum(x[m] ** 1.5 * dpa[m] * (x[1] - x[0]))
        Ti_eV = Te_eV[min(i1, g.N - 1)]
        rho_i = 1.02e-4 * np.sqrt(2.5 * Ti_eV) / p["B0"]
        rho_hat = rho_i / r1m
        dW_core = 9 * np.pi * eps1 ** 2 * (13 / 144 - betap1 ** 2)
        dW_fast = p["c_f"] * eps1 ** 1.5 * betapa
        s_crit = max((dW_core + dW_fast) / (p["c_rho"] * rho_hat), p["s_min"])
        self.st_diag = dict(r1=r1, s1=s1, s_crit=s_crit, betap1=betap1, betapa=betapa, dW_core=dW_core,
                            dW_fast=dW_fast, rho_hat=rho_hat)
        if s1 <= s_crit:
            return None
        # crash: flatten T (energy kept) and current (I(rho_mix) kept) inside rho_mix
        rmix = min(p["rho_mix_fac"] * r1, 0.9)
        mm = g.r < rmix
        ntot = self.last["ntot"]
        W_before = np.sum(ntot * self.T * g.dV)
        Tm = np.sum(ntot[mm] * self.T[mm] * g.dV[mm]) / np.sum(ntot[mm] * g.dV[mm])
        T_before0 = self.T[0]
        self.T[mm] = Tm
        im = int(np.sum(mm))                            # face index at rho_mix
        psi_m = self.psi[im - 1]
        pf_m = pf[im]
        pf_new = pf_m * g.rf[:im + 1] / g.rf[im]        # uniform j inside rho_mix
        psi_new = np.zeros(im)
        # integrate inward from cell im-1 keeping psi there
        psi_new[im - 1] = psi_m
        for k in range(im - 2, -1, -1):
            psi_new[k] = psi_new[k + 1] - pf_new[k + 1] * g.h
        self.psi[:im] = psi_new
        period = None if self.t_last_crash is None else self.t - self.t_last_crash
        self.t_last_crash = self.t
        ev = dict(t=self.t, r1=r1, rmix=rmix, s1=s1, s_crit=s_crit, period=period, dT0=T_before0 - Tm,
                  W_mix=float(np.sum(ntot[mm] * Tm * g.dV[mm]) / W_before), betap1=betap1, betapa=betapa,
                  phase=self.phase)
        self.crashes.append(ev)
        return ev

    # ------------------------------------------------------------ run
    def run(self, verbose=False, t_stop=None):
        p = self.p
        while True:
            dt = p["dt_ramp"] if self.phase != "flat" else p["dt_flat"]
            self.step(dt)
            flux = self.hist[-1][3]
            if self.phase == "flat" and flux >= p["flux_budget"]:
                self.t_flat_end = self.t
                break
            if t_stop is not None and self.t >= t_stop:
                break
            if self.t > p["t_max"]:
                break
            if self.phase == "access" and self.t - self.t_ramp_end > 600:
                break                                   # burn access failed
        return self.summary()

    def summary(self):
        p = self.p
        h = np.array(self.hist)
        out = dict(p={k: v for k, v in p.items()}, t_LH=self.t_LH, t_access_end=self.t_access_end,
                   t_flat_end=self.t_flat_end, flux_at_access=self.flux_at_access,
                   E_aux_access=self.E_aux_access, n_crash=len(self.crashes))
        out["hist_cols"] = ("t Ip V flux Pfus Paux H nav T0 W fbs fni q0 li3 betap betaN chi0 PL PLH crash").split()
        out["hist"] = h
        if self.t_access_end is not None:
            out["t_ramp_end"] = self.t_ramp_end
            out["t_access"] = self.t_access_end - self.t_ramp_end
            fl = h[:, 0] >= self.t_access_end + 1500.0       # relaxed part of the flat-top
            if np.sum(fl) < 10:
                fl = h[:, 0] >= self.t_access_end
            out["V_flat"] = float(np.mean(h[fl, 2]))
            out["V_flat_end"] = float(np.mean(h[-200:, 2]))
            out["fbs_flat"] = float(np.mean(h[fl, 10]))
            out["fni_flat"] = float(np.mean(h[fl, 11]))
            out["Pfus_flat"] = float(np.mean(h[fl, 4]))
            out["li_flat"] = float(np.mean(h[fl, 13]))
            out["betaN"] = float(np.mean(h[fl, 15]))
            out["betap"] = float(np.mean(h[fl, 14]))
            if self.t_flat_end is not None:
                out["t_flat"] = self.t_flat_end - self.t_access_end
            per = [c["period"] for c in self.crashes if c["phase"] == "flat" and c["period"] and
                   c["t"] > self.t_access_end + 1500.0]
            out["st_period"] = float(np.median(per)) if per else None
            out["st_rmix"] = float(np.median([c["rmix"] for c in self.crashes if c["phase"] == "flat"])) \
                if any(c["phase"] == "flat" for c in self.crashes) else None
        return out


def save_final(P, path):
    """Final flat-top profiles for the island (MRE) and ECCD models."""
    L = P.last
    I_f, j = P.current_profile()
    np.savez(path, r=P.g.r, rf=P.g.rf, q=L["q"], eta=L["eta"], jbs=L["jbs"], j=j, ne=L["ne"], ntot=L["ntot"],
             T=L["T"], I_f=I_f, psi_p=P.psi_prime_face(), R0=P.p["R0"], a=P.p["a"], kappa=P.p["kappa"],
             B0=P.p["B0"], Zeff=P.p["Zeff"], chi_s=P.chi_s, chi0=P.chi0)


def rho_q1(r, q):
    idx = np.where((q[:-1] < 1.0) & (q[1:] >= 1.0))[0]
    if len(idx) == 0:
        return None
    i = idx[-1]
    return float(r[i] + (1.0 - q[i]) * (r[i + 1] - r[i]) / (q[i + 1] - q[i]))


def flux_budget(p):
    """Solenoid + PF flux available at this R0, exactly as model.py run() counts it (reserve kept)."""
    import model as m
    base = dict(m.ARC)
    base.update(m.BASE)
    dR = p["R0"] - m.ARC["R0"]
    r_o = base["r_o_arc"] + dR
    r_i = base["ri_over_ro"] * r_o
    h_cs = 2 * 1.3 * base["kappa_sep"] * base["a"]
    phi_CS, _ = m.cs_flux_energy(r_o, r_i, base["B_cs"], h_cs)
    V_arc = 2 * np.pi ** 2 * m.ARC["R0"] * base["a"] ** 2 * base["kappa_a"]
    W = m.stored_energy(base["n_avg"], base["T_avg"], V_arc)
    p_avg = W / (1.5 * V_arc)
    perim = 2 * np.pi * base["a"] * np.sqrt((1 + base["kappa_a"] ** 2) / 2)
    Bp = MU0 * base["Ip"] * 1e6 / perim
    beta_p = 2 * MU0 * p_avg / Bp ** 2
    R0, a, kap = p["R0"], base["a"], base["kappa_a"]
    Bv = MU0 * base["Ip"] * 1e6 / (4 * np.pi * R0) * (np.log(8 * R0 / (a * np.sqrt(kap))) + beta_p + base["li"] / 2 - 1.5)
    phi_PF = Bv * np.pi * (R0 ** 2 - r_o ** 2)
    return (1 - base["reserve"]) * phi_CS + phi_PF


def calibrate_H(p_over=None, H0=1.0, verbose=False):
    """Find H98 that gives P_fus_target at n_flat with P_ctrl, energy equation only (current frozen)."""
    kw = dict(p_over or {})

    def pf(H):
        P = Pulse(**dict(kw, H98=H, sawteeth=False))
        P.t = P.p["t0"] + (P.p["Ip"] - P.p["Ip0"]) / P.p["dIdt"] + 1.0
        P.phase = "flat"
        P.mode = "H"
        P.n_avg = P.p["n_flat"]
        P.P_aux = P.p["P_ctrl"]
        P.T = 22.0 * (1 - P.g.r ** 2) + 4.0
        P.T_ped_now = P.p["T_ped"]
        P.chi0 = 0.3
        P.lock_H = True
        # equilibrium current profile for bootstrap evaluation: parabolic-like j at full Ip
        g = P.g
        Ir = P.p["Ip"] * 1e6 * (2 * g.rf ** 2 - g.rf ** 4) ** 0.8
        ppf = Ir * P.p["kappa"] * MU0 * P.p["R0"] / (g.SI * np.maximum(g.rf, 1e-9))
        P.psi = np.concatenate([[0.0], np.cumsum(ppf[1:-1] * g.h)])
        for _ in range(300):
            P.step(1.0, energy_only=True)
        return float(np.mean([h[4] for h in P.hist[-50:]]))

    target = kw.get("P_fus_target", DEFAULT["P_fus_target"])
    # bisection on H: P_fus(H) is monotone but jumps at the ignition cliff, so secant is unsafe
    lo, hi = 0.7, 3.0
    for _ in range(14):
        H = 0.5 * (lo + hi)
        f = pf(H)
        if verbose:
            print(f"  calibrate H {H:.3f} -> P_fus {f:.0f} MW")
        if f > target:
            hi = H
        else:
            lo = H
        if abs(f - target) < 0.01 * target:
            break
    return H


# ====================================================================== validations
def validate(verbose=True):
    """Three checks of the self-written solver against known answers."""
    res = {}
    p = dict(DEFAULT)
    # (1) steady-state loop voltage vs the proposer's plasma_resistance on the same parabolic profile,
    #     zero bootstrap, uniform E: V = R_p Ip.  (collisionless Sauter vs ours with nu*: small difference)
    import model as m
    P = Pulse(sawteeth=False)
    g = P.g
    T = 28.0 * (1 - g.r ** 2)        # T_avg 14 keV on the volume grid: <(1-r^2)> = 1/2
    ne = np.full(g.N, 1.3e20)
    pf = P.psi_prime_face()
    pf[1:] = 1.0                      # q irrelevant for eta except via nu*; set psi' so q ~ moderate
    pf[1:] = 2 * np.pi * p["B0"] * p["kappa"] * p["a"] ** 2 * g.rf[1:] / (1 + 2 * g.rf[1:] ** 2)
    eta, _, _ = neo(p, g, T, ne, pf)
    G = np.sum(g.dA / eta)
    Rp_ours = 2 * np.pi * p["R0"] / G
    Rp_model = m.plasma_resistance(p["R0"], p["a"], p["kappa"], 1.3e20, 14.0, p["Zeff"])[0]
    res["Rp_ours_nOhm"] = Rp_ours * 1e9
    res["Rp_model_nOhm"] = Rp_model * 1e9
    # (2) current diffusion: uniform eta, slowest mode of d psi/dt = D (1/r)(r psi')' with fixed edge
    #     psi' (Neumann on I) decays as exp(-D j1,1^2 t) with j1,1 = 3.8317 (zero of J1)
    N = 100
    h = 1.0 / N
    r = (np.arange(N) + 0.5) / N
    rf = np.arange(N + 1) / N
    from scipy.special import j0
    D = 0.01
    psi = j0(3.8317 * r)
    dt = 0.05
    k = D / (r * h ** 2)
    lo = np.zeros(N)
    up = np.zeros(N)
    di = np.ones(N) / dt
    di[:-1] += k[:-1] * rf[1:-1]
    up[:-1] = -k[:-1] * rf[1:-1]
    di[1:] += k[1:] * rf[1:-1]
    lo[1:] = -k[1:] * rf[1:-1]
    a0 = psi[0] - np.mean(psi)
    nsteps = 400
    for _ in range(nsteps):
        psi = tridiag_solve(lo, di, up, psi / dt)
    rate_num = -np.log((psi[0] - np.mean(psi)) / a0) / (nsteps * dt)
    rate_an = D * 3.8317 ** 2
    res["diff_rate_num"] = rate_num
    res["diff_rate_an"] = rate_an
    # (3) bootstrap vs the large-aspect-ratio collisionless formula (Wesson, Tokamaks 3rd ed. Eq. 4.9.3):
    #     j_bs = -(eps^0.5 n / B_theta) (2.44 (Te+Ti) dln n/dr + 0.69 dTe/dr - 0.42 dTi/dr) ... in keV units
    #     Wesson's coefficients are the eps -> 0 banana limit, so the test is run at R0 = 2000 m
    #     (eps <= 6e-4, ft <= 0.035) where Sauter must reduce to them; at R0 = 20 m the ratio is
    #     reported only to show the size of the finite-trapped-fraction correction.
    for R0v, nv, key in ((2000.0, 1.0e12, "bs_ratio_sauter_over_wesson"), (20.0, 1.0e18, "bs_ratio_eps0.03")):
        Tt = 20.0 * (1 - g.r ** 2) + 0.5
        nn = nv * (1.2 - 0.4 * g.r ** 2)                  # low density: banana regime (nu* << 1)
        pz = dict(p, Zeff=1.0, f_dil=1.0, R0=R0v, kappa=1.0, kappa_sep=1.0, delta=0.0)
        gz = Grid(pz)
        pf = np.zeros(gz.N + 1)
        pf[1:] = 2 * np.pi * pz["B0"] * pz["kappa"] * pz["a"] ** 2 * gz.rf[1:] / 2.0      # q = 2 everywhere
        _, jbs, qq = neo(pz, gz, Tt, nn, pf)
        eps = gz.r * pz["a"] / pz["R0"]
        Bth = 0.5 * (pf[1:] + pf[:-1]) * np.sqrt(gz.G) / (2 * np.pi * pz["R0"])
        dndr = np.gradient(nn, gz.r)
        dTdr = np.gradient(Tt, gz.r) * E1
        jw = -(np.sqrt(eps) / Bth) * (2.44 * (2 * Tt * E1) * dndr + 0.69 * nn * dTdr - 0.42 * nn * dTdr) * np.sqrt(gz.G)
        sel = (gz.r > 0.3) & (gz.r < 0.8)
        res[key] = float(np.median(jbs[sel] / jw[sel]))
    res["nu_e_mid"] = None
    if verbose:
        print("Validation:")
        print(f"  (1) plasma resistance, parabolic 14 keV, 1.3e20: ours {res['Rp_ours_nOhm']:.3f} nOhm "
              f"(with nu*), model.py collisionless {res['Rp_model_nOhm']:.3f} nOhm, ratio {Rp_ours/Rp_model:.3f}")
        print(f"  (2) current-diffusion J0 mode decay: numerical {rate_num:.5f} /s, analytic {rate_an:.5f} /s "
              f"(error {100*(rate_num/rate_an-1):+.2f} %)")
        print(f"  (3) bootstrap, Z=1, banana regime, eps<=6e-4: Sauter/Wesson eps->0 limit = {res['bs_ratio_sauter_over_wesson']:.3f}"
              f"  (at eps~0.03 the finite-ft correction gives {res['bs_ratio_eps0.03']:.3f})")
    return res


if __name__ == "__main__":
    import argparse
    import json
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.validate:
        validate()
        sys.exit(0)
    kw = {}
    for s in a.set:
        k, v = s.split("=")
        kw[k] = type(DEFAULT[k])(v) if DEFAULT[k] is not None and not isinstance(DEFAULT[k], bool) else \
            (v == "True" if isinstance(DEFAULT[k], bool) else float(v))
    t0 = time.time()
    if kw.get("H98") is None:
        kw["H98"] = calibrate_H({k: v for k, v in kw.items() if k != "H98"}, verbose=True)
    P = Pulse(**kw)
    s = P.run()
    print(f"wall {time.time()-t0:.0f} s, H98 {kw['H98']:.3f}")
    for k in ("t_LH", "t_access_end", "t_access", "t_flat", "flux_at_access", "V_flat", "fbs_flat", "fni_flat",
              "Pfus_flat", "li_flat", "betaN", "n_crash", "st_period", "st_rmix"):
        print(f"  {k:15s} {s.get(k)}")
    if a.out:
        np.save(a.out + "_hist.npy", s["hist"])
        with open(a.out + "_summary.json", "w") as f:
            json.dump(dict({k: v for k, v in s.items() if k not in ("hist",)}, H98=kw["H98"], crashes=P.crashes),
                      f, default=float, indent=1)
        save_final(P, a.out + "_final.npz")
