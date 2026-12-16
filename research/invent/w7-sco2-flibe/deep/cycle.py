"""Real-gas recompression sCO2 cycle: design point, UA sizing, off-design with compressor maps.

Layout and component values: Dostal, Driscoll and Hejzlar (2004), MIT-ANP-TR-100 (recompression
cycle, 20 MPa, CIT 32 C, turbine 0.90, compressors 0.89, recuperators eps 0.95)  [extrapolated: values
as used by the proposer and refuter, not re-read].  States: 1 MC in, 2 MC out, 3 HTR cold in (after
mixing with the recompressor), 4 heater in, 5 turbine in, 6 turbine out, 7 LTR hot in, 8 LTR hot out.

Off-design (fixed geometry, all machines on one synchronous shaft, constant speed  [invented layout]):
  compressors: Dyreby (2014, PhD thesis, Univ. Wisconsin-Madison, sec. 4) non-dimensional map of the
    Sandia main compressor, as coded in the SAM sCO2 model:
      psi* = ((((-498626 phi)+53224) phi - 2505) phi + 54.6) phi + 0.04049
      eta* = (((((-1.638e6 phi)+182725) phi - 8089) phi + 168.6) phi - 0.7069) * 1.47528
    phi_design = 0.02971; at constant speed phi* = phi.  The same map, rescaled to its own design
    point, is used for the recompressor  [extrapolated: one small-compressor map for both machines].
    Surge line taken at the psi* maximum, phi = 0.0225 (dpsi/dphi = 0); the map is used to
    phi <= 0.050 (eta* falls to 0.15 there).
  turbine: Stodola ellipse law m = K sqrt(rho5 P5 (1-(P6/P5)^2)) and the velocity-ratio efficiency
    curve eta = eta_d (2 nu/nu_d - (nu/nu_d)^2)  [extrapolated: standard axial-turbine off-design
    model, e.g. Dyreby 2014 ch. 4 uses the same nu form for radial turbines].
  recuperators: counterflow, real-gas segmented UA (UA = integral dQ/dT); UA scales with flow as
    UA_d / (0.5 (m_h/m_hd)^-0.8 + 0.5 (m_c/m_cd)^-0.8)  [invented: equal hot/cold resistance, turbulent
    Dittus-Boelter flow exponent].
  pressure drops: each component side dP = dP_d (m/m_d)^1.8 (P_d/P)  [extrapolated: turbulent friction,
    density ~ P].
  cooler: holds CIT = 305.15 K at every load (cooling-water flow control)  [invented].
"""
import numpy as np
from scipy.optimize import brentq

import co2

CIT = 305.15
PH = 20e6
ETA_T, ETA_MC, ETA_RC = 0.90, 0.89, 0.89
EPS, PINCH = 0.95, 5.0

PHI_D = 0.02971
PHI_SURGE = 0.0225
PHI_MAX = 0.050


def psi_star(phi):
    return ((((-498626.0 * phi) + 53224.0) * phi - 2505.0) * phi + 54.6) * phi + 0.04049


def eta_star(phi):
    return (((((-1.638e6 * phi) + 182725.0) * phi - 8089.0) * phi + 168.6) * phi - 0.7069) * 1.47528


# ----------------------------------------------------------------- recuperator
NSEG = 41
_F = np.linspace(0.0, 1.0, NSEG)


def ua_required(Q, hc_in, tc, mc, hh_in, th, mh):
    """UA (W/K) a counterflow exchanger needs for duty Q (W).  tc, th: PTable of each side.
    Returns (UA, min dT); UA = inf if the temperature profiles cross."""
    hc = hc_in + _F * Q / mc                 # cold enthalpy, cold inlet end at f=0
    hh = hh_in - Q / mh + _F * Q / mh        # hot enthalpy at the same location
    dT = th.T_h(hh) - tc.T_h(hc)
    m = dT.min()
    if m <= 1e-6:
        return np.inf, m
    return Q * np.trapezoid(1.0 / dT, _F), m


def q_max(hc_in, tc, mc, hh_in, th, mh):
    Tci = tc.T_h(hc_in); Thi = th.T_h(hh_in)
    return min(mh * (hh_in - th.h_T(Tci)), mc * (tc.h_T(Thi) - hc_in))


