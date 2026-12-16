"""(a) Tandem-mirror plugs on modern HTS: thermal-barrier plug re-costed, RF ponderomotive plug costed.

Decisive calculation: Q_eng of a thermal-barrier tandem mirror versus central-cell length L_c,
central field B_c and choke field B_ch (17-25 T), with the end-cell (plug) cost scaled from the
MINIMARS design point (the only published thermal-barrier reactor with compact end cells), and a
plug-physics penalty f_phys for the 100x extrapolation from experiments.

Scalings (derived in README section a):
  n_c      = beta_c B_c^2 / (2 mu0 * 2 T)                       fixed T_i = T_e = T
  P_fus    = C_cal n_c^2/4 <sv> E_DT pi a^2 L_c                 C_cal from the MINIMARS benchmark
  V_p      ~ a^2 (B_c/B_p) L_p,  L_p ~ 1/B_p (sloshing-ion adiabaticity),  B_p = B_ch / R_p
  n_p      ~ n_c R_p^-nu       (nu = 1: passing density at the barrier ~ 1/R_p; nu = 0 optimistic)
  P_endcell, P_trap ~ n_p^2 V_p  ->  ~ n_c^2 B_c R_p^(2-2 nu) / B_ch^2      times f_phys

Revision after review (REVIEW.md):
  * MINIMARS choke is 26 T (18 T SC + 8 T Cu insert), so R_p0 = 26/1.98 = 13.13 (was 24 T, 12.1).
  * Alpha heating is reduced by (i) exact first-orbit loss in the diamagnetic well (canonical angular
    momentum, straight cylinder), (ii) the central-cell loss cone at the local field, (iii) an assumed
    extra transport loss f_ax (0, 0.1, 0.2) for non-axisymmetric end cells. Lost alpha power is heat.
  * Site load: 'footprint' (lab P_site_ref 70.6 MW scaled by plan area against EU-DEMO, default),
    'fixed70' (70.6 MW flat) and 'per_length' (old 10 MW per 50 m) all run; the B_c grid now starts
    at 1.0 T so the optimum is not on the grid edge.
"""
import math
import numpy as np
from r2_common import *

# ---------------------------------------------------------------- MINIMARS design point [X]
# Perkins et al. UCRL-92631 (1985), https://www.osti.gov/servlets/purl/6072665 (opened), Table 1 and text.
# Choke: "The 26 T choke coil consists of an outer superconducting coil (~18 T) and a normal conducting
# insert coil (~8 T)" (Table 1: choke coil field 26 T).
MM = dict(P_fus=1219.0, P_net=600.0, f_recirc=0.187, Q=38.5, L_c=82.0, a=0.5, B_c=2.67, beta=0.6,
          B_ch=26.0, B_p=1.98, beta_p=0.17, P_NB=7.76, P_EC=31.8, phi_c=132.0, phi_e=146.0, L_p=8.0,
          f_end=0.20, eta_end=0.68, wall=2.70)
R_P0 = MM["B_ch"] / MM["B_p"]   # 13.13
T_REF = 30.0          # keV, assumed central-cell T_i = T_e [A] (scan 20-40 in sensitivity)

# ---------------------------------------------------------------- alpha losses [N]
M_ALPHA = 6.6446573e-27
R_WALL_GAP = 0.2      # m, first wall at a + 0.2 [A, 0.1-0.4 in the sensitivity]
_ALPHA_CACHE = {}


