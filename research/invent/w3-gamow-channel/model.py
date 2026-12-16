"""W3 mechanism: Gamow channel.

Alpha channeling (Fisch & Rax 1992) moves part of the alpha power into a wave. The wave
deposits it on fuel ions near the D-T (5He) resonance, at the lab energy E0. Below its own
critical energy, that tail slows mostly on ions, so the fuel ions end up hotter than the
electrons. At fixed total pressure this raises n_i^2 <sigma v>. The tail itself also makes
beam-target fusion, and channeling empties the alpha pressure out of the beta budget.

0-D two-temperature, fixed-beta model on ARC V0 parameters. The model gives a ratio
P_fus(new)/P_fus(baseline). Both sides are run through the same model, and the ratio
scales ARC's 525 MW. The whole plant is then scored with common/ledger.py.

Run from the repo root:  .envs/sys/bin/python research/invent/w3-gamow-channel/model.py
"""
import os
import sys
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import physics as ph   # noqa: E402
import ledger as lg    # noqa: E402

KEV = 1e3 * ph.E_CH

# ---------------------------------------------------------------- ARC V0 (Sorbom et al. 2015, FED 100, 378, Table 1)
R0, A_MIN, KAPPA, B0, IP = 3.3, 1.13, 1.84, 9.2, 7.8
VOL = 141.0
NE0, T0 = 1.3e20, 14.0         # volume-average density and temperature
P_FUS_ARC = 525.0
P_LH, P_IC = 25.0, 13.6        # ARC heating, MW absorbed
N_GW = IP / (np.pi * A_MIN ** 2) * 1e20   # Greenwald density, line average
NE_MAX = 1.5e20                 # volume-average density cap, about 0.85 n_GW line-average [invented]
F_DT = 0.85                     # fuel ions / electrons [invented, Zeff ~1.5 with He ash and seed]
F_ION = 0.90                    # all ions / electrons [invented]
ZEFF = 1.5                      # [invented, typical H-mode reactor]
E_ALPHA = 3520.0                # keV


# ---------------------------------------------------------------- D-T cross-section
def sigma_dt(E_cm):
    """D-T cross-section in m^2 at centre-of-mass energy E_cm (keV).
    Bosch & Hale, NF 32 (1992) 611, Table IV parametrization (0.5-550 keV)."""
    E = np.asarray(E_cm, dtype=float)
    A = [6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0]
    B = [6.38e1, -9.95e-1, 6.981e-5, 1.728e-4]
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * np.exp(34.3827 / np.sqrt(E))) * 1e-31   # mb -> m^2


def tau_s(A_f, Z_f, Te, ne):
    """Spitzer fast-ion slowing time on electrons, s (Stix 1972, Plasma Phys. 14, 367; NRL formulary)."""
    lnL = ph.lnlambda_e(ne, Te)
    return 6.27e8 * A_f * (Te * 1e3) ** 1.5 / (Z_f ** 2 * ne * 1e-6 * lnL)


def slowing(E0, A_f, Z_f, Te, ne, ions, target_A=None, n_target=0.0, n=500):
    """Classical slowing of one fast ion born at E0 (keV):
    dE/dt = -(2E/tau_s)(1 + (Ec/E)^1.5)  (Stix 1972).
    Returns (stored energy-time integral int E dt [keV s], fusions per ion on a cold target)."""
    Ec = ph.stix_Ec(Te, A_f, ions, ne)
    ts = tau_s(A_f, Z_f, Te, ne)
    E = E0 * np.geomspace(1e-4, 1.0, n)
    dEdt = 2 * E / ts * (1 + (Ec / E) ** 1.5)
    Edt = np.trapezoid(E / dEdt, E)
    nfus = 0.0
    if target_A is not None:
        m = A_f * ph.AMU
        v = np.sqrt(2 * E * KEV / m)
        Ecm = E * target_A / (A_f + target_A)          # cold target [approximation]
        nfus = np.trapezoid(n_target * sigma_dt(np.maximum(Ecm, 0.5)) * v / dEdt, E)
    return Edt, nfus