def duty_from_ua(UA, hc_in, tc, mc, hh_in, th, mh):
    qm = q_max(hc_in, tc, mc, hh_in, th, mh)
    if qm <= 0:
        return 0.0

    def g(Q):
        u, _ = ua_required(Q, hc_in, tc, mc, hh_in, th, mh)
        return u / UA - 1.0 if np.isfinite(u) else 1e3
    hi = qm * (1 - 1e-7)
    if g(hi) < 0:
        return hi
    return brentq(g, 0.0, hi, xtol=1e-6 * qm, rtol=1e-10)


def duty_eps_pinch(hc_in, tc, mc, hh_in, th, mh, eps=EPS, pinch=PINCH):
    """Design rule: eps x Qmax, cut back until min local dT >= pinch."""
    qm = q_max(hc_in, tc, mc, hh_in, th, mh)
    Q = eps * qm
    _, m = ua_required(Q, hc_in, tc, mc, hh_in, th, mh)
    if m >= pinch:
        return Q
    return brentq(lambda q: ua_required(q, hc_in, tc, mc, hh_in, th, mh)[1] - pinch, 0.0, Q,
                  xtol=1e-6 * qm)


# ----------------------------------------------------------------- design point
def design(TIT, Pl, x, d=0.0065, Ph=PH, cit=CIT, m=1.0, eps=EPS, pinch=PINCH, eps_h=None,
           dP_heater=None):
    """Design-point cycle per unit (or given) mass flow; returns states, duties, UA's, works.
    d: fractional pressure loss of each component side (refuter's lumped calibration);
    dP_heater: absolute heater CO2-side drop (Pa), overrides d for the heater."""
    eps_h = eps if eps_h is None else eps_h
    P1, P2 = Pl, Ph
    P3 = Ph * (1 - d); P4 = Ph * (1 - 2 * d)
    P5 = P4 - (Ph * d if dP_heater is None else dP_heater)
    P8 = Pl / (1 - d); P7 = P8 / (1 - d); P6 = P7 / (1 - d)
    t = {k: co2.PTable(v) for k, v in dict(P1=P1, P2=P2, P3=P3, P4=P4, P5=P5, P6=P6, P7=P7,
                                            P8=P8).items()}
    h1, s1, rho1, _ = co2.state(cit, P1)
    h2 = h1 + (t["P2"].h_s(s1) - h1) / ETA_MC
    h5 = t["P5"].h_T(TIT); s5 = t["P5"].s_h(h5)
    h6 = h5 - ETA_T * (h5 - t["P6"].h_s(s5))
    h7 = h6 - 0.6 * (h6 - h2)
    mmc, mrc = (1 - x) * m, x * m
    for _ in range(200):
        QL = duty_eps_pinch(h2, t["P2"], mmc, h7, t["P7"], m, eps, pinch)
        h3c = h2 + QL / mmc; h8 = h7 - QL / m
        s8 = t["P8"].s_h(h8)
        hrc = h8 + (t["P3"].h_s(s8) - h8) / ETA_RC
        h3 = (1 - x) * h3c + x * hrc
        QH = duty_eps_pinch(h3, t["P3"], m, h6, t["P6"], m, eps_h, pinch)
        h4 = h3 + QH / m; h7n = h6 - QH / m
        if abs(h7n - h7) < 0.5:
            h7 = h7n
            break
        h7 = 0.5 * (h7 + h7n)
    QL = duty_eps_pinch(h2, t["P2"], mmc, h7, t["P7"], m, eps, pinch)
    h3c = h2 + QL / mmc; h8 = h7 - QL / m; s8 = t["P8"].s_h(h8)
    hrc = h8 + (t["P3"].h_s(s8) - h8) / ETA_RC
    h3 = (1 - x) * h3c + x * hrc
    QH = duty_eps_pinch(h3, t["P3"], m, h6, t["P6"], m, eps_h, pinch)
    h4 = h3 + QH / m; h7 = h6 - QH / m
    UAL = ua_required(QL, h2, t["P2"], mmc, h7, t["P7"], m)[0]
    UAH = ua_required(QH, h3, t["P3"], m, h6, t["P6"], m)[0]
    Wt = m * (h5 - h6); Wmc = mmc * (h2 - h1); Wrc = mrc * (hrc - h8)
    Qin = m * (h5 - h4)
    return dict(eta=(Wt - Wmc - Wrc) / Qin, Wt=Wt, Wmc=Wmc, Wrc=Wrc, Qin=Qin, QL=QL, QH=QH,
                UAL=UAL, UAH=UAH, m=m, x=x, TIT=TIT, Pl=Pl, d=d,
                P=dict(P1=P1, P2=P2, P3=P3, P4=P4, P5=P5, P6=P6, P7=P7, P8=P8),
                h=dict(h1=h1, h2=h2, h3=h3, h3c=h3c, h4=h4, h5=h5, h6=h6, h7=h7, h8=h8, hrc=hrc),
                T4=t["P4"].T_h(h4), T6=t["P6"].T_h(h6), T3=t["P3"].T_h(h3), T8=t["P8"].T_h(h8),
                T2=t["P2"].T_h(h2), rho1=rho1, s1=s1,
                rho8=t["P8"].rho_h(h8), rho5=t["P5"].rho_h(h5), Qcool=mmc * (h8 - h1))