def alpha_losses(B_c, B_ch, beta=0.6, a=0.5, gap=R_WALL_GAP, N=40000, seed=7, uniform=False):
    """Prompt alpha losses at the central-cell midplane of a straight, axisymmetric solenoid with a
    diamagnetic well B(r) = B_c sqrt(1 - beta (1 - r^2/a^2)) for r < a, B_c outside.
    Exact first orbit: P_theta = m r v_theta + q Psi(r), Psi = int_0^r B r' dr', v_perp conserved;
    the orbit reaches radius r iff (P_theta - q Psi(r))^2 <= (m r v_perp)^2 holds on the whole
    interval between birth radius and r. Lost if it reaches the wall at a + gap.
    Loss cone (for orbits not lost to the wall): isotropic birth, mu conserved, reflected iff
    sin^2(pitch) >= B_local/B_ch.  Birth profile ~ (1 - r^2/a^2)^2 (n^2 at parabolic n)."""
    key = (round(B_c, 6), round(B_ch, 6), beta, a, gap, N, seed, uniform)
    if key in _ALPHA_CACHE:
        return _ALPHA_CACHE[key]
    rng = np.random.default_rng(seed)
    U = rng.random(N)
    r0 = a * np.sqrt(1 - (1 - U) ** (1 / 3))
    mu = rng.uniform(-1, 1, N)                      # cos(pitch)
    ph = rng.uniform(0, 2 * math.pi, N)              # gyrophase
    v = math.sqrt(2 * E_ALPHA / M_ALPHA)
    vperp = v * np.sqrt(1 - mu ** 2)
    q = 2 * e
    r_w = a + gap
    rg = np.linspace(0.0, r_w, 1401)
    Bg = np.where(rg < a, B_c * np.sqrt(1 - beta * (1 - np.minimum(rg, a) ** 2 / a ** 2)), B_c)
    if uniform:
        Bg = np.full_like(rg, B_c)
    Psi = np.concatenate(([0.0], np.cumsum(0.5 * (Bg[1:] * rg[1:] + Bg[:-1] * rg[:-1]) * np.diff(rg))))
    B0 = np.interp(r0, rg, Bg)
    Psi0 = np.interp(r0, rg, Psi)
    # velocity at birth: gyration about +z for q>0 is clockwise; any phase is sampled, so the sign is moot
    v_theta = vperp * np.cos(ph)
    P = M_ALPHA * r0 * v_theta + q * Psi0
    lost = np.zeros(N, bool)
    chunk = 4000
    for i in range(0, N, chunk):
        sl = slice(i, i + chunk)
        g = (P[sl, None] - q * Psi[None, :]) ** 2 - (M_ALPHA * rg[None, :] * vperp[sl, None]) ** 2
        outside = rg[None, :] >= r0[sl, None]          # only radii outward of the birth point matter
        blocked = (g > 0) & outside
        lost[sl] = ~blocked.any(axis=1)                 # no turning point before the wall
    Bloc = B0
    in_cone = (~lost) & (1 - mu ** 2 < Bloc / B_ch)
    res = dict(f_first_orbit=float(lost.mean()), f_loss_cone=float(in_cone.mean()),
               f_prompt=float(lost.mean() + in_cone.mean()))
    _ALPHA_CACHE[key] = res
    return res


def alpha_geometric_uniform(B_c, a=0.5, gap=R_WALL_GAP, N=40000, seed=7):
    """Check of alpha_losses: in a uniform field the first-orbit test reduces to |gc| + rho > r_wall."""
    rng = np.random.default_rng(seed)
    U = rng.random(N)
    r0 = a * np.sqrt(1 - (1 - U) ** (1 / 3))
    mu = rng.uniform(-1, 1, N)
    ph = rng.uniform(0, 2 * math.pi, N)
    rho = M_ALPHA * math.sqrt(2 * E_ALPHA / M_ALPHA) * np.sqrt(1 - mu ** 2) / (2 * e * B_c)
    gx, gy = r0 + rho * np.cos(ph), rho * np.sin(ph)
    return float(np.mean(np.hypot(gx, gy) + rho >= a + gap))


# ---------------------------------------------------------------- site load options
P_SITE_REF, R0_SITE_REF, A_DEMO = 70.6, 8.94, 2.88    # reactor/plant.py P_site_ref, R0_site_ref; EU-DEMO minor radius
SITE_B = 3.0          # m, radial build outside the first wall (blanket, shield, coil, access) [A, 2-5]


def site_load(L_tot, a, mode="footprint", b=SITE_B):
    """Fixed site electric load (MW).  'footprint': the lab's 70.6 MW (EU-DEMO, R0 8.94 m) scaled by
    plan area, A_DEMO = pi (R0 + a0 + b)^2, mirror A = L_tot * 2 (a + gap + b).  This is what the lab's
    (R0/8.94)^2 rule means for a non-toroidal machine.  'fixed70': 70.6 MW flat (reviewer's bound).
    'per_length': the round-1 rule of 10 MW per 50 m (lenient).  'none': 0 (MINIMARS-era check only)."""
    if mode == "footprint":
        A_ref = math.pi * (R0_SITE_REF + A_DEMO + b) ** 2
        return P_SITE_REF * L_tot * 2 * (a + R_WALL_GAP + b) / A_ref
    if mode == "fixed70":
        return P_SITE_REF
    if mode == "per_length":
        return 10.0 * L_tot / 50.0
    if mode == "none":
        return 0.0
    raise ValueError(mode)

# lab efficiencies (reactor/plant.py Assumptions, tagged [E] there)
ETA_NBI, ETA_ECRH = 0.25, 0.35


def central(B_c, L_c, a, beta, T=T_REF, C_cal=1.0):
    p = beta * B_c ** 2 / (2 * mu0)
    n = p / (2 * T * 1e3 * e)
    V = math.pi * a ** 2 * L_c
    P_fus = C_cal * n ** 2 / 4 * sigv(T) * E_DT * V / 1e6
    return n, V, P_fus