# ---------------------------------------------------------------- plasma state
class Point:
    def __init__(self, **kw):
        self.f_ch = 0.0        # share of alpha power taken by the wave
        self.eta_wave = 0.9    # share of wave power that reaches fuel ions (rest damps on electrons)
        self.tail = "T"        # tail species: "D" or "T"
        self.E0 = 160.0        # tail deposit energy, keV (lab)
        self.seed = 0.05       # launched seed power / channeled power
        self.eta_seed = 0.6    # wall-plug efficiency of the seed source
        self.tau_mult = 1.0    # tau_E,ion/tau_E,electron as a multiple of the ratio that makes ARC's Ti = Te
        self.C_ie = 1.3        # profile factor on equilibration power
        self.alpha_beta_weight = 0.5   # share of the alpha pressure that counts against the beta limit
        self.f_ic_ion = 0.5    # share of ARC's ICRF that heats ions
        self.alpha_loss = 0.0  # extra prompt alpha loss caused by the channeling wave
        self.__dict__.update(kw)


def ions_of(ne):
    nD = nT = 0.5 * F_DT * ne
    nimp = (F_ION - F_DT) * ne
    return [(nD, 2.0, 1.0), (nT, 3.0, 1.0), (nimp, 4.0, 2.0)]


C_FUS = P_FUS_ARC * 1e6 / ph.fusion_power_density("DT", 0.5 * F_DT * NE0, 0.5 * F_DT * NE0, T0) / VOL
P0_TH = NE0 * T0 * KEV * (1 + F_ION)        # thermal pressure at the ARC point, Pa


def _arc_alpha_pressure():
    ions = ions_of(NE0)
    S = 0.2 * P_FUS_ARC * 1e6 / (E_ALPHA * KEV)
    Edt, _ = slowing(E_ALPHA, 4.0, 2.0, T0, NE0, ions)
    return (2 / 3) * S * Edt * KEV / VOL


def _arc_tau_ratio(f_ic_ion):
    """tau_i/tau_e that makes ARC's own assumption Ti = Te = 14 keV self-consistent (P_ie = 0)."""
    ions = ions_of(NE0)
    fi = float(ph.stix_ion_fraction(E_ALPHA, ph.stix_Ec(T0, 4.0, ions, NE0)))
    Pa = 0.2 * P_FUS_ARC * 1e6
    P_i = fi * Pa + f_ic_ion * P_IC * 1e6
    P_e = (1 - fi) * Pa + (P_LH + (1 - f_ic_ion) * P_IC) * 1e6 - 1.5 * ph.brems_stott(NE0, T0, ZEFF) * VOL
    return (F_ION / P_i) / (1.0 / P_e)


P_ALPHA_ARC = None  # set after slowing() is defined


def p0_of(pt):
    return P0_TH + pt.alpha_beta_weight * P_ALPHA_ARC