def optimise(TIT, d=0.0065, Pl_grid=None, x_grid=None, T4_min=0.0, **kw):
    Pl_grid = np.arange(7.2e6, 9.61e6, 0.2e6) if Pl_grid is None else Pl_grid
    x_grid = np.arange(0.20, 0.46, 0.02) if x_grid is None else x_grid
    best = None
    for Pl in Pl_grid:
        for x in x_grid:
            try:
                r = design(TIT, Pl, x, d=d, **kw)
            except Exception:
                continue
            if r["T4"] < T4_min or not 0.2 < r["eta"] < 0.7:
                continue
            if best is None or r["eta"] > best["eta"]:
                best = r
    # local refinement
    if best is not None:
        Pl0, x0 = best["Pl"], best["x"]
        for Pl in Pl0 + np.linspace(-0.15e6, 0.15e6, 7):
            for x in x0 + np.linspace(-0.015, 0.015, 7):
                try:
                    r = design(TIT, Pl, x, d=d, **kw)
                except Exception:
                    continue
                if r["T4"] >= T4_min and r["eta"] > best["eta"]:
                    best = r
    return best


# ----------------------------------------------------------------- off-design
class Plant:
    """Fixed-geometry plant built from a design point (absolute mass flow m_d, kg/s)."""

    def __init__(self, D, heater):
        self.D = D
        self.heater = heater          # heater1d.Heater (steady march used inside the cycle)
        P, h = D["P"], D["h"]
        m, x = D["m"], D["x"]
        self.m_d, self.x_d = m, x
        self.mmc_d, self.mrc_d = (1 - x) * m, x * m
        self.dh_mc_d = (co2.PTable(P["P2"]).h_s(D["s1"]) - h["h1"])
        self.dh_rc_d = (co2.PTable(P["P3"]).h_s(co2.PTable(P["P8"]).s_h(h["h8"])) - h["h8"])
        self.U2_mc = self.dh_mc_d / psi_star(PHI_D)
        self.U2_rc = self.dh_rc_d / psi_star(PHI_D)
        self.rho1_d, self.rho8_d = D["rho1"], D["rho8"]
        s5 = co2.PTable(P["P5"]).s_h(h["h5"])
        self.dh_t_d = h["h5"] - co2.PTable(P["P6"]).h_s(s5)
        self.K_t = m / np.sqrt(D["rho5"] * P["P5"] * (1 - (P["P6"] / P["P5"]) ** 2))
        self.UAL_d, self.UAH_d = D["UAL"], D["UAH"]
        # design pressure drops (Pa) per side
        self.dp = dict(ltr_c=P["P2"] - P["P3"], htr_c=P["P3"] - P["P4"], heat=P["P4"] - P["P5"],
                       cool=P["P8"] - P["P1"], ltr_h=P["P7"] - P["P8"], htr_h=P["P6"] - P["P7"])
        self.Pref = dict(ltr_c=P["P2"], htr_c=P["P3"], heat=P["P4"], cool=P["P1"], ltr_h=P["P8"],
                         htr_h=P["P7"])

    def dP(self, key, mfrac, P):
        return self.dp[key] * mfrac ** 1.8 * self.Pref[key] / P

    def evaluate(self, m, x, P2, T5, h7, P1, throttle=0.0, salt=None, full=False):
        """Evaluate the cycle for unknowns; returns residuals (and states if full).
        throttle: extra pressure drop (Pa) in a valve between heater and turbine."""
        D = self.D
        mmc, mrc = (1 - x) * m, x * m
        h1, s1, rho1, _ = co2.state(CIT, P1)
        phi_mc = PHI_D * (mmc / self.mmc_d) * (self.rho1_d / rho1)
        dhs_mc = psi_star(phi_mc) * self.U2_mc
        eta_mc = ETA_MC * eta_star(phi_mc) / eta_star(PHI_D)
        t2 = co2.PTable(P2)
        r_mc = (t2.h_s(s1) - h1 - dhs_mc) / self.dh_mc_d
        h2 = h1 + dhs_mc / max(eta_mc, 0.05)
        P3 = P2 - self.dP("ltr_c", mmc / self.mmc_d, P2)
        P4 = P3 - self.dP("htr_c", m / self.m_d, P3)
        P5 = P4 - self.dP("heat", m / self.m_d, P4) - throttle
        P8 = P1 + self.dP("cool", mmc / self.mmc_d, P1)
        P7 = P8 + self.dP("ltr_h", m / self.m_d, P8)
        P6 = P7 + self.dP("htr_h", m / self.m_d, P7)
        t3, t4, t5, t6, t7, t8 = (co2.PTable(p) for p in (P3, P4, P5, P6, P7, P8))
        # turbine
        h5 = t5.h_T(T5); s5 = t5.s_h(h5); rho5 = t5.rho_h(h5)
        dhs_t = h5 - t6.h_s(s5)
        nu_r = np.sqrt(self.dh_t_d / dhs_t)
        eta_t = ETA_T * (2 * nu_r - nu_r ** 2)
        h6 = h5 - eta_t * dhs_t
        r_st = (m - self.K_t * np.sqrt(max(rho5 * P5 * (1 - (P6 / P5) ** 2), 1e-9))) / self.m_d
        # LTR
        UAL = self.UAL_d / (0.5 * (m / self.m_d) ** -0.8 + 0.5 * (mmc / self.mmc_d) ** -0.8)
        QL = duty_from_ua(UAL, h2, t2, mmc, h7, t7, m)
        h3c = h2 + QL / mmc; h8 = h7 - QL / m
        s8 = t8.s_h(h8); rho8 = t8.rho_h(h8)
        phi_rc = PHI_D * (mrc / self.mrc_d) * (self.rho8_d / rho8)
        dhs_rc = psi_star(phi_rc) * self.U2_rc
        eta_rc = ETA_RC * eta_star(phi_rc) / eta_star(PHI_D)
        r_rc = (t3.h_s(s8) - h8 - dhs_rc) / self.dh_rc_d
        hrc = h8 + dhs_rc / max(eta_rc, 0.05)
        h3 = (1 - x) * h3c + x * hrc
        # HTR
        UAH = self.UAH_d / (0.5 * (m / self.m_d) ** -0.8 + 0.5 * (m / self.m_d) ** -0.8)
        QH = duty_from_ua(UAH, h3, t3, m, h6, t6, m)
        h4 = h3 + QH / m
        r_h7 = (h7 - (h6 - QH / m)) / 1e5
        Qin = m * (h5 - h4)
        out = dict(r=np.array([r_mc, r_rc, r_st, r_h7]), Qin=Qin, h4=h4, P4=P4, P5=P5, h5=h5,
                   T4=t4.T_h(h4), m=m, x=x)
        if full:
            Wt = m * (h5 - h6); Wmc = mmc * (h2 - h1); Wrc = mrc * (hrc - h8)
            out.update(Wt=Wt, Wmc=Wmc, Wrc=Wrc, eta=(Wt - Wmc - Wrc) / Qin, phi_mc=phi_mc,
                       phi_rc=phi_rc, eta_mc=eta_mc, eta_rc=eta_rc, eta_t=eta_t, P1=P1, P2=P2,
                       P5_=P5, P6=P6, T6=t6.T_h(h6), T3=t3.T_h(h3), T8=t8.T_h(h8), T5=T5,
                       T2=t2.T_h(h2), QL=QL, QH=QH, Qcool=mmc * (h8 - h1), rho1=rho1,
                       throttle=throttle)
        return out