def pastukhov_tau(n, T, phi_kV, R):
    X = phi_kV / T
    G = 0.5 * (2 * R + 1) / (2 * R) * math.log(4 * R + 2)     # [A] order-unity Pastukhov factor, +-2x
    return math.sqrt(math.pi) / 2 * tau_ii(n, T) * G * X * math.exp(X) / (1 + 1 / (2 * X))


def axial_loss(n, V, T, phi_c, phi_e, R):
    tau = pastukhov_tau(n, T, phi_c, R)
    E_pair = (phi_c + T + phi_e + T) * 1e3 * e
    return n * V / tau * E_pair / 1e6, tau


# calibrate C_cal so the benchmark reproduces the published fusion power
n0, V0, Pf_flat = central(MM["B_c"], MM["L_c"], MM["a"], MM["beta"])
C_CAL = MM["P_fus"] / Pf_flat
P_alpha0 = 0.2 * MM["P_fus"]
P_ax0, tau0 = axial_loss(n0, V0, T_REF, MM["phi_c"], MM["phi_e"], MM["B_ch"] / MM["B_c"])
P_br0 = C_CAL * brems(n0, T_REF) * V0 / 1e6
# MINIMARS is designed at marginal central-cell ignition against end-cell trapped-ion pumping
# ("the central cell must be of sufficient length such that energy deposited by the energetic alpha
# particles ... makes good the energy loss due to the pumping of trapped ions") [X, interpretation].
# The alpha power that heats is the one after the same prompt-loss model used for every other point,
# so the calibration of P_trap0 is self-consistent (MINIMARS: "nearly all the 3.5 MeV fusion alpha
# particles are born mirror trapped in the central cell").
ALPHA0 = alpha_losses(MM["B_c"], MM["B_ch"], MM["beta"], MM["a"])
P_trap0 = P_alpha0 * (1 - ALPHA0["f_prompt"]) - P_ax0 - P_br0
P_EC_abs0 = MM["P_NB"] + MM["P_EC"]


def plug_scale(n_c, B_c, B_ch, R_p, nu):
    """End-cell cost relative to MINIMARS, from n_p^2 V_p."""
    R_p0 = MM["B_ch"] / MM["B_p"]
    np_rel = (n_c / n0) * (R_p / R_p0) ** (-nu)
    B_p = B_ch / R_p
    Vp_rel = (B_c / MM["B_c"]) * (MM["B_p"] / B_p) ** 2          # a^2 fixed by flux: a_p^2 ~ a_c^2 B_c/B_p ; L_p ~ 1/B_p
    beta_p = MM["beta_p"] * np_rel * (MM["B_p"] / B_p) ** 2          # plug pressure ~ n_p at fixed plug temperatures
    # sloshing-ion / hot-electron confinement in a plug mirror scales ~ log(R_p) (classical mirror n tau ~ log R) [A]
    pen = math.log(R_p0) / math.log(R_p)
    return np_rel ** 2 * Vp_rel * pen, beta_p, B_p


def machine(L_c, B_c, B_ch=25.0, R_p=None, nu=1.0, f_phys=1.0, a=0.5, beta=0.6, T=T_REF,
            eta_nbi=ETA_NBI, eta_ecrh=ETA_ECRH, eta_end=MM["eta_end"], site="footprint", site_b=SITE_B,
            f_ax=0.0, alpha=True, gap=R_WALL_GAP):
    R_p = R_p if R_p is not None else R_P0
    n, V, P_fus = central(B_c, L_c, a, beta, T, C_CAL)
    P_alpha_tot = 0.2 * P_fus
    al = alpha_losses(B_c, B_ch, beta, a, gap) if alpha else dict(f_first_orbit=0.0, f_loss_cone=0.0, f_prompt=0.0)
    f_alpha_lost = al["f_prompt"] + f_ax * (1 - al["f_prompt"])
    P_alpha = P_alpha_tot * (1 - f_alpha_lost)          # heating alpha power
    P_alpha_lost = P_alpha_tot - P_alpha                # lands on the first wall / end wall as heat
    s, beta_p, B_p = plug_scale(n, B_c, B_ch, R_p, nu)
    # the Pastukhov term needs the same potentials; scale phi with T
    P_ax, tau = axial_loss(n, V, T, MM["phi_c"] * T / T_REF, MM["phi_e"] * T / T_REF, B_ch / B_c)
    P_br = C_CAL * brems(n, T) * V / 1e6
    P_trap = P_trap0 * s * f_phys
    P_ec = P_EC_abs0 * s * f_phys                                   # absorbed NB + ECRH in the end cells
    P_cc = max(0.0, P_trap + P_ax + P_br - P_alpha)                 # central-cell NBI if not ignited
    P_abs = P_ec + P_cc
    # electric draw of plug and heating systems, MINIMARS NB/ECRH split
    fNB = MM["P_NB"] / P_EC_abs0
    P_hcd_el = P_ec * (fNB / eta_nbi + (1 - fNB) / eta_ecrh) + P_cc / eta_nbi
    # end power: alphas + absorbed heating leave through the ends (radial halo + direct converter)
    P_end = P_alpha + P_abs - P_br
    L_tot = L_c + 2 * (MM["L_p"] * (MM["B_p"] / B_p) + 10.0)      # end cell + converter tank ~10 m [A]
    P_site = site_load(L_tot, a, site, site_b)
    led = generic_ledger(P_fus, P_th_extra=P_br + P_alpha_lost, P_hcd_el=P_hcd_el, P_dc_el=eta_end * P_end,
                         P_cryo=3.0 * L_tot / 124.0, P_site_fixed=P_site, R_size=1.0)
    return dict(L_c=L_c, B_c=B_c, B_ch=B_ch, R_p=R_p, B_p=B_p, nu=nu, f_phys=f_phys, a=a, beta=beta, T=T,
                site=site, P_site=P_site, f_ax=f_ax, f_alpha_first_orbit=al["f_first_orbit"],
                f_alpha_loss_cone=al["f_loss_cone"], f_alpha_lost=f_alpha_lost,
                n_c=n, P_fus=P_fus, P_alpha=P_alpha, P_trap=P_trap, P_ax=P_ax, tau_ax=tau, P_brem=P_br,
                P_endcell_abs=P_ec, P_cc_heat=P_cc, ignited=P_cc == 0.0, beta_p=beta_p,
                P_hcd_el=P_hcd_el, L_total=L_tot, wall_load=0.8 * P_fus / (2 * math.pi * (a + 0.2) * L_c),
                **led)


