"""1-D steady-state transport for a stellarator (flux-surface averaged, circular-equivalent radius).

Time-dependent electron and ion heat equations are stepped implicitly to steady state:
    3/2 n_s dT_s/dt = (1/V') d/dr [V' n_s chi_s dT_s/dr] + p_s
with chi_s = chi_an + chi_neo,s.
  chi_an, by Model.kind (chi_gB(T) = T^1.5 m_p^0.5 / (e^2 B^2 a)):
    gBg       C_an chi_gB(<T>) F(a/L_n) (1 + h rho^4) A_i^mu   gyroBohm on the volume-average T (default) [A]
    gB        C_an chi_gB(T_e(rho)) F A_i^mu                    local gyroBohm
    stiff     gB x (0.05 + max(a/L_T - g_T, 0)/stiff_T0)       critical gradient
    powerlaw  C_an P^0.75 / <n20> F (1 + h rho^4)               the law of the Stellaris NTSS runs + switch
    ntss      C_an P^0.75 / n20(rho)                            exactly the NTSS law (benchmark)
  F = 1/f_red + (1 - 1/f_red) * (1 - tanh((a/L_n - g_crit)/w))/2                                  [A]
      (two turbulence regimes with chi differing by f_red = 4-5 above a critical a/L_n ~ 1:
       Grulke et al., IAEA FEC 2025 overview [M])
  chi_neo,s = Q_neo,s / (n_s |T_s'|) from neo.py at the ambipolar E_r (ion root preferred).
Sources: ECRH Gaussian on electrons; alpha heating f_alpha n_D n_T <sigma v> E_alpha split by Stix;
e-i exchange; bremsstrahlung of fuel; coronal impurity radiation (Mavrin 2018); synchrotron
(Stellaris Eq. A.4). Density is prescribed, or solved from a pellet source with anomalous + neoclassical
particle transport (PelletDensity).
Neoclassical: analytic multi-regime D11 from eps_eff, or a published DKES database (Machine.table).
Limits: no particle convection in the heat equations, no fast-ion pressure, no Shafranov shift
or flux-surface shaping beyond V(rho) = V rho^2, chi_e = c_ei chi_i, helium ash prescribed,
no E_r diffusion or root hysteresis (Model.root picks the branch).
"""
from dataclasses import dataclass, field, replace
import numpy as np
from scipy.linalg import solve_banded
import physics as ph
import neo

E = ph.E


@dataclass
class Machine:
    name: str
    R: float
    a: float
    B: float
    V: float | None = None
    iota0: float = 0.86
    iota1: float = 0.12            # iota = iota0 + iota1 rho^2
    eps_eff0: float = 0.01         # eps_eff(rho) = eps_eff0 * (eps_eff_shape)
    eps_eff_rho: tuple = ()        # optional table (rho, eps_eff) overriding eps_eff0
    A_i: float = 1.0               # fuel ion mass number (H = 1, DT = 2.5)
    fusion: bool = False
    f_alpha: float = 0.95
    table: object = None           # dkes.D11Table: published monoenergetic database instead of eps_eff

    def vol(self):
        return self.V if self.V else 2 * np.pi ** 2 * self.R * self.a ** 2

    def iota(self, rho):
        return self.iota0 + self.iota1 * rho ** 2

    def eps_eff(self, rho):
        if self.eps_eff_rho:
            r, e = np.array(self.eps_eff_rho).T
            return np.interp(rho, r, e)
        return self.eps_eff0 * np.ones_like(rho)


