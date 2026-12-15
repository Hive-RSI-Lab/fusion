"""Common state scan and power-balance post-processing for the ST host.

A 'state' is a plasma fixed by (T_i0, r = T_e/T_i, beta_t, composition); all
radial integrals are done once per state by plasma.evaluate. The closure
parameters (R_w, f_NES, g = tau_Ei/tau_Ee, f_bs, SyCD and ECCD efficiencies,
eta_th ...) only enter algebraically and are applied in post().
"""
import numpy as np
from physics import tau_ipb98, ip_from_q95, Q, MEV, AMU
from plasma import evaluate, ne0_from_beta

# ---------------- baseline machine: round-1 concept 3 ST [N assumption]
GEOM = dict(R=3.0, a=1.875, kappa=2.5, B=4.3, delta=0.4, q95=4.0)
GEOM["Ip"] = ip_from_q95(GEOM["q95"], GEOM["R"], GEOM["a"], GEOM["kappa"], GEOM["delta"], GEOM["B"])
AN, AT = 0.5, 1.0
RW = np.array([0.80, 0.85, 0.90, 0.95, 0.98, 0.99])

BASE = dict(fNES=0.25, g=1.0, f_bs=0.8, gam_sy=0.45, eta_A=1.0, gam_ext=0.3,
            eta_th=0.45, eta_CD=0.4, P_aux0=12e6, H_max=1.5)
SENS = {  # one-at-a-time ranges scanned
    "fNES": [0.0, 0.25, 0.5], "g": [0.5, 1.0, 2.0], "f_bs": [0.6, 0.7, 0.8, 0.9],
    "gam_sy": [0.0, 0.3, 0.45, 0.6, 1.0], "eta_A": [0.5, 1.0], "gam_ext": [0.2, 0.3, 0.5],
    "eta_th": [0.4, 0.45, 0.6], "P_aux0": [12e6, 30e6], "H_max": [1.0, 1.5, 2.0],
}

KEYS = ["P_fus", "P_ch", "P_n", "P_p", "fcoll_p", "P_other_ion", "P_br", "P_br_stott", "P_ie",
        "W_i", "W_e", "ne_avg", "ne_line", "M", "Zeff", "ne0", "beta_t",
        "P_DHe3", "P_DDn", "P_DDp", "P_DT", "V"]          # per-reaction powers (W) and volume for rates

# D-He3 state grid shared by dhe3_st.py and fuels.py (breeder pairing)
DHE3_TI = np.arange(30, 151, 10.0)
DHE3_RR = np.round(np.arange(0.40, 1.001, 0.05), 2)
DHE3_BETA = [0.2, 0.3, 0.4]
DHE3_XS = [0.4, 0.6, 1.0, 1.4]                     # n_He3/n_D


def run_states(state_list, frac_fn, brems="rider", geom=GEOM):
    """state_list: iterable of dicts with Ti0, r, beta, comp (passed to frac_fn)."""
    rows, syn = [], []
    g = dict(R=geom["R"], a=geom["a"], kappa=geom["kappa"], B=geom["B"])
    for st in state_list:
        fr = frac_fn(st)
        ne0 = ne0_from_beta(st["beta"], geom["B"], st["Ti0"], st["r"], fr, AN, AT)
        o = evaluate(g, ne0, st["Ti0"], st["r"] * st["Ti0"], fr, an=AN, aT=AT, brems=brems, Rw_list=RW)
        o["P_other_ion"] = o["P_other_ion"]
        row = dict(st)
        row.pop("comp", None)
        row.update({k: float(o[k]) for k in KEYS})
        rows.append(row)
        syn.append(o["P_syn"])
    S = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    S["P_syn"] = np.array(syn)          # (n_state, n_Rw)
    return S


