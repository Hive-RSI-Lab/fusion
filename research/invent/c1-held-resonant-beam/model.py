"""c1-held-resonant-beam: the exact recirculation cost of holding a fast-ion beam at the peak of its
cross-section inside a beam-heated, relativistically hot electron target, with every drag channel recovered.

Run from the repo root:  .envs/sys/bin/python research/invent/c1-held-resonant-beam/model.py   (~20 s)

The idea. Rider's bound says the power needed to hold a non-Maxwellian ion distribution against Coulomb
relaxation exceeds the fusion power. The tightest form of that statement is a single mono-energetic beam
parked at the energy where sigma_fus is largest and re-accelerated (RF bucket, induction or electrostatic
re-acceleration) exactly as fast as Coulomb drag slows it. Then
    P_fus / P_drag = R(E) = n_t sigma(E) v E_f / (dE/dt)
which, for drag on target ions only, is the Rider ratio. Three things are done here that the classic
argument leaves open:
  1. electrons are made hot enough (relativistic) that drag is mostly ion-ion, with the electron drag
     computed from a Maxwell-Juettner f_e(0) rather than the non-relativistic Te^1.5 law;
  2. the electrons are heated by the beam's own drag, and every electron loss channel is charged
     (bremsstrahlung with e-e term, synchrotron, end loss);
  3. every drag channel is recovered as electricity in its own converter (target-ion outflow, electron
     outflow, fusion products, radiation through a small ORC), so the cost of holding the beam is
     (1 - eta_recovery) x P_drag, not P_drag. This is the energy-recycling loophole stated as a number.
Size: a 0.15 m radius, 0.6 m long plasma in a copper solenoid; the coil is part of the ledger.
"""
import os
import sys

import numpy as np
from scipy.special import kve

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph                                    # noqa: E402
from ledger import Concept, evaluate                     # noqa: E402
from reactor.plant import Assumptions                    # noqa: E402

EPS0, E_CH, AMU, ME, MU0 = ph.EPS0, ph.E_CH, ph.AMU, ph.ME, ph.MU0
HBAR = 1.054571817e-34
C_LIGHT = 2.99792458e8
KE2 = E_CH ** 2 / (4 * np.pi * EPS0)                     # e^2/(4 pi eps0), J m


# --------------------------------------------------------------- cross sections (E = centre of mass, keV)
def _bh(E, BG, A, B):
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * np.exp(BG / np.sqrt(E))) * 1e-31     # m^2


# Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table IV. Checked here: their Maxwellian average agrees
# with physics.sigv_bh to within 3 % at T = 10-100 keV (see check_sigma()).
BH_DHE3 = (68.7508, (5.7501e6, 2.5226e3, 4.5566e1, 0.0, 0.0), (-3.1995e-3, -8.5530e-6, 5.9014e-8, 0.0))
BH_DT = (34.3827, (6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0), (6.38e1, -9.95e-1, 6.981e-5, 1.728e-4))
BH_DDN = (31.3970, (5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9), (0.0, 0.0, 0.0, 0.0))
BH_DDP = (31.3970, (5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10), (0.0, 0.0, 0.0, 0.0))


def sigma(fuel, Ecm):
    """(sigma m^2, charged energy per reaction J, neutron energy per reaction J)."""
    Ecm = np.asarray(Ecm, dtype=float)
    if fuel == "DHe3":
        return _bh(np.clip(Ecm, 0.5, 900.0), *BH_DHE3), 18.35 * ph.MEV, 0.0
    if fuel == "pB":
        return ph.sigma_pb(Ecm / 1e3) * 1e-28, 8.68 * ph.MEV, 0.0
    if fuel == "DT":
        return _bh(np.clip(Ecm, 0.5, 550.0), *BH_DT), 3.52 * ph.MEV, 14.07 * ph.MEV
    if fuel == "DD":
        sn, sp = _bh(np.clip(Ecm, 0.5, 4900.0), *BH_DDN), _bh(np.clip(Ecm, 0.5, 4900.0), *BH_DDP)
        s = sn + sp
        return s, (sn * 0.82 + sp * 4.03) / s * ph.MEV, sn * 2.45 / s * ph.MEV
    raise KeyError(fuel)