def benchmark():
    m = machine(MM["L_c"], MM["B_c"], B_ch=MM["B_ch"])
    # MINIMARS published plant numbers
    P_gross_pub = MM["P_net"] / (1 - MM["f_recirc"])
    pub = dict(P_gross=P_gross_pub, P_recirc=P_gross_pub - MM["P_net"], Q_eng=1 / MM["f_recirc"],
               P_end_to_DC=MM["f_end"] * (MM["P_fus"] + P_EC_abs0))
    by_site = {s: machine(MM["L_c"], MM["B_c"], B_ch=MM["B_ch"], site=s)["Q_eng"]
               for s in ("footprint", "fixed70", "per_length")}
    # same ledger with the efficiencies that close MINIMARS' own recirculating fraction, no site load
    m_pub = machine(MM["L_c"], MM["B_c"], B_ch=MM["B_ch"], eta_nbi=0.6, eta_ecrh=0.6, site="none")
    return dict(B_ch_MM=MM["B_ch"], R_p0=R_P0, C_cal=C_CAL, n_c=n0, tau_axial=tau0, P_axial=P_ax0, P_brem=P_br0,
                P_trap0=P_trap0, alpha_prompt_MM=ALPHA0,
                axial_share_of_alpha=P_ax0 / P_alpha0, published=pub,
                model_lab_efficiencies=dict(P_gross=m["P_gross"], P_recirc=m["P_recirc"], Q_eng=m["Q_eng"],
                                            P_site=m["P_site"], L_total=m["L_total"],
                                            P_end=m["P_alpha"] + m["P_endcell_abs"] - m["P_brem"]),
                model_lab_efficiencies_by_site=by_site,
                model_optimistic_efficiencies_0p6=dict(Q_eng=m_pub["Q_eng"], P_recirc=m_pub["P_recirc"]),
                note="C_cal absorbs profile and T uncertainty; it is fitted to P_fus = 1219 MW.")


L_GRID = (10, 15, 20, 25, 30, 40, 50, 60, 70, 82, 100, 120, 160, 200)
BC_GRID = (1.0, 1.25, 1.5, 2.0, 2.67, 3.5, 5.0)
BCH_LIST = (17.0, 20.0, 25.0, 26.0)
RP_CASES = ((1.0, R_P0), (1.0, 6.0), (1.0, 3.0), (0.0, 6.0), (0.0, 3.0))
SITES = ("footprint", "fixed70", "per_length")
F_AX = (0.0, 0.1, 0.2)
CSV_KEYS = ("site", "f_ax", "B_ch", "nu", "R_p", "f_phys", "B_c", "L_c", "L_total", "P_fus", "f_alpha_first_orbit",
            "f_alpha_loss_cone", "f_alpha_lost", "P_alpha", "P_trap", "P_endcell_abs", "P_cc_heat", "ignited",
            "beta_p", "P_site", "P_gross", "P_recirc", "P_net", "Q_eng")