def state(Ti, pt, Te_guess=None):
    """Solve electron and ion power balance at fixed total pressure for a chosen Ti.
    Unknowns Te, ne, tau_E (one tau for both channels times tau_ratio). Returns a dict."""
    At = 2.0 if pt.tail == "D" else 3.0
    P0 = p0_of(pt)
    tau_ratio = _arc_tau_ratio(pt.f_ic_ion) * pt.tau_mult

    def residual(Te, full=False):
        # joint fixed point on (ne, P_fus): fast pressures and beam-target fusion depend on both
        Pfus = P_FUS_ARC
        ne = P0 / ((Te + F_ION * Ti) * KEV)
        for _ in range(60):
            ions = ions_of(ne)
            Palpha = 0.2 * Pfus * 1e6 * (1 - pt.alpha_loss * (pt.f_ch > 0))
            S_alpha = Palpha / (E_ALPHA * KEV)
            Edt_a, _ = slowing(E_ALPHA, 4.0, 2.0, Te, ne, ions)
            p_alpha = pt.alpha_beta_weight * (2 / 3) * S_alpha * Edt_a * KEV * (1 - pt.f_ch) / VOL
            P_tail = pt.f_ch * pt.eta_wave * Palpha * (1 + pt.seed)
            Edt_t, nfus = slowing(pt.E0, At, 1.0, Te, ne, ions, target_A=5.0 - At, n_target=0.5 * F_DT * ne)
            S_t = P_tail / (pt.E0 * KEV)
            p_tail = (2 / 3) * S_t * Edt_t * KEV / VOL
            ne_new = (P0 - p_alpha - p_tail) / ((Te + F_ION * Ti) * KEV)
            nD = 0.5 * F_DT * ne_new
            P_th = C_FUS * ph.fusion_power_density("DT", nD, nD, Ti) * VOL
            P_bt = S_t * nfus * 17.59 * ph.MEV
            Pnew = (P_th + P_bt) / 1e6
            done = abs(ne_new - ne) < 1e-6 * ne and abs(Pnew - Pfus) < 1e-3
            ne, Pfus = ne_new, Pnew
            if done:
                break
        ions = ions_of(ne)
        Ec_a = ph.stix_Ec(Te, 4.0, ions, ne)
        Ec_t = ph.stix_Ec(Te, At, ions, ne)
        fi_a = float(ph.stix_ion_fraction(E_ALPHA, Ec_a))
        fi_t = float(ph.stix_ion_fraction(pt.E0, Ec_t))
        P_seed = pt.seed * pt.f_ch * pt.eta_wave * Palpha
        P_i = ((1 - pt.f_ch) * fi_a * Palpha + fi_t * P_tail + pt.f_ic_ion * P_IC * 1e6)
        P_e = ((1 - pt.f_ch) * (1 - fi_a) * Palpha + (1 - fi_t) * P_tail
               + pt.f_ch * (1 - pt.eta_wave) * Palpha + (P_LH + (1 - pt.f_ic_ion) * P_IC) * 1e6)
        P_ie = pt.C_ie * ph.p_ie(ne, Te, Ti, ions) * VOL
        P_br = 1.5 * ph.brems_stott(ne, Te, ZEFF) * VOL     # 1.5: profile factor [invented]
        Wi = 1.5 * F_ION * ne * Ti * KEV * VOL
        We = 1.5 * ne * Te * KEV * VOL
        tau_e = We / (P_e + P_ie - P_br)
        tau_i = Wi / (P_i - P_ie)
        r = (P_i - P_ie) / 1e6 - Wi / (tau_ratio * tau_e) / 1e6 if tau_e > 0 else np.nan   # ion balance with tau_i = ratio * tau_e
        if full:
            return dict(Te=Te, Ti=Ti, ne=ne, Pfus=Pfus, P_th=P_th / 1e6, P_bt=P_bt / 1e6, Palpha=Palpha / 1e6,
                        P_tail=P_tail / 1e6, P_seed=P_seed / 1e6, fi_a=fi_a, fi_t=fi_t, Ec_t=Ec_t, Ec_a=Ec_a,
                        P_ie=P_ie / 1e6, P_br=P_br / 1e6, tau_e=tau_e, tau_i=tau_i,
                        beta_alpha=p_alpha / P0, beta_tail=p_tail / P0, nfus=nfus,
                        Q_tail=nfus * 17590.0 / pt.E0, P_i=P_i / 1e6, P_e=P_e / 1e6, tau_ratio=tau_ratio)
        return r

    # tau_i/tau_e falls as Te rises (ions must carry more of the loss); bracket on Te
    Tes = np.linspace(0.35 * Ti, 1.6 * Ti, 26)
    vals = []
    for T in Tes:
        try:
            vals.append(residual(T))
        except (FloatingPointError, ZeroDivisionError):
            vals.append(np.nan)
    vals = np.array(vals)
    for k in range(len(Tes) - 1):
        a, b = vals[k], vals[k + 1]
        if np.isfinite(a) and np.isfinite(b) and np.sign(a) != np.sign(b):
            Te = brentq(residual, Tes[k], Tes[k + 1], xtol=1e-5)
            out = residual(Te, full=True)
            if out["tau_i"] > 0 and out["tau_e"] > 0:
                return out
    return None