# beam (A, Z) on target (A, Z)
FUELS = {"DHe3": dict(beam=(2.014, 1), targ=(3.016, 2), name="D beam on He-3"),
         "pB": dict(beam=(1.007, 1), targ=(11.009, 5), name="p beam on B-11"),
         "DD": dict(beam=(2.014, 1), targ=(2.014, 1), name="D beam on D"),
         "DT": dict(beam=(2.014, 1), targ=(3.016, 1), name="D beam on T (reference only)")}


def check_sigma():
    out = []
    for fuel, mu, key in [("DHe3", 2.014 * 3.016 / 5.03, "DHe3"), ("DT", 2.014 * 3.016 / 5.03, "DT")]:
        for T in (10.0, 50.0, 100.0):
            E = np.linspace(0.5, min(60 * T, 900.0), 20000)
            s = sigma(fuel, E)[0]
            kT = T * 1e3 * E_CH
            sv = np.sqrt(8 / (np.pi * mu * AMU)) * kT ** -1.5 * np.trapezoid(s * E * 1e3 * E_CH * np.exp(-E / T), E * 1e3 * E_CH)
            out.append((fuel, T, sv / ph.sigv_bh(key, T)))
    return out


# --------------------------------------------------------------- drag
def g_rel(Te_keV):
    """Relativistic correction to the electron drag on a slow ion. For v_ion << v_te the friction is
    proportional to the electron phase-space density at zero velocity, f_e(0). Ratio of the
    Maxwell-Juettner f_e(0) to the non-relativistic Maxwellian f_e(0) at the same Te:
    (2 pi th)^1.5 / (4 pi th K2(1/th) e^{1/th}),  th = Te/mc^2. -> 1 as th -> 0. [extrapolated]
    (Juettner 1911; slow-test-particle friction ~ f_e(0): Trubnikov 1965, Rev. Plasma Phys. 1;
    relativistic Rosenbluth potentials: Braams & Karney, Phys. Fluids B 1 (1989) 1355.)"""
    th = Te_keV / 511.0
    return (2 * np.pi * th) ** 1.5 / (4 * np.pi * th * kve(2, 1.0 / th))


def lnlam_ii(Eb_keV, beam, targ, ne, Te_keV):
    """Beam-ion on target-ion Coulomb log: Debye length (electrons) over max(classical b90, quantum)."""
    Ab, Zb = beam
    At, Zt = targ
    mu = Ab * At / (Ab + At) * AMU
    v = np.sqrt(2 * Eb_keV * 1e3 * E_CH / (Ab * AMU))
    lam_d = np.sqrt(EPS0 * Te_keV * 1e3 * E_CH / (ne * E_CH ** 2))
    b_cl = Zb * Zt * KE2 / (mu * v ** 2)
    b_q = HBAR / (2 * mu * v)
    return np.log(lam_d / np.maximum(b_cl, b_q))


def drag(Eb_keV, beam, targ, n_t, ne, Te_keV, rel=True):
    """(dE/dt to target ions, dE/dt to electrons) in W per beam ion. Target ions cold (E_b >> T_i).
    Ion part: dE/dt = 4 pi (e^2/4pi eps0)^2 Zb^2 Zt^2 n_t lnL / (m_t v)   (Bethe-Bloch form with field mass
    m_t; Spitzer 1962, Physics of Fully Ionized Gases, ch. 5; NRL Plasma Formulary 2019 p. 31).
    Electron part: dE/dt = 2E/tau_s, tau_s = 6.27e8 A_b Te[eV]^1.5 / (Zb^2 n_e[cm^-3] lnL_e) s
    (Stix, Plasma Phys. 14 (1972) 367), times g_rel(Te)."""
    Ab, Zb = beam
    At, Zt = targ
    E = Eb_keV * 1e3 * E_CH
    v = np.sqrt(2 * E / (Ab * AMU))
    lnL_i = lnlam_ii(Eb_keV, beam, targ, ne, Te_keV)
    P_i = 4 * np.pi * KE2 ** 2 * Zb ** 2 * Zt ** 2 * n_t * lnL_i / (At * AMU * v)
    lnL_e = ph.lnlambda_e(ne, Te_keV)
    tau_s = 6.27e8 * Ab * (Te_keV * 1e3) ** 1.5 / (Zb ** 2 * ne * 1e-6 * lnL_e)
    P_e = 2 * E / tau_s * (g_rel(Te_keV) if rel else 1.0)
    return P_i, P_e, lnL_i