def scan(sites=SITES, f_axs=F_AX):
    rows = []
    for site in sites:
        for f_ax in f_axs:
            for B_ch in BCH_LIST:
                for nu, R_p in RP_CASES:
                    for B_c in BC_GRID:
                        if B_ch / B_c < 3.0:        # central-cell mirror ratio floor [A]
                            continue
                        for f_phys in (1.0, 3.0, 10.0):
                            for L_c in L_GRID:
                                rows.append(machine(L_c, B_c, B_ch, R_p, nu, f_phys, site=site, f_ax=f_ax))
    return rows


def best(rows, **cond):
    sel = [r for r in rows if all((r[k] == v) if isinstance(v, str) else abs(r[k] - v) < 1e-9
                                  for k, v in cond.items()) and r["beta_p"] <= 0.5]
    return sel


def min_length_for(rows, Qtarget, **cond):
    """shortest total machine reaching Q_eng >= Qtarget under the conditions (ties: lower P_fus)."""
    sel = [r for r in best(rows, **cond) if r["Q_eng"] >= Qtarget]
    return min(sel, key=lambda r: (r["L_total"], r["P_fus"])) if sel else None


def brief(r):
    return None if r is None else dict(L_c=r["L_c"], B_c=r["B_c"], L_total=r["L_total"], P_fus=r["P_fus"],
                                       P_net=r["P_net"], Q_eng=r["Q_eng"], ignited=r["ignited"], beta_p=r["beta_p"],
                                       f_alpha_lost=r["f_alpha_lost"], P_site=r["P_site"])


def headline(rows):
    head = []
    for site in SITES:
        for f_ax in F_AX:
            for B_ch in BCH_LIST:
                for nu, R_p in RP_CASES:
                    for f_phys in (1.0, 3.0, 10.0):
                        cond = dict(site=site, f_ax=f_ax, B_ch=B_ch, nu=nu, R_p=R_p, f_phys=f_phys)
                        rec = dict(cond)
                        for Qt in (1.0, 2.0):
                            rec[f"Q{Qt:.0f}"] = brief(min_length_for(rows, Qt, **cond))
                        cand = best(rows, **cond)
                        bq = max(cand, key=lambda r: r["Q_eng"])
                        rec["Qmax"] = dict(Q_eng=bq["Q_eng"], L_c=bq["L_c"], B_c=bq["B_c"], P_fus=bq["P_fus"])
                        if rec["Q1"] is not None:
                            # Q_eng against B_c at the Q>=1 length: is the optimum inside the B_c grid?
                            prof = {r["B_c"]: r["Q_eng"] for r in cand if r["L_c"] == rec["Q1"]["L_c"]}
                            bb = max(prof, key=prof.get)
                            rec["Q_vs_Bc_at_Q1_length"] = prof
                            rec["Bc_opt_interior"] = min(prof) < bb < max(prof)
                        head.append(rec)
    return head


def sensitivity():
    """Headline case (25 T, nu 1, R_p0, f_phys 1, footprint site, f_ax 0): wall gap, site radial build,
    temperature. Shortest Q_eng >= 1 machine for each."""
    out = {}
    def shortest(**kw):
        best_r = None
        for L_c in L_GRID:
            for B_c in BC_GRID:
                if 25.0 / B_c < 3:
                    continue
                r = machine(L_c, B_c, 25.0, R_P0, 1.0, 1.0, **kw)
                if r["beta_p"] <= 0.5 and r["Q_eng"] >= 1 and (best_r is None or (r["L_total"], r["P_fus"]) < (best_r["L_total"], best_r["P_fus"])):
                    best_r = r
        return brief(best_r)
    for b in (2.0, 3.0, 5.0):
        out[f"site_b_{b:g}m"] = shortest(site_b=b)
    for g in (0.1, 0.2, 0.4):
        out[f"wall_gap_{g:g}m"] = shortest(gap=g)
    for T in (20.0, 25.0, 30.0, 35.0, 40.0):
        out[f"T_{T:g}keV"] = shortest(T=T)
    out["no_alpha_loss"] = shortest(alpha=False)
    return out