P_ALPHA_ARC = _arc_alpha_pressure()


def tau98(s):
    n19 = s["ne"] / 1e19
    Ploss = s["P_e"] + s["P_i"] - s["P_br"]
    return ph.tau_ipb98(IP, B0, Ploss, n19, 2.5, R0, A_MIN, KAPPA)


def best(pt, Ti_grid=np.arange(9.0, 26.01, 1.0)):
    """Operator chooses Ti (i.e. density along the fixed-pressure line) to maximize P_fus."""
    out = None
    for Ti in Ti_grid:
        s = state(Ti, pt)
        if s is None or s["ne"] > NE_MAX:
            continue
        if out is None or s["Pfus"] > out["Pfus"]:
            out = s
    T1 = out["Ti"]
    for Ti in np.arange(T1 - 0.75, T1 + 0.76, 0.25):
        s = state(Ti, pt)
        if s is None or s["ne"] > NE_MAX:
            continue
        if out is None or s["Pfus"] > out["Pfus"]:
            out = s
    out["H98"] = out["tau_e"] / tau98(out)
    return out


def plant(s, base, pt, cd_credit=0.0):
    P_fus = P_FUS_ARC * s["Pfus"] / base["Pfus"]
    scale = P_fus / s["Pfus"]
    P_seed = s["P_seed"] * scale
    arc = lg.arc_reference()
    P_heat = 38.6 - cd_credit * P_LH + P_seed
    elec = (P_LH * (1 - cd_credit)) / 0.36 + P_IC / 0.70 + P_seed / pt.eta_seed
    c = lg.Concept(P_fus=P_fus, P_heat=P_heat, eta_heat=P_heat / elec, R_eq=arc.R_eq,
                   name="ARC + Gamow channel")
    return P_fus, lg.evaluate(c)


POINTS = {
    "pessimistic": Point(f_ch=0.3, eta_wave=0.7, seed=0.15, eta_seed=0.5, tau_mult=0.5, C_ie=1.6,
                         alpha_beta_weight=0.0, alpha_loss=0.05),
    "nominal": Point(f_ch=0.5, eta_wave=0.85, seed=0.05, eta_seed=0.6, tau_mult=1.0, C_ie=1.3),
    "optimistic": Point(f_ch=0.75, eta_wave=0.95, seed=0.02, eta_seed=0.7, tau_mult=1.0, C_ie=1.1, alpha_beta_weight=1.0),
}