@dataclass
class Model:
    C_an: float = 1.0
    f_red: float = 4.5
    g_crit: float = 1.0
    w_crit: float = 0.15
    mu_mass: float = 0.0
    c_ei: float = 1.0               # chi_e / chi_i
    neo_on: bool = True
    f_neo: float = 1.0              # multiplier on neoclassical fluxes
    c_sqrt: float = 1.0
    c_pl: float = 0.0               # banana-plateau floor of the analytic model (unused with a DKES table)
    eps_t: float = 0.05
    T_edge: float = 0.1             # keV at rho = 1, both species
    chi_floor: float = 0.0
    root: str = "maxwell"           # ion | electron | maxwell
    kind: str = "gBg"               # gBg | gB | stiff | powerlaw | ntss, see the module docstring
    h_edge: float = 2.0             # gBg, powerlaw: chi rises by (1 + h_edge rho^4) to the edge
    g_T: float = 1.0                # critical a/L_T of the stiff variant
    stiff_T0: float = 2.0           # a/L_T - g_T at which the stiff variant equals the plain gB one


@dataclass
class Plasma:
    """Density and composition. ne(rho) callable; impurities: list of (Lz key, Z, A, n_z/n_e)."""
    ne: object
    imps: list = field(default_factory=list)
    ne_edge: float | None = None


def grid(N=40):
    rf = np.linspace(0, 1, N + 1)
    rc = 0.5 * (rf[1:] + rf[:-1])
    return rc, rf


def composition(ne, imps):
    """Impurity fractions may be scalars or arrays on the cell grid."""
    fr = lambda f: f if np.ndim(f) == 0 or len(f) == len(ne) else f[-1]
    nz = [(k, Z, A, fr(f) * ne) for k, Z, A, f in imps]
    ni = ne - sum(Z * n for _, Z, _, n in nz)
    zeff = (ni + sum(Z ** 2 * n for _, Z, _, n in nz)) / ne
    return ni, nz, zeff


def chi_an(m: Machine, mod: Model, rho, Te, Ti, aLn, aLT=None, P_heat=None, ne=None):
    """Anomalous diffusivity (m^2/s) at faces. T in keV, aLT = a/L_T, P_heat in MW, ne in m^-3."""
    F = 1 / mod.f_red + (1 - 1 / mod.f_red) * 0.5 * (1 - np.tanh((aLn - mod.g_crit) / mod.w_crit))
    shape = 1 + mod.h_edge * rho ** 4
    if mod.kind == "ntss":
        return mod.C_an * max(P_heat, 0.1) ** 0.75 / (ne / 1e20)
    if mod.kind == "powerlaw":           # same power law with the regime switch and the edge shape
        return mod.C_an * max(P_heat, 0.1) ** 0.75 / (np.sum(ne * rho) / np.sum(rho) / 1e20) * F * shape
    Tl = np.full_like(Te, np.sum(0.5 * (Te + Ti) * rho) / np.sum(rho)) if mod.kind == "gBg" else Te
    chigb = (np.maximum(Tl, 1e-3) * 1e3 * E) ** 1.5 * np.sqrt(ph.MP) / (E ** 2 * m.B ** 2 * m.a)
    chi = mod.C_an * chigb * F * m.A_i ** mod.mu_mass
    if mod.kind == "gBg":
        chi = chi * shape
    if mod.kind == "stiff" and aLT is not None:
        chi = chi * (0.05 + np.maximum(aLT - mod.g_T, 0.0) / mod.stiff_T0)
    return chi


def neo_fluxes(m: Machine, mod: Model, rf, ne_f, Te_f, Ti_f, ni_f, dne, dTe, dTi, dni, zeff_f, nimp_term_f):
    """Neoclassical Q_e, Q_i, Gamma_e, D1e, D2e, Er at faces (shape of rf)."""
    p = neo.NeoParams(m.R, m.a, m.B, m.A_i, lambda r: m.iota(r / m.a), eps_t=mod.eps_t, c_sqrt=mod.c_sqrt, table=m.table, c_pl=mod.c_pl)
    r = rf * m.a
    eps = m.eps_eff(rf)
    Er, nroots, _, _ = neo.ambipolar(r, ne_f, Te_f, ni_f, Ti_f, dne / ne_f, dTe / Te_f, dni / ni_f, dTi / Ti_f,
                                     zeff_f, nimp_term_f, p, eps, prefer=mod.root)
    Ge, Qe, (D1e, D2e, _) = neo.fluxes("e", Er, r, ne_f, Te_f, dne / ne_f, dTe / Te_f, zeff_f, p, eps)
    Gi, Qi, _ = neo.fluxes("i", Er, r, ni_f, Ti_f, dni / ni_f, dTi / Ti_f, nimp_term_f, p, eps)
    return dict(Er=Er, nroots=nroots, Qe=mod.f_neo * Qe, Qi=mod.f_neo * Qi, Ge=mod.f_neo * Ge,
                D1e=mod.f_neo * D1e, D2e=mod.f_neo * D2e)