# ---------------------------------------------------------------- RF ponderomotive plug
def ponderomotive(B_rf=20.0, Phi_kV=132.0, delta=0.1, Qcav=1e4, n=None, Te=30.0, a_c=0.5, B_c=2.67,
                  L_rf=1.0, vac_factor=3.0, mu=2.5, T_i=T_REF, boltzmann=True):
    """Power to hold a ponderomotive barrier Phi for D-T ions near ion cyclotron resonance.
    Phi = q^2 E^2 / (4 m omega (omega - Omega)),  delta = (omega - Omega)/omega.
    Losses: cavity wall loss omega U / Qcav on a field volume vac_factor x plasma volume,
    and ion-electron friction on the coherent quiver motion: P/V = n nu_s m v_q^2 = 2 n nu_s (2 Phi/delta)."""
    m = mu * amu
    Om = e * B_rf / m
    om = Om / (1 - delta)
    E2 = 4 * m * om ** 2 * delta * Phi_kV * 1e3 * e / e ** 2
    E = math.sqrt(E2)
    n = n if n is not None else n0
    a_rf2 = a_c ** 2 * B_c / B_rf
    Vp = math.pi * a_rf2 * L_rf
    U = eps0 * E2 / 2 * Vp * vac_factor
    P_wall = om * U / Qcav
    nu_s = 1 / tau_slow_e(n, Te, mu)
    quiver = 2 * Phi_kV * 1e3 * e / delta                 # m v_q^2 / 2 per ion, J
    P_abs = n * Vp * nu_s * 2 * quiver
    # ions climbing the ramp thin out as exp(-e Phi(z)/T); for a linear ramp the n^2-weighted average of
    # n^2 Phi over the ramp, relative to n0^2 Phi_max, is (T/2Phi)^2 [N]. boltzmann=False is the pessimistic bound.
    f_den = (T_i / (2 * Phi_kV)) ** 2 if boltzmann else 1.0
    P_abs *= f_den
    # Kilpatrick vacuum breakdown field at this frequency (f_MHz = 1.64 E^2 exp(-8.5/E)) for comparison
    fM = om / 2 / math.pi / 1e6
    Ek = 1.0
    for _ in range(200):
        Ek = math.sqrt(fM / 1.64 / math.exp(-8.5 / Ek))
    return dict(B_rf=B_rf, delta=delta, Qcav=Qcav, boltzmann=boltzmann, E_over_Kilpatrick=E / 1e6 / Ek, E_MV_m=E / 1e6, quiver_keV=quiver / e / 1e3,
                f_MHz=om / 2 / math.pi / 1e6, V_plasma=Vp, P_wall_MW=P_wall / 1e6, P_abs_MW=P_abs / 1e6,
                P_total_MW_per_end=(P_wall + P_abs) / 1e6)


def ponder_scan():
    rows = []
    for B_rf in (10.0, 17.0, 25.0):
        for delta in (0.05, 0.1, 0.2, 0.3, 0.5):   # delta >= 0.05: relativistic detuning (gamma-1) = 1.1e-4/delta stays << delta
            for Qcav in (1e3, 1e4, 1e5):
                for bz in (True, False):
                    rows.append(ponderomotive(B_rf=B_rf, delta=delta, Qcav=Qcav, boltzmann=bz))
    return rows


ETA_ICRF = 0.70


def penetration(B_rf=20.0, delta=0.1, n=None, a_c=0.5, B_c=2.67, mu=2.5):
    """Cold-plasma (Stix) check that the ion-resonant RF field can reach the plug plasma at all.
    L = 1 - sum_s w_ps^2 / (w (w - W_s)) (ions W_i > 0, electrons W_e < 0). For w > W_i, L << 0 and the
    left-hand (ion-rotating) field that makes the ponderomotive force is evanescent with skin depth
    c / (w sqrt|L|). Penetration needs a_rf <~ skin depth."""
    m = mu * amu
    n = n if n is not None else n0
    Wi = e * B_rf / m
    We = -e * B_rf / me
    w = Wi / (1 - delta)
    wpi2 = n * e ** 2 / (eps0 * m)
    wpe2 = n * e ** 2 / (eps0 * me)
    L = 1 - wpi2 / (w * (w - Wi)) - wpe2 / (w * (w - We))
    skin = 3e8 / (w * math.sqrt(abs(L))) if L < 0 else float("inf")
    a_rf = a_c * math.sqrt(B_c / B_rf)
    # density at which skin depth = a_rf (L scales with n)
    n_max = n * (3e8 / (w * a_rf)) ** 2 / abs(L) if L < 0 else float("inf")
    return dict(B_rf=B_rf, delta=delta, n=n, Stix_L=L, skin_m=skin, a_rf_m=a_rf, a_over_skin=a_rf / skin,
                field_reaching_axis=math.exp(-a_rf / skin), n_max_penetration=n_max, n_ratio=n / n_max)