# ----------------------------------------------------------------- off-design solve
from scipy.optimize import fsolve, least_squares  # noqa: E402

T_SALT_HOT = 900.0


def salt_side(Qin, salt, m_s_d, dT_d=100.0):
    """Salt flow and heater salt outlet for heat Qin (W).
    'const_dT': loop pumps hold the 900 -> 800 K salt range (flow ~ load)  [design intent, ARC];
    'const_flow': salt flow held at design, return temperature rises at part load."""
    if salt == "const_dT":
        m_s = Qin / (co2.CP_SALT * dT_d)
    else:
        m_s = m_s_d
    return m_s, T_SALT_HOT - Qin / (m_s * co2.CP_SALT)


def solve(plant, L, mode="inventory", salt="const_dT", guess=None, recirc=None):
    """Off-design point at heat input L x design.  mode 'inventory': low-side pressure P1 is the
    free control; 'throttle': P1 at design, a valve ahead of the turbine takes the free pressure drop.
    recirc: None or (r, heater) -> heater inlet is the mix of r kg hot CO2 per kg cycle flow."""
    D = plant.D
    Qd = D["Qin"]
    m_s_d = Qd / (co2.CP_SALT * 100.0)
    if guess is None:
        guess = np.array([1.0, D["x"], D["P"]["P2"] / 1e7, D["TIT"] / 1e3, D["h"]["h7"] / 1e6,
                          D["P"]["P1"] / 1e7 if mode == "inventory" else 0.0])
    H = plant.heater if recirc is None else recirc[1]

    def F(u, full=False):
        m, x, P2, T5, h7 = u[0] * plant.m_d, u[1], u[2] * 1e7, u[3] * 1e3, u[4] * 1e6
        if mode == "inventory":
            P1, thr = u[5] * 1e7, 0.0
        else:
            P1, thr = D["P"]["P1"], u[5] * 1e6
        try:
            ev = plant.evaluate(m, x, P2, T5, h7, P1, throttle=max(thr, 0.0) if mode != "inventory"
                                else 0.0, full=full)
        except Exception:
            if full:
                raise
            return np.full(6, 10.0)
        Q = ev["Qin"]
        m_s, Ts_cold = salt_side(Q, salt, m_s_d)
        if recirc is None:
            mh, hin = m, ev["h4"]
        else:
            r = recirc[0]
            mh, hin = (1 + r) * m, (ev["h4"] + r * ev["h5"]) / (1 + r)
        P_heat = ev["P4"]
        hm = H.march(mh, hin, P_heat, m_s, Ts_cold)
        r_heat = (hm["Ts_hot"] - T_SALT_HOT) / 100.0
        res = np.concatenate([ev["r"], [r_heat, Q / Qd - L]])
        if mode != "inventory":
            res[-1] += 0.0 if thr >= 0 else -thr  # discourage negative throttle
        if full:
            ev.update(m_s=m_s, Ts_cold=Ts_cold, m_heater=mh, h_heater_in=hin, P_heat=P_heat,
                      T_heater_in=np.interp(hin, H.props(P_heat)["h"], H.props(P_heat)["T"]),
                      res=res)
            return ev
        return res

    sol = least_squares(F, guess, xtol=1e-12, ftol=1e-12, gtol=1e-12, method="lm")
    try:
        ev = F(sol.x, full=True)
    except Exception:
        return dict(ok=False, L=L, u=guess)
    ev["u"] = sol.x
    ev["ok"] = bool(np.max(np.abs(ev["res"])) < 1e-5)
    ev["surge"] = bool(min(ev["phi_mc"], ev["phi_rc"]) < PHI_SURGE)
    ev["L"] = L
    return ev