def post(S, p, geom=GEOM):
    """Power balance for every (state, R_w). Returns dict of (n_state, n_Rw) arrays."""
    R, Ip = geom["R"], geom["Ip"]
    col = lambda k: S[k][:, None]
    # C_syn: multiplier on the Albajar synchrotron loss (review issue 3: Mitarai's two-term
    # synchrotron is up to 2x the model). By default it scales the loss and the SyCD drive power
    # alike; C_syn_cd (if given) sets the SyCD multiplier separately (1.0 = loss-only test).
    Psyn = S["P_syn"] * p.get("C_syn", 1.0)
    Psyn_cd = S["P_syn"] * p.get("C_syn_cd", p.get("C_syn", 1.0))
    n20 = col("ne_avg") / 1e20
    # --- current drive: bootstrap + passive-wall SyCD + external (ECCD-like) remainder
    I_need = (1 - p["f_bs"]) * Ip                                   # MA
    P_asym = p["eta_A"] * Psyn_cd                                    # W, <= P_syn by passivity
    I_sy = np.minimum(p["gam_sy"] * (P_asym / 1e6) / (n20 * R), I_need)
    I_ext = I_need - I_sy
    P_CD = I_ext * n20 * R / p["gam_ext"] * 1e6                       # W absorbed (heats electrons)
    # --- global balance. If the CD power alone leaves H > H_max, add the least
    # extra electron heating (ECH, wall-plug eta_CD) that brings H down to H_max:
    # H = W/(P tau98(P)) ~ P^-0.31 so P_req = (W/(1e6 C H_max))^(1/0.31) MW.
    Wi, We = col("W_i"), col("W_e")
    C1 = tau_ipb98(Ip, geom["B"], 1.0, col("ne_line") / 1e19, col("M"), R, geom["a"], geom["kappa"])
    P_req = 1e6 * ((Wi + We) / (1e6 * C1 * p["H_max"])) ** (1 / 0.31)
    P_net0 = col("P_ch") + P_CD - col("P_br") - Psyn
    P_x = np.maximum(P_req - P_net0, 0.0) if p.get("extra_heat", True) else 0.0 * P_net0
    if p.get("ion_aux", False):
        # Breeder option (fuels.py): no 14.7 MeV protons to channel, so the extra heating may go to
        # the ions (NBI/ICRH-like, same wall-plug eta_CD). Ion balance with all extra heating on ions:
        # P_ie + phi*(P_net0 + P_add) = P_other_ion + P_p*b + P_add, phi = (W_i/g)/(W_i/g + W_e)
        # -> P_add >= need0/(1 - phi). Electrons then close by the global balance.
        phi = (Wi / p["g"]) / (Wi / p["g"] + We)
        bb = p["fNES"] + (1 - p["fNES"]) * col("fcoll_p")
        need0 = col("P_ie") + phi * P_net0 - col("P_other_ion") - col("P_p") * bb
        P_x = np.maximum(P_x, need0 / (1 - phi))
    P_net = P_net0 + P_x
    ok = P_net > 0
    Pn = np.where(ok, P_net, np.nan)
    tau_e = (Wi / p["g"] + We) / Pn                                  # electron energy time
    tauE = (Wi + We) / Pn
    tau98 = C1 * (Pn / 1e6) ** -0.69
    H = tauE / tau98
    # --- ion balance -> required channelled fraction of the 14.7 MeV proton power
    Pi_req = col("P_ie") + Wi / (p["g"] * tau_e)
    b = p["fNES"] + (1 - p["fNES"]) * col("fcoll_p")
    Pp = np.maximum(col("P_p"), 1.0)
    f_ch = (Pi_req - col("P_other_ion") - Pp * b) / (Pp * (1 - b))
    f_ch = np.where(ok, np.maximum(f_ch, 0.0), np.nan)
    if p.get("ion_aux", False):
        f_ch = np.where(ok, 0.0, np.nan)                             # ions closed by the aux heating
    P_in = P_CD + P_x                                                # all absorbed electron power
    Q_eng = p["eta_th"] * (col("P_fus") + P_in) / (P_in / p["eta_CD"] + p["P_aux0"])
    return dict(H=H, f_ch=f_ch, Q_eng=Q_eng, P_CD=P_CD * np.ones_like(H), P_x=P_x * np.ones_like(H),
                Q_sci=col("P_fus") / np.maximum(P_in, 1.0), I_sy=I_sy * np.ones_like(H),
                I_need=I_need, P_net=P_net, tauE=tauE, P_in=P_in * np.ones_like(H),
                P_syn_used=Psyn * np.ones_like(H), P_rec=(P_in / p["eta_CD"] + p["P_aux0"]) * np.ones_like(H),
                P_gross=p["eta_th"] * (col("P_fus") + P_in) * np.ones_like(H), ok=ok & (f_ch <= 1.0))


def _q_at(S, p, Hm, mask, fch_max, rho_min, rho_fn):
    R = post(S, dict(p, H_max=Hm))
    m = mask
    if rho_min is not None:
        m = m & (rho_fn(S, R) >= rho_min)
    idx = best(S, R, H_max=Hm, fch_max=fch_max, mask_extra=m)
    return (-np.inf, None, R) if idx is None else (R["Q_eng"][idx], idx, R)


def h_threshold(S, p, mask, fch_max=1.0, Q_target=1.0, H_lo=1.0, H_hi=4.0, step=0.01,
                rho_min=None, rho_fn=None):
    """Smallest H_max (to `step`) at which some state in mask reaches Q_eng >= Q_target with
    f_ch <= fch_max (optional ash self-consistency rho_fn(S, R) >= rho_min). The best Q_eng is
    non-decreasing in H_max (a larger H_max only lowers the extra heating P_x and widens the
    feasible set), so bisection on the grid is exact. Returns (H, describe-dict) or (None, None)."""
    grid = np.round(np.arange(H_lo, H_hi + step / 2, step), 4)
    if rho_min is not None:
        # With the ash constraint the feasible set is NOT monotone in H_max: a larger H_max means less
        # extra heating, a longer tau_E and so a smaller implied tau_p*/tau_E. Linear scan instead
        # (coarse 0.05, then 0.01 inside the first passing coarse interval).
        coarse = grid[::5]
        prev = None
        for Hc in coarse:
            if _q_at(S, p, Hc, mask, fch_max, rho_min, rho_fn)[0] >= Q_target:
                lo_i = 0 if prev is None else int(np.searchsorted(grid, prev))
                for Hf in grid[lo_i:int(np.searchsorted(grid, Hc)) + 1]:
                    q, idx, R = _q_at(S, p, Hf, mask, fch_max, rho_min, rho_fn)
                    if q >= Q_target:
                        return float(Hf), describe(S, R, idx)
            prev = Hc
        return None, None
    q, _, _ = _q_at(S, p, grid[-1], mask, fch_max, rho_min, rho_fn)
    if q < Q_target:
        return None, None
    lo, hi = -1, len(grid) - 1            # invariant: grid[hi] passes, grid[lo] fails (lo=-1: none tested)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _q_at(S, p, grid[mid], mask, fch_max, rho_min, rho_fn)[0] >= Q_target:
            hi = mid
        else:
            lo = mid
    _, idx, R = _q_at(S, p, grid[hi], mask, fch_max, rho_min, rho_fn)
    return float(grid[hi]), describe(S, R, idx)