def machine_pond(L_c, B_c=2.67, P_plug_end=20.0, a=0.5, beta=0.6, T=T_REF, B_ch=20.0, site="footprint"):
    """Tandem with ponderomotive end plugs: no barrier, no trapped-ion pumping, no NB/ECRH; the RF plug
    draws P_plug_end per end (absorbed + wall) at the ICRF wall-plug efficiency of reactor/plant.py.
    Same alpha-loss and site-load model as machine()."""
    n, V, P_fus = central(B_c, L_c, a, beta, T, C_CAL)
    al = alpha_losses(B_c, B_ch, beta, a)
    P_alpha = 0.2 * P_fus * (1 - al["f_prompt"])
    P_alpha_lost = 0.2 * P_fus - P_alpha
    P_ax, tau = axial_loss(n, V, T, MM["phi_c"] * T / T_REF, MM["phi_e"] * T / T_REF, B_ch / B_c)
    P_br = C_CAL * brems(n, T) * V / 1e6
    P_cc = max(0.0, P_ax + P_br - P_alpha)
    P_hcd_el = 2 * P_plug_end / ETA_ICRF + P_cc / ETA_NBI
    P_end = P_alpha + P_cc - P_br + 2 * P_plug_end
    L_tot = L_c + 2 * (3.0 + 10.0)
    P_site = site_load(L_tot, a, site)
    led = generic_ledger(P_fus, P_th_extra=P_br + P_alpha_lost, P_hcd_el=P_hcd_el, P_dc_el=MM["eta_end"] * P_end,
                         P_cryo=3.0 * L_tot / 124.0, P_site_fixed=P_site, R_size=1.0)
    return dict(L_c=L_c, B_c=B_c, P_plug_end=P_plug_end, P_fus=P_fus, L_total=L_tot, P_site=P_site, **led)


def alpha_table():
    """Prompt alpha loss against B_c (beta 0.6, a 0.5 m, wall a + 0.2 m, 25 T chokes), plus the
    uniform-field check of the orbit code against the closed-form gyro-orbit test."""
    tab = {}
    for B_c in BC_GRID:
        al = alpha_losses(B_c, 25.0)
        tab[str(B_c)] = dict(al, f_first_orbit_gap_0p1=alpha_losses(B_c, 25.0, gap=0.1)["f_first_orbit"],
                             f_first_orbit_gap_0p4=alpha_losses(B_c, 25.0, gap=0.4)["f_first_orbit"],
                             uniform_field_orbit_code=alpha_losses(B_c, 25.0, beta=0.0, uniform=True)["f_first_orbit"],
                             uniform_field_closed_form=alpha_geometric_uniform(B_c),
                             rho_alpha_vacuum_m=M_ALPHA * math.sqrt(2 * E_ALPHA / M_ALPHA) / (2 * e * B_c))
    return tab


def write_csv(name, rows, keys):
    import csv, os
    p = os.path.join(RESULTS, name)
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for r in rows:
            w.writerow([("%.6g" % r[k]) if isinstance(r[k], float) else r[k] for k in keys])
    return p