def rider_ratio(fuel, Eb_keV, ne=1e20, Te_keV=100.0):
    """Ion-only R = P_fus/P_drag for a held beam (no electrons charged)."""
    f = FUELS[fuel]
    (Ab, Zb), (At, Zt) = f["beam"], f["targ"]
    n_t = ne / Zt
    Ecm = Eb_keV * At / (Ab + At)
    s, Ech, En = sigma(fuel, Ecm)
    v = np.sqrt(2 * Eb_keV * 1e3 * E_CH / (Ab * AMU))
    P_i, _, _ = drag(Eb_keV, f["beam"], f["targ"], n_t, ne, Te_keV)
    return n_t * s * v * (Ech + En) / P_i


# --------------------------------------------------------------- one operating point (per m^3)
GEOM = dict(a=0.15, L=0.6)        # plasma radius and length, m [invented: fits a ~1 m bench device]


def point(fuel, Eb, Te, x_b, ne, p):
    """Power densities W/m^3. x_b = n_b/n_t. p: dict of efficiencies/assumptions."""
    f = FUELS[fuel]
    (Ab, Zb), (At, Zt) = f["beam"], f["targ"]
    n_t = ne / (Zt + x_b * Zb)
    n_b = x_b * n_t
    Ecm = Eb * At / (Ab + At)
    s, Ech, En = sigma(fuel, Ecm)
    v = np.sqrt(2 * Eb * 1e3 * E_CH / (Ab * AMU))
    P_fus = n_b * n_t * s * v * (Ech + En)
    P_ch = n_b * n_t * s * v * Ech
    Pi1, Pe1, lnL_i = drag(Eb, f["beam"], f["targ"], n_t, ne, Te, rel=p.get("rel", True))
    P_bi, P_be = n_b * Pi1, n_b * Pe1
    P_sc = p["k_sc"] * P_bi                       # beam ions scattered out of the held bucket, refilled at E_b
    Zeff = (n_t * Zt ** 2 + n_b * Zb ** 2) / ne
    P_br = ph.brems_rider(ne, Te, Zeff)
    a, L = GEOM["a"], GEOM["L"]
    V = np.pi * a ** 2 * L
    p_tot = ne * Te * 1e3 * E_CH + (2.0 / 3.0) * n_b * Eb * 1e3 * E_CH       # electrons + beam (target cold)
    B = np.sqrt(2 * MU0 * p_tot / p["beta"])
    # Albajar et al., NF 41 (2001) 665, applied far outside its tokamak fit (R = 0.5 m stand-in) [extrapolated]
    P_sy = ph.p_syn_albajar(0.5, a, 1.0, B, ne, Te, p["Rw"], 0.5, 1.0) / V
    P_end = 1.5 * ne * Te * 1e3 * E_CH / p["tau_e"]   # minimum electron end loss for the electron confinement
    P_ext = max(0.0, P_br + P_sy + P_end - P_be)  # extra electron heating if the beam drag cannot hold Te
    P_end = P_end + max(0.0, P_be - (P_br + P_sy + P_end))   # surplus electron heat leaves through the ends
    P_abs = P_bi + P_be + P_sc + P_ext
    return dict(P_fus=P_fus, P_ch=P_ch, P_n=P_fus - P_ch, P_bi=P_bi, P_be=P_be, P_sc=P_sc, P_br=P_br,
                P_sy=P_sy, P_end=P_end, P_ext=P_ext, P_abs=P_abs, Q_sci=P_fus / P_abs, B=B, V=V, n_t=n_t,
                n_b=n_b, lnL_i=lnL_i, Zeff=Zeff, Ecm=Ecm, sigma=s)