def ecrh_profile(rc, dV, rho0, w):
    g = np.exp(-0.5 * ((rc - rho0) / w) ** 2)
    return g / np.sum(g * dV)


def sources(m: Machine, ne, Te, Ti, ni, nz, imps_full, P_aux, aux_shape, f_he_ash=None):
    """Power densities, W/m^3."""
    pe = P_aux * 1e6 * aux_shape
    pi = np.zeros_like(Te)
    out = {}
    if m.fusion:
        nD = nT = 0.5 * ni
        palpha_all = nD * nT * ph.sigmav_dt(Ti) * ph.E_ALPHA
        palpha = m.f_alpha * palpha_all
        ions = [(ni, 1, m.A_i)] + [(n, Z, A) for _, Z, A, n in nz]
        fi = np.clip(ph.stix_ion_fraction(Te, ions, ne), 0, 1)
        pe = pe + palpha * (1 - fi)
        pi = pi + palpha * fi
        out["p_alpha"], out["p_fus"] = palpha, palpha_all * ph.E_FUS / ph.E_ALPHA
    else:
        out["p_alpha"] = out["p_fus"] = np.zeros_like(Te)
    prad_b = ph.p_brems(ne, Te, ni / ne)
    prad_z = sum(ne * n * ph.Lz(k, Te) for k, _, _, n in nz) if nz else np.zeros_like(Te)
    psyn = ph.p_sync_stellaris(ne, Te, m.B, m.a, m.R) if m.fusion else np.zeros_like(Te)
    ions = [(ni, 1, m.A_i)] + [(n, Z, A) for _, Z, A, n in nz]
    pei = ph.p_ei(ne, Te, Ti, ions)
    out.update(p_brems=prad_b, p_line=prad_z, p_sync=psyn, p_ei=pei, p_aux=P_aux * 1e6 * aux_shape)
    pe = pe - prad_b - prad_z - psyn
    return pe, pi, pei, out


def _tri_solve(cdiag, G, rhs, T_edge_term):
    """Solve c_i T_i - G_{i+1/2}(T_{i+1}-T_i) + G_{i-1/2}(T_i - T_{i-1}) = rhs_i, Dirichlet edge folded in."""
    N = len(cdiag)
    Gm, Gp = G[:-1], G[1:]     # faces i-1/2, i+1/2 for cell i (G[0] = axis = 0)
    main = cdiag + Gm + Gp
    upper = -Gp[:-1]
    lower = -Gm[1:]
    ab = np.zeros((3, N))
    ab[0, 1:] = upper
    ab[1] = main
    ab[2, :-1] = lower
    b = rhs.copy()
    b[-1] += T_edge_term
    return solve_banded((1, 1), ab, b)