if __name__ == "__main__":
    bm = benchmark()
    at = alpha_table()
    rows = scan()
    head = headline(rows)
    sens = sensitivity()
    pr = ponder_scan()
    # the best-case ponderomotive plug per field
    pbest = {}
    for B_rf in (10.0, 17.0, 25.0):
        for qmax in (1e4, 1e5):
            for bz in (True, False):
                sel = [r for r in pr if r["B_rf"] == B_rf and r["Qcav"] <= qmax and r["boltzmann"] == bz]
                pbest[f"B{B_rf:.0f}_Q{qmax:.0e}_{'boltz' if bz else 'fulln'}"] = min(sel, key=lambda r: r["P_total_MW_per_end"])
    # ledger with the RF plug: shortest machine for Q_eng >= 1 per plug power
    pond_led = []
    for P_end in (5.0, 10.0, 20.0, 50.0, 100.0, 200.0):
        for B_c in BC_GRID:
            if 20.0 / B_c < 3:
                continue
            for L_c in L_GRID:
                pond_led.append(machine_pond(L_c, B_c, P_end))
    pond_min = {}
    for P_end in (5.0, 10.0, 20.0, 50.0, 100.0, 200.0):
        sel = [r for r in pond_led if r["P_plug_end"] == P_end and r["Q_eng"] >= 1.0]
        pond_min[str(P_end)] = None if not sel else min(sel, key=lambda r: (r["L_total"], r["P_fus"]))
    pen = [penetration(B_rf, d, n) for B_rf in (10.0, 17.0, 25.0) for d in (0.05, 0.1, 0.3, 0.5)
           for n in (n0, n0 * 0.012)]
    out = dict(benchmark=bm, alpha_prompt_loss=at, headline=head, sensitivity_25T_f1=sens,
               ponderomotive_best=pbest, ponderomotive_ledger_min=pond_min, ponderomotive_penetration=pen,
               ponderomotive_compare=dict(minimars_endcell_abs_per_end_MW=P_EC_abs0 / 2,
                                          minimars_alpha_MW=P_alpha0))
    write_csv("tandem_scan.csv", rows, CSV_KEYS)
    save("tandem_ponderomotive.json", dict(rows=pr))
    save("tandem_summary.json", out)
    print("Benchmark MINIMARS (choke %.0f T, R_p0 %.2f): C_cal=%.3f n_c=%.2e tau_ax=%.1f s P_ax=%.1f MW (%.1f%% of alpha) P_trap0=%.0f MW, prompt alpha loss %.2f%%" %
          (bm["B_ch_MM"], bm["R_p0"], bm["C_cal"], bm["n_c"], bm["tau_axial"], bm["P_axial"], 100 * bm["axial_share_of_alpha"],
           bm["P_trap0"], 100 * bm["alpha_prompt_MM"]["f_prompt"]))
    print("  published Q_eng=%.2f; model lab eff Q_eng=%.2f (footprint site %.1f MW), fixed70 %.2f, per_length %.2f; eff 0.6, no site: %.2f" %
          (bm["published"]["Q_eng"], bm["model_lab_efficiencies"]["Q_eng"], bm["model_lab_efficiencies"]["P_site"],
           bm["model_lab_efficiencies_by_site"]["fixed70"], bm["model_lab_efficiencies_by_site"]["per_length"],
           bm["model_optimistic_efficiencies_0p6"]["Q_eng"]))
    print("Prompt alpha loss (25 T chokes): B_c first-orbit loss-cone | uniform-field orbit code vs closed form")
    for k, v in at.items():
        print("  %5s T  %.4f  %.4f | %.4f %.4f  (gap 0.1: %.4f, 0.4: %.4f)" % (k, v["f_first_orbit"], v["f_loss_cone"],
              v["uniform_field_orbit_code"], v["uniform_field_closed_form"], v["f_first_orbit_gap_0p1"], v["f_first_orbit_gap_0p4"]))
    def f(q):
        return "none" if q is None else "%3.0f m %.2fT %3.0f m %5.0f MW Q%.2f" % (q["L_c"], q["B_c"], q["L_total"], q["P_fus"], q["Q_eng"])
    print("site f_ax B_ch nu R_p f_phys | shortest Q_eng>=1: L_c B_c L_tot P_fus | Q_eng>=2 | Qmax | B_c opt interior")
    for h in head:
        if not (h["nu"] == 1.0 and abs(h["R_p"] - R_P0) < 1e-9):
            continue
        print("%-10s %.1f %4.0f %.0f %5.2f %4.0f | %s | %s | %.2f | %s" % (h["site"], h["f_ax"], h["B_ch"], h["nu"], h["R_p"], h["f_phys"],
              f(h["Q1"]), f(h["Q2"]), h["Qmax"]["Q_eng"], h.get("Bc_opt_interior")))
    print("Optimistic corner nu 0, R_p 3 (footprint, f_ax 0):")
    for h in head:
        if h["site"] == "footprint" and h["f_ax"] == 0.0 and h["nu"] == 0.0 and h["R_p"] == 3.0:
            print("  %4.0f T f_phys %4.0f | %s | Qmax %.2f" % (h["B_ch"], h["f_phys"], f(h["Q1"]), h["Qmax"]["Q_eng"]))
    print("Sensitivity (25 T, f_phys 1, footprint, f_ax 0):")
    for k, v in sens.items():
        print("  %-16s %s" % (k, f(v)))
    print("Ponderomotive plug, cheapest per end:")
    for k, r in pbest.items():
        print("  %s: delta %.2f Q %.0e f %.0f MHz E %.0f MV/m (%.1fx Kilpatrick) quiver %.0f keV P_wall %.1f MW P_abs %.1f MW total %.1f MW/end" %
              (k, r["delta"], r["Qcav"], r["f_MHz"], r["E_MV_m"], r["E_over_Kilpatrick"], r["quiver_keV"], r["P_wall_MW"], r["P_abs_MW"], r["P_total_MW_per_end"]))
    print("RF-plugged tandem, shortest machine with Q_eng >= 1 per plug power per end:")
    for k, r in pond_min.items():
        print("  P_plug %s MW/end: %s" % (k, "none" if r is None else "L_c %d m B_c %.2f T P_fus %.0f MW Q_eng %.2f" % (r["L_c"], r["B_c"], r["P_fus"], r["Q_eng"])))
    print("Ponderomotive field penetration (cold plasma, left-hand ion-resonant component):")
    for r in pen:
        print("  B_rf %4.0f T delta %.2f n %.1e: L %.2e skin %.2f cm a_rf %.1f cm a/skin %.0f n_max %.1e (n/n_max %.0f)" %
              (r["B_rf"], r["delta"], r["n"], r["Stix_L"], 100 * r["skin_m"], 100 * r["a_rf_m"], r["a_over_skin"],
               r["n_max_penetration"], r["n_ratio"]))