def coil_power(B, a_bore, t, L, rho=2.0e-8, fill=0.8):
    """Long copper solenoid: B = mu0 J t fill;  P = J^2 rho V_wind / fill.  rho at ~60 C (copper 1.72e-8
    at 20 C, CRC Handbook) [measured]; fill factor 0.8 [invented]; ideal long-solenoid field
    (overestimates the field per amp of a 1 m coil, so this is optimistic)."""
    J = B / (MU0 * t * fill)
    Vw = 2 * np.pi * (a_bore + t / 2) * t * L
    return J ** 2 * rho * Vw * fill


# bench balance of plant, kW electric [invented, vendor-class figures, as in c3-electron-lag-pinch]
BOP_KW = {"bench: turbo + scroll pumps": 1.5, "bench: controls, DAQ, diagnostics": 0.5,
          "bench: RF / beam supply idle": 1.0, "bench: gas handling (He-3 or B source)": 0.2}

POINTS = {   # pessimistic, nominal, optimistic
    "pessimistic": dict(eta_rf=0.40, eta_p=0.30, eta_i=0.40, eta_e=0.30, eta_th=0.05, k_sc=1.0, tau_e=1e-3,
                        Rw=0.6, beta=0.3, B_max=2.0),
    "nominal":     dict(eta_rf=0.60, eta_p=0.50, eta_i=0.60, eta_e=0.50, eta_th=0.10, k_sc=0.5, tau_e=1e-2,
                        Rw=0.8, beta=0.5, B_max=4.0),
    "optimistic":  dict(eta_rf=0.80, eta_p=0.70, eta_i=0.80, eta_e=0.70, eta_th=0.15, k_sc=0.2, tau_e=1e-1,
                        Rw=0.95, beta=0.8, B_max=6.0),
}


def ledger_point(fuel, Eb, Te, x_b, ne, p, name):
    q = point(fuel, Eb, Te, x_b, ne, p)
    V = q["V"]
    W = lambda k: q[k] * V * 1e-6               # noqa: E731   MW
    P_dc_el = p["eta_p"] * W("P_ch") + p["eta_i"] * (W("P_bi") + W("P_sc")) + p["eta_e"] * W("P_end")
    nonneutron = W("P_ch") + W("P_abs")
    eta_dc_eff = P_dc_el / nonneutron
    P_coil = coil_power(q["B"], GEOM["a"] + 0.05, 0.10, 1.0) * 1e-6
    extra = {k: v * 1e-3 for k, v in BOP_KW.items()}
    extra["coil cooling water (3 % of coil heat)"] = 0.03 * P_coil
    c = Concept(P_fus=W("P_fus"), f_n=W("P_n") / W("P_fus"), M_n=1.0, f_dc=1.0, eta_dc=eta_dc_eff,
                dc_waste_to_turbine=1.0, P_heat=W("P_abs"), eta_heat=p["eta_rf"], superconducting=False,
                P_coil_resistive=P_coil, R_eq=1.0, eta_th=p["eta_th"], extra_recirc=extra, name=name)
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    return q, r, P_coil


def best_ratios(fuel, p, ne=1e20):
    """Grid over E_b, Te, n_b/n_t for the largest Q_sci (density cancels except through B and tau_e)."""
    f = FUELS[fuel]
    At, Ab = f["targ"][0], f["beam"][0]
    Ecm_max = {"DHe3": 900.0, "pB": 5000.0, "DT": 550.0, "DD": 2000.0}[fuel]
    best = None
    for Eb in np.geomspace(30, Ecm_max * (Ab + At) / At, 70):
        for Te in np.geomspace(1.0, 2000.0, 60):
            for x_b in (0.03, 0.1, 0.3, 1.0, 3.0, 10.0):
                q = point(fuel, Eb, Te, x_b, ne, p)
                if best is None or q["Q_sci"] > best[0]:
                    best = (q["Q_sci"], Eb, Te, x_b)
    return best