def solve(m: Machine, mod: Model, pl: Plasma, P_aux, aux_rho0=0.0, aux_w=0.15, N=40, t_end=None,
          Te0=None, Ti0=None, dt0=1e-3, dt_max=None, tol=2e-5, max_steps=6000, neo_every=10,
          density_solver=None, verbose=False, collapse_stop=False):
    rc, rf = grid(N)
    V = m.vol()
    a = m.a
    dV = V * (rf[1:] ** 2 - rf[:-1] ** 2)
    S = 2 * V * rf / a                  # dV/dr at faces
    dr_f = np.full(N + 1, a / N)
    dr_f[-1] = a / N / 2
    aux_shape = ecrh_profile(rc, dV, aux_rho0, aux_w)
    ne = pl.ne(rc)
    ne_edge = pl.ne_edge if pl.ne_edge is not None else float(pl.ne(np.array([1.0]))[0])
    Te = np.full(N, 1.0) if Te0 is None else Te0.copy()
    Ti = np.full(N, 1.0) if Ti0 is None else Ti0.copy()
    tE_guess = 1.0
    if dt_max is None:
        dt_max = 0.02 if not m.fusion else 0.05
    t = 0.0
    dt = dt0
    Wold = None
    neo_out = None
    chi_old = None
    P_heat_now = max(P_aux, 1.0)
    cneo = None
    for step in range(max_steps):
        if density_solver is not None and step % 20 == 0:
            density_solver.P_heat = P_heat_now
            ne = density_solver(rc, rf, Te, Ti, ne)
            ne_edge = density_solver.ne_edge
        ni, nz, zeff = composition(ne, pl.imps)
        nion = ni + sum(n for *_, n in nz)
        # face values
        def face(x, xe):
            f = np.empty(N + 1)
            f[1:-1] = 0.5 * (x[1:] + x[:-1])
            f[0] = x[0]
            f[-1] = xe
            return f
        def grad(x, xe):
            g = np.zeros(N + 1)
            g[1:-1] = (x[1:] - x[:-1]) / (a / N)
            g[-1] = (xe - x[-1]) / (a / N / 2)
            return g
        ni_e, nz_e, zeff_e = composition(np.array([ne_edge]), pl.imps)
        ne_f, Te_f, Ti_f = face(ne, ne_edge), face(Te, mod.T_edge), face(Ti, mod.T_edge)
        ni_f = face(ni, ni_e[0])
        nion_f = face(nion, ni_e[0] + sum(n[0] for *_, n in nz_e))
        dne, dTe, dTi, dni = grad(ne, ne_edge), grad(Te, mod.T_edge), grad(Ti, mod.T_edge), grad(ni, ni_e[0])
        aLn = np.where(ne_f > 0, -a * dne / ne_f, 0.0)
        aLT = np.where(Ti_f > 0, -a * dTi / Ti_f, 0.0)
        chi_new = chi_an(m, mod, rf, Te_f, Ti_f, aLn, aLT, P_heat_now, ne_f)
        chi = chi_new if chi_old is None else 0.7 * chi_old + 0.3 * chi_new
        chi_old = chi
        chi_e = mod.c_ei * chi + mod.chi_floor
        chi_i = chi + mod.chi_floor
        if mod.neo_on and (neo_out is None or step % neo_every == 0):
            zeff_f = face(zeff, zeff_e[0])
            imp_i = face(sum(Z ** 2 * n for _, Z, _, n in nz) / ni if nz else np.zeros(N),
                         (sum(Z ** 2 * n[0] for _, Z, _, n in nz_e) / ni_e[0]) if nz_e else 0.0)
            sl = slice(1, None)
            neo_out = neo_fluxes(m, mod, rf[sl], ne_f[sl], Te_f[sl], Ti_f[sl], ni_f[sl], dne[sl], dTe[sl],
                                 dTi[sl], dni[sl], zeff_f[sl], imp_i[sl])
        if mod.neo_on:
            ce = np.zeros(N + 1); ci = np.zeros(N + 1)
            ce[1:] = np.maximum(neo_out["Qe"], 0) / (ne_f[1:] * np.maximum(-dTe[1:], 1e-3) * 1e3 * E)
            ci[1:] = np.maximum(neo_out["Qi"], 0) / (ni_f[1:] * np.maximum(-dTi[1:], 1e-3) * 1e3 * E)
            if step % neo_every == 0:
                new = np.array([np.minimum(ce, 50.0), np.minimum(ci, 50.0)])
                cneo = new if cneo is None else 0.5 * (cneo + new)     # under-relaxed: root jumps
            chi_neo_e, chi_neo_i = cneo
        else:
            chi_neo_e = chi_neo_i = np.zeros(N + 1)
        pe, pi, pei, src = sources(m, ne, Te, Ti, ni, nz, pl.imps, P_aux, aux_shape)
        P_heat_now = float(np.sum((pe + pi) * dV)) / 1e6
        # exchange implicit in the own species: pei = k (Te - Ti)
        k = pei / np.where(np.abs(Te - Ti) > 1e-6, (Te - Ti), 1e-6)
        k = np.where(np.isfinite(k) & (k > 0), k, 0.0)
        kk = k / (1e3 * E)                      # (W/m^3)/keV -> keV/(m^3 s keV)
        Ge = S * ne_f * (chi_e + chi_neo_e) / dr_f
        Gi = S * nion_f * (chi_i + chi_neo_i) / dr_f
        Ge[0] = Gi[0] = 0.0
        ce_ = 1.5 * ne * dV / dt
        ci_ = 1.5 * nion * dV / dt
        # sources() returns pe without the exchange term, so the electron equation gets only the implicit
        # -k (Te_new - Ti) below and the ions +k (Te_new - Ti): energy-conserving. (Round-3 review fix: the
        # earlier `pe + pei` added +pei to the electrons as well, creating P_ei of energy when Te > Ti.)
        pe_nx = pe
        rhs_e = ce_ * Te + pe_nx / (1e3 * E) * dV + kk * dV * Ti
        Te_new = _tri_solve(ce_ + kk * dV, Ge, rhs_e, Ge[-1] * mod.T_edge)
        rhs_i = ci_ * Ti + pi / (1e3 * E) * dV + kk * dV * Te_new
        Ti_new = _tri_solve(ci_ + kk * dV, Gi, rhs_i, Gi[-1] * mod.T_edge)
        Te_new = np.clip(Te_new, 0.02, 80.0)
        Ti_new = np.clip(Ti_new, 0.02, 80.0)
        rel = max(np.max(np.abs(Te_new - Te) / Te), np.max(np.abs(Ti_new - Ti) / Ti)) / dt
        Te, Ti = 0.5 * (Te + Te_new) if rel * dt > 0.3 else Te_new, 0.5 * (Ti + Ti_new) if rel * dt > 0.3 else Ti_new
        t += dt
        dt = min(dt * 1.15, dt_max) if rel * dt < 0.05 else max(dt * 0.5, 1e-5)
        if verbose and step % 100 == 0:
            print(step, t, dt, rel, Te[0], Ti[0])
        if rel < tol and t > 0.2:
            break
        if collapse_stop and t > 5.0 and np.min(Te[: int(0.9 * N)]) < 0.05:
            break                                # radiative collapse inside rho 0.9: stop, flagged below
    # diagnostics
    ni, nz, zeff = composition(ne, pl.imps)
    nion = ni + sum(n for *_, n in nz)
    pe, pi, pei, src = sources(m, ne, Te, Ti, ni, nz, pl.imps, P_aux, aux_shape)
    W = 1.5 * np.sum((ne * Te + nion * Ti) * 1e3 * E * dV)
    # global power balance: heat conducted through the edge face (e, i) against the net volume sources
    P_cond_e = float(Ge[-1] * (Te[-1] - mod.T_edge)) * 1e3 * E / 1e6
    P_cond_i = float(Gi[-1] * (Ti[-1] - mod.T_edge)) * 1e3 * E / 1e6
    P_src_net = float(np.sum((pe + pi) * dV)) / 1e6
    vol_int = lambda x: float(np.sum(x * dV)) / 1e6
    P_alpha = vol_int(src["p_alpha"])
    P_fus = vol_int(src["p_fus"])
    P_rad = vol_int(src["p_brems"] + src["p_line"] + src["p_sync"])
    P_abs = P_aux + P_alpha
    nline = float(np.mean(np.interp(np.linspace(0, 1, 201), rc, ne)))
    vol_avg = lambda x: float(np.sum(x * dV) / V)
    ne_avg = vol_avg(ne)
    beta = 2 * ph.MU0 * (W / 1.5 / V) / m.B ** 2
    iota23 = m.iota(2 / 3)
    out = dict(
        converged=bool(rel < tol), collapsed=bool(np.min(Te[: int(0.9 * N)]) < 0.05), steps=step + 1, t=t, rel=float(rel),
        W_MJ=W / 1e6, P_aux=P_aux, P_alpha=P_alpha, P_fus=P_fus, P_rad=P_rad,
        P_brems=vol_int(src["p_brems"]), P_line=vol_int(src["p_line"]), P_sync=vol_int(src["p_sync"]),
        P_abs=P_abs, P_net_heat=P_abs - P_rad,
        ne_line=nline, ne_avg=ne_avg, ne0=float(ne[0]), Te0=float(Te[0]), Ti0=float(Ti[0]),
        Zeff=vol_avg(zeff), beta=beta, iota23=iota23,
        P_cond_e=P_cond_e, P_cond_i=P_cond_i, P_src_net=P_src_net, P_exch=vol_int(src["p_ei"]),
        balance_rel=(P_cond_e + P_cond_i) / P_src_net - 1 if P_src_net > 0 else float("nan"),
    )
    tau_abs = W / 1e6 / P_abs if P_abs > 0 else np.nan
    tau_net = W / 1e6 / (P_abs - P_rad) if P_abs - P_rad > 0 else np.nan
    out["tau_E_abs"] = tau_abs
    out["tau_E_net"] = tau_net
    out["tau_iss04_abs"] = ph.tau_iss04(m.a, m.R, nline, m.B, P_abs, iota23)
    out["tau_iss04_net"] = ph.tau_iss04(m.a, m.R, nline, m.B, max(P_abs - P_rad, 1e-3), iota23)
    out["f_ren_abs"] = tau_abs / out["tau_iss04_abs"]
    out["f_ren_net"] = tau_net / out["tau_iss04_net"]
    out["nTtau"] = float(ne[0] / 1e20 * Ti[0] * tau_abs)
    # neoclassical share of the conducted power at each face
    if mod.neo_on and neo_out is not None:
        Qn = (neo_out["Qe"] + neo_out["Qi"]) * S[1:] / 1e6
        Pin = np.cumsum((pe + pi) * dV) / 1e6
        out["P_neo_frac_max"] = float(np.max((Qn / np.maximum(Pin, 1e-6))[N // 4:3 * N // 4]))
        out["neo_share"] = (Qn / np.maximum(Pin, 1e-6)).tolist()
        out["Er_kVm"] = (neo_out["Er"] / 1e3).tolist()
        out["neo_nroots"] = neo_out["nroots"].tolist()
    out["rho"] = rc.tolist()
    out["rho_f"] = rf[1:].tolist()
    out["Te"], out["Ti"], out["ne"] = Te.tolist(), Ti.tolist(), ne.tolist()
    out["chi_an_f"] = chi[1:].tolist()
    out["chi_neo_e_f"], out["chi_neo_i_f"] = chi_neo_e[1:].tolist(), chi_neo_i[1:].tolist()
    out["_state"] = (Te, Ti, ne)
    return out


class PelletDensity:
    """Steady density from a pellet source: Gamma S = int s dV, Gamma = -D n' + V n with
    D = D1e_neo + f_D chi_an and V the neoclassical electron convection at the ambipolar E_r
    (V = -(D1e (E_r/T_e - 1.5 T_e'/T_e) + D2e T_e'/T_e)), plus an optional anomalous pinch
    V_an = -c_pinch D_an / a [A]. Target volume average <n_e>; n_edge = f_edge <n_e>."""

    def __init__(self, m, mod, imps, n_avg, f_edge=0.4, rho_dep=0.85, w_dep=0.05, f_D=1.0, c_pinch=0.0):
        self.m, self.mod, self.imps = m, mod, imps
        self.n_avg, self.f_edge, self.rho_dep, self.w_dep, self.f_D, self.c_pinch = n_avg, f_edge, rho_dep, w_dep, f_D, c_pinch
        self.ne_edge = f_edge * n_avg
        self.S0 = None

    def __call__(self, rc, rf, Te, Ti, ne):
        m, mod = self.m, self.mod
        N = len(rc); a = m.a; V = m.vol()
        dV = V * (rf[1:] ** 2 - rf[:-1] ** 2)
        S = 2 * V * rf / a
        src = np.exp(-0.5 * ((rc - self.rho_dep) / self.w_dep) ** 2)
        src = src / np.sum(src * dV)               # per unit total rate
        cum = np.concatenate([[0], np.cumsum(src * dV)])   # at faces
        ne_edge = self.ne_edge
        Te_f = np.concatenate([0.5 * (Te[1:] + Te[:-1]), [mod.T_edge]])
        Ti_f = np.concatenate([0.5 * (Ti[1:] + Ti[:-1]), [mod.T_edge]])
        ne_f = np.concatenate([0.5 * (ne[1:] + ne[:-1]), [ne_edge]])
        dx = np.full(N, a / N); dx[-1] = a / N / 2
        dTe = np.concatenate([(Te[1:] - Te[:-1]), [mod.T_edge - Te[-1]]]) / dx
        dTi = np.concatenate([(Ti[1:] - Ti[:-1]), [mod.T_edge - Ti[-1]]]) / dx
        dne = np.concatenate([(ne[1:] - ne[:-1]), [ne_edge - ne[-1]]]) / dx
        ni_f, nz_f, zf = composition(ne_f, self.imps)
        imp_i = sum(Z ** 2 * n for _, Z, _, n in nz_f) / ni_f if nz_f else np.zeros_like(ne_f)
        dni = dne * ni_f / ne_f
        aLn = -a * dne / ne_f
        D_an = self.f_D * chi_an(m, mod, rf[1:], Te_f, Ti_f, aLn, -a * dTi / Ti_f, self.P_heat, ne_f)
        if mod.neo_on:
            no = neo_fluxes(m, mod, rf[1:], ne_f, Te_f, Ti_f, ni_f, dne, dTe, dTi, dni, zf, imp_i)
            D1, D2, Er = no["D1e"], no["D2e"], no["Er"]
            Vn = -(D1 * (Er / (Te_f * 1e3) - 1.5 * dTe / Te_f) + D2 * dTe / Te_f)
        else:
            D1 = np.zeros(N); Vn = np.zeros(N)
        D = D_an + D1
        Vtot = Vn - self.c_pinch * D_an / a
        # integrate inward: n_i from n_{i+1}; faces index j = i+1 between cell i and i+1, last face = edge
        def integrate(n_edge, S0):
            n = np.zeros(N)
            Gam = S0 * cum[1:] / np.maximum(S[1:], 1e-12)
            nn = n_edge
            for i in range(N - 1, -1, -1):
                d = D[i] / dx[i]; v = Vtot[i]
                n[i] = (Gam[i] + nn * (d - 0.5 * v)) / (d + 0.5 * v)
                nn = n[i]
            return n
        u = integrate(1.0, 0.0)
        w = integrate(0.0, 1.0)
        vavg = lambda x: np.sum(x * dV) / V
        S0 = (self.n_avg - ne_edge * vavg(u)) / vavg(w)
        self.S0 = max(S0, 0.0)
        if S0 < 0:   # pinch alone overshoots: lower edge density instead
            self.ne_edge = self.n_avg / vavg(u)
            ne_edge = self.ne_edge
        n = ne_edge * u + self.S0 * w
        return np.maximum(n, 0.05 * self.n_avg)