def best(S, R, mask_extra=None, H_max=1.5, fch_max=None, key="Q_eng"):
    """Index (state, Rw) maximising Q_eng subject to H<=H_max, feasible, f_ch<=fch_max."""
    m = R["ok"] & (R["H"] <= H_max)
    if fch_max is not None:
        m &= R["f_ch"] <= fch_max
    if mask_extra is not None:
        m &= mask_extra
    if not m.any():
        return None
    v = np.where(m, R[key], -np.inf)
    return np.unravel_index(np.argmax(v), v.shape)


def min_fch(S, R, H_max=1.5, Q_min=None, mask_extra=None):
    m = R["ok"] & (R["H"] <= H_max)
    if Q_min is not None:
        m &= R["Q_eng"] >= Q_min
    if mask_extra is not None:
        m &= mask_extra
    if not m.any():
        return None
    v = np.where(m, R["f_ch"], np.inf)
    return np.unravel_index(np.argmin(v), v.shape)


def describe(S, R, idx, geom=GEOM):
    if idx is None:
        return None
    i, j = idx
    d = {k: float(S[k][i]) for k in ("Ti0", "r", "beta", "P_fus", "P_br", "P_ie", "ne0", "ne_line", "Zeff",
                                       "P_n", "P_p", "fcoll_p")}
    d.update({k: S[k][i] for k in S if k in ("x", "ash")})
    d["Rw"] = float(RW[j])
    d["P_syn"] = float(R["P_syn_used"][i, j]) if "P_syn_used" in R else float(S["P_syn"][i, j])
    for k in ("P_DHe3", "P_DDn", "P_DDp", "P_DT"):
        if k in S:
            d[k] = float(S[k][i]) / 1e6
    for k in ("H", "f_ch", "Q_eng", "Q_sci", "P_CD", "P_x", "I_sy", "P_net", "tauE"):
        d[k] = float(R[k][i, j])
    for k in ("P_fus", "P_br", "P_ie", "P_syn", "P_CD", "P_x", "P_net", "P_n", "P_p"):
        d[k] = d[k] / 1e6
    d["I_need"] = float(R["I_need"])
    d["beta_N"] = 100 * d["beta"] * geom["a"] * geom["B"] / geom["Ip"]
    d["n_over_nGW"] = d["ne_line"] / 1e20 / (geom["Ip"] / (np.pi * geom["a"] ** 2))
    d["neutron_frac"] = d["P_n"] / d["P_fus"]
    return d


YEAR = 3.156e7
M_HE3_KG = 3.01603 * AMU


def he3_kg_per_yr(d):
    """He-3 burned and net He-3 feed (kg per full-power year) for a describe() dict.
    net_DDn: the plant's own D-D(n) branch breeds He-3 in the plasma (credited);
    net_DDn+DDp: also stores its D-D(p) tritium to decay (route A credit)."""
    r = {k: d["P_" + k] * 1e6 / (Q[k] * MEV) for k in ("DHe3", "DDn", "DDp")}
    f = YEAR * M_HE3_KG
    return {"He3_burn_kg_yr": r["DHe3"] * f, "He3_net_kg_yr_DDn_credit": (r["DHe3"] - r["DDn"]) * f,
            "He3_net_kg_yr_DDn+DDp_credit": (r["DHe3"] - r["DDn"] - r["DDp"]) * f}


def rho_star_implied(S, R):
    """Ash particle-confinement ratio rho* = tau_p*/tau_E implied by the ash fractions in S
    (f_alpha = f_p = S['s']): tau_p* = f N_e / (source rate). Protons come from D-He3 and
    D-D(p), alphas from D-He3 and D-T; the smaller (binding) ratio is returned."""
    Ne = (S["ne_avg"] * S["V"])[:, None]
    Sa = (S["P_DHe3"] / (Q["DHe3"] * MEV) + S["P_DT"] / (Q["DT"] * MEV))[:, None]
    Sp = (S["P_DHe3"] / (Q["DHe3"] * MEV) + S["P_DDp"] / (Q["DDp"] * MEV))[:, None]
    s = S["s"][:, None]
    tE = np.where(np.isfinite(R["tauE"]), R["tauE"], np.inf)
    return np.minimum(s * Ne / (Sa * tE), s * Ne / (Sp * tE))