def best_density(fuel, Eb, Te, x_b, p):
    """Largest n_e with B <= B_max (Q_eng rises with density because the coil and BOP are fixed)."""
    best = None
    for ne in np.geomspace(1e17, 1e22, 120):
        q = point(fuel, Eb, Te, x_b, ne, p)
        if q["B"] > p["B_max"]:
            break
        best = ne
    return best


def kw_report(r, P_coil):
    lines = [f"  {r['name']}: Q_eng {r['Q_eng']:.3g}, gross {r['P_gross']*1e3:.4g} kW "
             f"(direct {r['P_dc_el']*1e3:.4g}), recirc {r['P_recirc']*1e3:.4g} kW, net {r['P_net']*1e3:.4g} kW"]
    for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
        if v > 1e-9:
            lines.append(f"      {k:40s} {v*1e3:10.4g} kW")
    return "\n".join(lines)


def main():
    print("== c1-held-resonant-beam ==")
    print("-- cross-section check: own Bosch-Hale sigma(E) Maxwellian-averaged / physics.sigv_bh")
    for fuel, T, r in check_sigma():
        print(f"   {fuel:5s} T {T:5.0f} keV  ratio {r:.3f}")

    print("-- 1. ion-only Rider ratio R_ii = P_fus/P_drag(target ions) for a held beam, n_e 1e20, Te 100 keV")
    rows = {}
    for fuel in ("DT", "DD", "DHe3", "pB"):
        f = FUELS[fuel]
        Ecm_max = {"DHe3": 900.0, "pB": 5000.0, "DT": 550.0, "DD": 2000.0}[fuel]
        At, Ab = f["targ"][0], f["beam"][0]
        Es = np.geomspace(20, Ecm_max * (Ab + At) / At, 400)
        R = np.array([rider_ratio(fuel, E) for E in Es])
        i = int(np.argmax(R))
        rows[fuel] = (Es[i], R[i])
        print(f"   {f['name']:30s} max R_ii {R[i]:6.3f} at E_beam {Es[i]:7.0f} keV (lab)")

    print("-- 2. electron drag share at each fuel's R_ii optimum, n_e 1e20: P_be/P_bi vs Te, relativistic f_e(0) "
          "correction g_rel")
    for Te in (10.0, 50.0, 100.0, 300.0, 1000.0):
        line = f"   Te {Te:6.0f} keV  g_rel {g_rel(Te):5.2f} "
        for fuel in ("DHe3", "pB"):
            f = FUELS[fuel]
            Eb = rows[fuel][0]
            n_t = 1e20 / f["targ"][1]
            Pi, Pe, _ = drag(Eb, f["beam"], f["targ"], n_t, 1e20, Te)
            line += f"  {fuel}: P_be/P_bi {Pe / Pi:8.3f}"
        print(line)

    results = {}
    for pname, p in POINTS.items():
        print(f"\n== {pname} point: eta_rf {p['eta_rf']}, eta_p {p['eta_p']}, eta_i {p['eta_i']}, eta_e {p['eta_e']}, "
              f"eta_th {p['eta_th']}, k_sc {p['k_sc']}, tau_e {p['tau_e']} s, Rw {p['Rw']}, beta {p['beta']}, "
              f"B_max {p['B_max']} T")
        results[pname] = {}
        for fuel in ("DHe3", "pB", "DD", "DT"):
            Qs, Eb, Te, x_b = best_ratios(fuel, p)
            ne = best_density(fuel, Eb, Te, x_b, p)
            q, r, P_coil = ledger_point(fuel, Eb, Te, x_b, ne, p, f"{fuel} held beam ({pname})")
            results[pname][fuel] = (q, r, P_coil, Eb, Te, x_b, ne)
            print(f"-- {FUELS[fuel]['name']}: best Q_sci {q['Q_sci']:.3f} at E_beam {Eb:.0f} keV (E_cm {q['Ecm']:.0f}), "
                  f"Te {Te:.0f} keV, n_b/n_t {x_b}, n_e {ne:.3g} m^-3, B {q['B']:.2f} T, lnL_ii {q['lnL_i']:.1f}, Zeff {q['Zeff']:.2f}")
            V = q["V"]
            print("   per device (kW): " + ", ".join(f"{k[2:]} {q[k]*V*1e-3:.4g}" for k in
                  ("P_fus", "P_bi", "P_be", "P_sc", "P_br", "P_sy", "P_end", "P_ext", "P_abs")))
            print(f"   copper coil {P_coil*1e3:.4g} kW at {q['B']:.2f} T")
            print(kw_report(r, P_coil))
            # with a free superconducting magnet and no bench BOP: the physics ceiling of the scheme
            c_free = evaluate(Concept(P_fus=r["P_fus"], f_n=q["P_n"] / q["P_fus"], M_n=1.0, f_dc=1.0,
                                      eta_dc=r["P_dc_el"] / ((q["P_ch"] + q["P_abs"]) * V * 1e-6), P_heat=q["P_abs"] * V * 1e-6,
                                      eta_heat=p["eta_rf"], superconducting=False, R_eq=1.0, eta_th=p["eta_th"]),
                              Assumptions(P_site_ref=0.0))
            print(f"   ceiling (coil and bench BOP free): Q_eng {c_free['Q_eng']:.3f}")
            results[pname][fuel] += (c_free["Q_eng"],)

    # the bar: required total recovery at the D-He3 nominal optimum
    print("\n-- 3. what the bar needs (nominal D-He3 optimum, coil and BOP free): uniform recovery eta on every drag")
    q = results["nominal"]["DHe3"][0]
    for eta in (0.6, 0.7, 0.8, 0.9, 0.95):
        gross = eta * (q["P_ch"] + q["P_abs"])
        print(f"   eta_all {eta:.2f}, eta_rf 0.60: Q_eng {gross / (q['P_abs'] / 0.6):.3f};  eta_rf 0.80: "
              f"{gross / (q['P_abs'] / 0.8):.3f}")
    print("   Q_eng = eta_rec eta_rf (1 + P_ch/P_abs) -> needs eta_rec eta_rf >= 1/(1+Q_sci)")
    T0 = 300 * 1.380649e-23 / E_CH * 1e-3                   # keV
    Te_n = results["nominal"]["DHe3"][4]
    print(f"   second law: the drag heat sits at Te {Te_n:.1f} keV; the Carnot loss on recovering it against a 300 K "
          f"sink is T0/Te = {T0 / Te_n:.2e}, so the bound is set by real converters, not by entropy")
    for pname in POINTS:
        Qs = results[pname]["DHe3"][0]["Q_sci"]
        print(f"   {pname}: D-He3 Q_sci {Qs:.3f} -> eta_rec*eta_rf >= {1/(1+Qs):.3f}")

    # electron confinement is the [invented] input the optimum leans on: scan it
    print("\n-- 4. electron energy confinement scan, D-He3 and p-B11, other inputs nominal (tau_e -> inf is the "
          "radiation-only limit)")
    for fuel in ("DHe3", "pB"):
        for tau in (1e-3, 1e-2, 1e-1, 1.0, 10.0, 1e6):
            p = dict(POINTS["nominal"], tau_e=tau)
            Qs, Eb, Te, x_b = best_ratios(fuel, p)
            ne = best_density(fuel, Eb, Te, x_b, p)
            q, r, P_coil = ledger_point(fuel, Eb, Te, x_b, ne, p, "scan")
            print(f"   {fuel:5s} tau_e {tau:8.0e} s: Q_sci {q['Q_sci']:.3f} (Te {Te:6.0f} keV, E_beam {Eb:5.0f} keV, "
                  f"n_b/n_t {x_b}), Q_eng {r['Q_eng']:.3f}, coil {P_coil*1e3:.4g} kW")

    print("\n-- summary (fuel to build: D-He3; p-B11 shown; D-T reference)")
    for pname in POINTS:
        for fuel in ("DHe3", "pB", "DD", "DT"):
            q, r = results[pname][fuel][:2]
            print(f"   {pname:12s} {fuel:5s} Q_sci {q['Q_sci']:.3f}  Q_eng {r['Q_eng']:.3g}  ceiling {results[pname][fuel][-1]:.3f}")
    return results


if __name__ == "__main__":
    main()