def main():
    np.seterr(all="ignore")
    print("ARC bar:", lg.report(lg.evaluate(lg.arc_reference())))
    print()
    # tail-species and deposit energy scan at the nominal point
    print("Tail scan at nominal point (f_ch 0.5): species, E0 keV -> P_fus ratio, Ti/Te, Q_tail, ion share of tail")
    results = {}
    for name, pt in POINTS.items():
        base = best(Point(**{**pt.__dict__, "f_ch": 0.0, "alpha_loss": 0.0, "tau_mult": 1.0}))
        results[name] = base
    bnom = results["nominal"]
    scan_best = None
    for sp, E0s in (("D", (60, 107, 200, 400)), ("T", (80, 160, 300, 600))):
        for E0 in E0s:
            pt = Point(**{**POINTS["nominal"].__dict__, "tail": sp, "E0": float(E0)})
            s = best(pt)
            ratio = s["Pfus"] / bnom["Pfus"]
            print(f"   {sp} {E0:4d}: ratio {ratio:.3f}  Ti/Te {s['Ti']/s['Te']:.2f}  Q_tail {s['Q_tail']:.2f}  "
                  f"ion share {s['fi_t']:.2f} (Ec {s['Ec_t']:.0f} keV)")
            if scan_best is None or ratio > scan_best[0]:
                scan_best = (ratio, sp, E0)
    print(f"   best: {scan_best[1]} tail at {scan_best[2]} keV")
    print()
    out = {}
    for name, pt in POINTS.items():
        pt.tail, pt.E0 = scan_best[1], float(scan_best[2])
        base = results[name]
        s = best(pt)
        P_fus, r = plant(s, base, pt)
        out[name] = r["Q_eng"]
        print(f"== {name}: f_ch {pt.f_ch}, eta_wave {pt.eta_wave}, seed {pt.seed} at eta {pt.eta_seed}, "
              f"tau_i/tau_e x{pt.tau_mult} of ARC-calibrated, C_ie {pt.C_ie}, alpha-pressure weight {pt.alpha_beta_weight}, "
              f"extra alpha loss {pt.alpha_loss}")
        print(f"   baseline (no channel): Ti {base['Ti']:.1f}  Te {base['Te']:.1f} keV  ne {base['ne']:.2e}  "
              f"P_fus(model) {base['Pfus']:.0f} MW  alpha beta share {base['beta_alpha']:.3f}  "
              f"H98 {base['H98']:.2f}  alpha ion share {base['fi_a']:.2f} (Ec_a {base['Ec_a']:.0f} keV)")
        print(f"   channel:               Ti {s['Ti']:.1f}  Te {s['Te']:.1f} keV  ne {s['ne']:.2e}  "
              f"P_fus(model) {s['Pfus']:.0f} MW (thermal {s['P_th']:.0f}, beam-target {s['P_bt']:.1f})")
        print(f"   tail power {s['P_tail']:.0f} MW, seed {s['P_seed']:.1f} MW, P_ie {s['P_ie']:.0f} MW, "
              f"tail beta share {s['beta_tail']:.3f}, alpha beta share {s['beta_alpha']:.3f}, "
              f"Q_tail {s['Q_tail']:.2f}, H98 needed {s['H98']:.2f}")
        print(f"   P_fus ratio {s['Pfus']/base['Pfus']:.3f} -> plant P_fus {P_fus:.0f} MW")
        print("   " + lg.report(r).replace("\n", "\n   "))
        if name == "optimistic":
            _, r2 = plant(s, base, pt, cd_credit=1.0)
            print(f"   [W4 overlap, not counted] if channeled power also replaced all 25 MW LHCD: Q_eng {r2['Q_eng']:.2f}")
        print()
    # single-assumption sensitivity around nominal
    print("Single-assumption sensitivity (nominal, one change at a time) -> Q_eng")
    nom = POINTS["nominal"]
    for label, change in (("f_ch 0.3", dict(f_ch=0.3)), ("f_ch 0.2", dict(f_ch=0.2)),
                          ("tau_i/tau_e x0.6", dict(tau_mult=0.6)), ("tau_i/tau_e x0.3", dict(tau_mult=0.3)),
                          ("eta_wave 0.5", dict(eta_wave=0.5)), ("seed 0.3", dict(seed=0.3)),
                          ("alpha pressure weight 0", dict(alpha_beta_weight=0.0)),
                          ("C_ie 2.0", dict(C_ie=2.0)), ("extra alpha loss 0.1", dict(alpha_loss=0.1))):
        pt = Point(**{**nom.__dict__, **change})
        base = best(Point(**{**pt.__dict__, "f_ch": 0.0, "alpha_loss": 0.0, "tau_mult": 1.0}))
        s = best(pt)
        _, r = plant(s, base, pt)
        print(f"   {label:28s} P_fus ratio {s['Pfus']/base['Pfus']:.3f}  Ti/Te {s['Ti']/s['Te']:.2f}  Q_eng {r['Q_eng']:.2f}")
    print()
    print(f"SUMMARY Q_eng pessimistic {out['pessimistic']:.2f}  nominal {out['nominal']:.2f}  optimistic {out['optimistic']:.2f}")


if __name__ == "__main__":
    main()
