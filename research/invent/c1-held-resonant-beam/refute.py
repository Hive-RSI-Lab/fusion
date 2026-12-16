"""Refutation of c1-held-resonant-beam (wall C1). Imports the proposer's model.py and adds the channels it leaves out.

Run from the repo root:  .envs/sys/bin/python research/invent/c1-held-resonant-beam/refute.py   (about 1-2 min)

Corrections (each is printed on its own, then all together):
  R1 bucket leakage. An RF bucket is Hamiltonian: it can cancel the mean drag, never the diffusion (Liouville).
     Ions that straggle out of the bucket in energy, or scatter into the loss cone in pitch, are lost with E_b and
     must be replaced at E_b. k_sc is derived instead of chosen:
       energy straggling:  d<dE^2>/dt = (dE/dt) gamma_m E / lnL   (Coulomb dsigma/dT ~ 1/T^2 up to T_max =
         gamma_m E, gamma_m = 4 m_b m_t/(m_b+m_t)^2; Bohr-type straggling, e.g. Sigmund 2006, Particle
         Penetration and Radiation Effects, ch. 9) -> k_E = gamma_m/(lnL h^2), h = bucket half-height / E_b
         [h invented], times (1 + x_b Zb^2/Zt^2/gamma_m) for beam-beam scattering [extrapolated].
       pitch scattering:  for a fast test ion on field ions, nu_perp/nu_eps = m_t/m_b (NRL Plasma Formulary
         2019 p. 31-33, x >> 1 limits) -> k_pitch = c_rf (m_t/m_b)/dtheta^2, dtheta = pi/2 - asin(R_m^-1/2)
         [extrapolated; c_rf = RF pitch restoration, invented]. For p on B-11 m_t/m_b = 11.
  R2 open-end particle balance. The 0.6 m device is a mirror (the README calls it "mirror-class"). Target ions
     leave on tau_p = tau_ii(T_i) log10 R_m (classic simple-mirror scaling, Post, Nucl. Fusion 27 (1987) 1579)
     [extrapolated], tau_ii from the NRL formulary (2.09e7 T^1.5 A^0.5/(n lnL Z^4) s, eV, cm^-3). The target is
     not cold: T_i comes from the target energy balance (drag heating = 2 T_i per escaping ion + ion-electron
     exchange). Ambipolarity: electrons leave at the ion rate, each carrying (phi/Te + 1) Te, phi/Te 3-5
     [extrapolated, Post 1987]. Target pressure n_t T_i is added to beta. Refuelling ionisation costs E_iz
     50 eV per ion from the electrons [extrapolated, Stangeby 2000, The Plasma Boundary of Magnetic Fusion
     Devices, ch. 1: ~30 eV per D at Te > 10 eV; He and B more].
  R3 mirror coils. A mirror needs throat fields R_m B. Coil set: central solenoid 0.5 m long (bore 0.2-0.3 m)
     (build 0.3 m) plus two end coils 0.3 m long at z = +-0.40 m, bore a/sqrt(R_m) + 0.03 m, 0.2 m build; the two current
     densities are solved so that B(0) = B and B(z_m) = R_m B (exact on-axis field of thick solenoids). Same
     rho 2.0e-8 ohm m and fill 0.8 as the proposer. Overall length 1.1 m.
  R4 converters. Measured plasma direct conversion of a mirror end loss: single stage on TMX, 48 % net
     (Barr & Moir, Nucl. Technol./Fusion 3 (1983) 98) [measured]. eta_i 0.35 / 0.48 / 0.60. No electron
     end-loss converter has been measured: eta_e 0.10 (ORC only) / 0.30 / 0.48 [invented].
  R5 product escape geometry. 14.7 MeV protons from D-He3 have a gyroradius of 0.14 m at 4 T, about the plasma
     radius: products whose gyro-diameter 2 r_L sin(theta) exceeds the gap to the wall hit the side wall in
     their first orbit and become heat (eta_th), not end-converter current [extrapolated geometry].
  R6 gas throughput. The ambipolar ion loss must be pumped: 0.1 kW per mbar L/s [invented, turbo + backing
     vendor class]. He-3 burn and throughput are printed.
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("hrb", os.path.join(HERE, "model.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
ph, Concept, evaluate, Assumptions = M.ph, M.Concept, M.evaluate, M.Assumptions
E_CH, AMU, MU0, KB = M.E_CH, M.AMU, M.MU0, 1.380649e-23

A_PL, L_PL = M.GEOM["a"], M.GEOM["L"]
V_PL = np.pi * A_PL ** 2 * L_PL

# fusion products (energy MeV, mass amu, charge, share of P_ch)
PRODUCTS = {"DHe3": [(14.68, 1.007, 1, 0.80), (3.67, 4.003, 2, 0.20)],
            "pB": [(2.89, 4.003, 2, 1.0)],
            "DT": [(3.52, 4.003, 2, 1.0)],
            "DD": [(3.02, 1.007, 1, 0.55), (1.01, 3.016, 1, 0.18), (0.82, 3.016, 2, 0.27)]}

CORR = {   # pessimistic / nominal / optimistic corrections
    "pessimistic": dict(h=0.2, c_rf=1.5, R_m=3.0, phi_hat=5.0, eta_i=0.35, eta_e=0.10, E_iz=0.05),
    "nominal":     dict(h=0.3, c_rf=1.0, R_m=3.0, phi_hat=4.0, eta_i=0.48, eta_e=0.30, E_iz=0.05),
    "optimistic":  dict(h=0.5, c_rf=0.5, R_m=4.0, phi_hat=3.0, eta_i=0.60, eta_e=0.48, E_iz=0.05),
}
ALL_ON = dict(R1=True, R2=True, R3=True, R4=True, R5=True, R6=True)


# ------------------------------------------------------------------ coils
def bz_thick(z, zc, a1, a2, L, Jl):
    """On-axis field of a thick uniform solenoid (smeared current density Jl = J*fill), centred at zc."""
    def term(u):
        return u * np.log((a2 + np.sqrt(a2 ** 2 + u ** 2)) / (a1 + np.sqrt(a1 ** 2 + u ** 2)))
    return 0.5 * MU0 * Jl * (term(z - zc + L / 2) - term(z - zc - L / 2))


def coil_set_power(B, R_m, fill=0.8, rho=2.0e-8):
    """Central solenoid (0.5 m long, bore 0.20-0.50 m) + two mirror coils (0.30 m long, bore a/sqrt(R_m) + 0.03 m,
    0.20 m build) centred at z = +-0.40 m; overall length 1.1 m. This shape was the cheapest of a small search
    over lengths and builds (see critique.md; the Fabry optimum, G = 0.179, Montgomery 1969, gives about 8 MW
    per 12 T throat coil alone). Returns (P_W, J_central, J_mirror), J in conductor A/m^2."""
    cs = (0.20, 0.50, 0.50, 0.0)
    a1m = A_PL / np.sqrt(R_m) + 0.03
    mc = (a1m, a1m + 0.20, 0.30, 0.40)
    zs = (0.0, mc[3])
    G = np.zeros((2, 2))
    for i, z in enumerate(zs):
        G[i, 0] = bz_thick(z, 0.0, cs[0], cs[1], cs[2], 1.0)
        G[i, 1] = bz_thick(z, mc[3], mc[0], mc[1], mc[2], 1.0) + bz_thick(z, -mc[3], mc[0], mc[1], mc[2], 1.0)
    Jl = np.linalg.solve(G, np.array([B, R_m * B]))
    Jl = np.maximum(Jl, 0.0)
    vol_c = np.pi * (cs[1] ** 2 - cs[0] ** 2) * cs[2]
    vol_m = 2 * np.pi * (mc[1] ** 2 - mc[0] ** 2) * mc[2]
    P = (Jl[0] ** 2 * vol_c + Jl[1] ** 2 * vol_m) * rho / fill
    return P, Jl[0] / fill, Jl[1] / fill


def coil_long_finite(B, fill=0.8, rho=2.0e-8):
    """The proposer's 1.0 m solenoid (bore 0.2-0.3 m) with the exact finite-length centre field, no mirror."""
    Jl = B / bz_thick(0.0, 0.0, 0.20, 0.30, 1.0, 1.0)
    return Jl ** 2 * np.pi * (0.30 ** 2 - 0.20 ** 2) * 1.0 * rho / fill


# ------------------------------------------------------------------ plasma point with the corrections
def tau_ii(n_i, T_keV, A, Z, lnL=20.0):
    return 2.09e7 * (T_keV * 1e3) ** 1.5 * np.sqrt(A) / (n_i * 1e-6 * lnL * Z ** 4)


def k_leak(fuel, x_b, lnL, c, on=True):
    if not on:
        return None
    (Ab, Zb), (At, Zt) = M.FUELS[fuel]["beam"], M.FUELS[fuel]["targ"]
    gam = 4 * Ab * At / (Ab + At) ** 2
    k_E = gam / (lnL * c["h"] ** 2) * (1 + x_b * Zb ** 2 / Zt ** 2 / gam)
    dth = np.pi / 2 - np.arcsin(1 / np.sqrt(c["R_m"]))
    k_p = c["c_rf"] * (At / Ab) / dth ** 2
    return k_E + k_p


def f_direct(fuel, B):
    """Share of charged-product power that leaves along B (end converter) rather than hitting the side wall in
    the first gyration: isotropic birth at r = a/sqrt(2), wall at a + 0.05 m."""
    gap = A_PL + 0.05 - A_PL / np.sqrt(2)
    tot = 0.0
    for E, A, Z, w in PRODUCTS[fuel]:
        v = np.sqrt(2 * E * 1e6 * E_CH / (A * AMU))
        rL = A * AMU * v / (Z * E_CH * B)
        s = min(1.0, gap / (2 * rL))                     # sin(theta) below which the orbit clears the wall
        tot += w * (1 - np.sqrt(1 - s ** 2))             # isotropic: fraction with |cos| > sqrt(1-s^2)
    return tot


def point_c(fuel, Eb, Te, x_b, ne, p, c, on):
    f = M.FUELS[fuel]
    (Ab, Zb), (At, Zt) = f["beam"], f["targ"]
    n_t = ne / (Zt + x_b * Zb)
    n_b = x_b * n_t
    Ecm = Eb * At / (Ab + At)
    s, Ech, En = M.sigma(fuel, Ecm)
    v = np.sqrt(2 * Eb * 1e3 * E_CH / (Ab * AMU))
    P_fus = n_b * n_t * s * v * (Ech + En)
    P_ch = n_b * n_t * s * v * Ech
    Pi1, Pe1, lnL_i = M.drag(Eb, f["beam"], f["targ"], n_t, ne, Te)
    P_bi, P_be = n_b * Pi1, n_b * Pe1
    k = k_leak(fuel, x_b, lnL_i, c, on["R1"])
    k_sc = p["k_sc"] if k is None else k
    P_sc = k_sc * P_bi
    Zeff = (n_t * Zt ** 2 + n_b * Zb ** 2) / ne
    P_br = ph.brems_rider(ne, Te, Zeff)
    P_end_tau = 1.5 * ne * Te * 1e3 * E_CH / p["tau_e"]
    J = 1e3 * E_CH
    if on["R2"]:
        Ti = np.geomspace(0.01, max(Eb, 0.02), 400)
        lnL = 20.0
        tp = tau_ii(n_t, Ti, At, Zt, lnL) * np.log10(c["R_m"])
        loss = n_t * 2.0 * Ti * J / tp
        pie = ph.p_ie(ne, Te, Ti, [(n_t, At, Zt)])             # ion -> electron, + when Ti > Te
        fT = P_bi - loss - pie
        idx = np.where(np.sign(fT[:-1]) != np.sign(fT[1:]))[0]
        if len(idx):
            i = idx[-1]
            T_i, P_ext_i = Ti[i], 0.0
        else:
            i = int(np.argmax(fT))
            T_i, P_ext_i = Ti[i], max(0.0, -fT[i])
        tau_p = tp[i]
        p_ie = pie[i]
        G_t = n_t / tau_p
        G_b = P_sc / (Eb * J)
        G_e = Zt * G_t + Zb * G_b
        P_end_req = max(P_end_tau, G_e * (c["phi_hat"] + 1) * Te * J)
        P_iz = G_t * c["E_iz"] * J
    else:
        T_i, P_ext_i, p_ie, tau_p, G_t, G_b, P_iz = 0.0, 0.0, 0.0, np.inf, 0.0, 0.0, 0.0
        P_end_req = P_end_tau
    p_tot = ne * Te * J + n_t * T_i * J + (2.0 / 3.0) * n_b * Eb * J
    B = np.sqrt(2 * MU0 * p_tot / p["beta"])
    P_sy = ph.p_syn_albajar(0.5, A_PL, 1.0, B, ne, Te, p["Rw"], 0.5, 1.0) / V_PL
    src = P_be + p_ie
    sinks = P_br + P_sy + P_iz + P_end_req
    P_ext_e = max(0.0, sinks - src)
    P_end = src + P_ext_e - P_br - P_sy - P_iz
    P_ion_out = P_bi + P_ext_i - p_ie
    P_abs = P_bi + P_be + P_sc + P_ext_e + P_ext_i
    return dict(P_fus=P_fus, P_ch=P_ch, P_n=P_fus - P_ch, P_bi=P_bi, P_be=P_be, P_sc=P_sc, P_br=P_br, P_sy=P_sy,
                P_end=P_end, P_ext=P_ext_e + P_ext_i, P_ext_i=P_ext_i, P_ion=P_ion_out, P_iz=P_iz, P_abs=P_abs,
                Q_sci=P_fus / P_abs, B=B, n_t=n_t, n_b=n_b, T_i=T_i, tau_p=tau_p, G_t=G_t, G_b=G_b, k_sc=k_sc,
                Ecm=Ecm, lnL_i=lnL_i)


def ledger_c(fuel, q, p, c, on, name="refute"):
    W = lambda x: x * V_PL * 1e-6                                  # noqa: E731  MW
    eta_i = c["eta_i"] if on["R4"] else p["eta_i"]
    eta_e = c["eta_e"] if on["R4"] else p["eta_e"]
    fd = f_direct(fuel, q["B"]) if on["R5"] else 1.0
    P_dc_el = p["eta_p"] * fd * W(q["P_ch"]) + eta_i * (W(q["P_ion"]) + W(q["P_sc"])) + eta_e * W(q["P_end"])
    nonneutron = W(q["P_ch"]) + W(q["P_abs"])
    if on.get("coilfree"):
        P_coil, Jc, Jm = 0.0, np.nan, np.nan
    elif on["R3"]:
        P_coil, Jc, Jm = coil_set_power(q["B"], c["R_m"])
    else:
        P_coil, Jc, Jm = M.coil_power(q["B"], A_PL + 0.05, 0.10, 1.0), np.nan, np.nan
    P_coil *= 1e-6
    extra = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    extra["coil cooling water (3 % of coil heat)"] = 0.03 * P_coil
    thr = (q["G_t"] + q["G_b"]) * V_PL * KB * 300 * 10.0            # mbar L/s at 300 K
    if on["R6"]:
        extra["gas throughput pumping (0.1 kW per mbar L/s)"] = 0.1 * thr * 1e-3
    cc = Concept(P_fus=W(q["P_fus"]), f_n=q["P_n"] / q["P_fus"], M_n=1.0, f_dc=1.0, eta_dc=P_dc_el / nonneutron,
                 dc_waste_to_turbine=1.0, P_heat=W(q["P_abs"]), eta_heat=p["eta_rf"], superconducting=False,
                 P_coil_resistive=P_coil, R_eq=1.0, eta_th=p["eta_th"], extra_recirc=extra, name=name)
    r = evaluate(cc, Assumptions(P_site_ref=0.0))
    r.update(P_coil=P_coil, Jc=Jc, Jm=Jm, f_dir=fd, thr=thr)
    return r


def optimise(fuel, p, c, on, nE=28, nT=22, mode="qsci"):
    """Best point over E_b, Te, n_b/n_t with n_e raised until B = B_max. mode "qsci" maximises Q_sci (the
    proposer's own search criterion); mode "qeng" maximises Q_eng directly, which exposes the recycling
    artefact: the Q_eng optimum is a fusion-free power recirculator."""
    f = M.FUELS[fuel]
    At, Ab = f["targ"][0], f["beam"][0]
    Ecm_max = {"DHe3": 900.0, "pB": 5000.0, "DT": 550.0, "DD": 2000.0}[fuel]
    best = None
    for Eb in np.geomspace(60, Ecm_max * (Ab + At) / At, nE):
        for Te in np.geomspace(1.0, 300.0, nT):
            for x_b in (0.1, 0.3, 1.0, 3.0):
                lo, hi = 1e17, 1e22
                if point_c(fuel, Eb, Te, x_b, lo, p, c, on)["B"] > p["B_max"]:
                    continue
                for _ in range(22):
                    mid = np.sqrt(lo * hi)
                    if point_c(fuel, Eb, Te, x_b, mid, p, c, on)["B"] > p["B_max"]:
                        hi = mid
                    else:
                        lo = mid
                q = point_c(fuel, Eb, Te, x_b, lo, p, c, on)
                r = ledger_c(fuel, q, p, c, on)
                key = "Q_eng" if mode == "qeng" else "Q_sci"
                src = r if mode == "qeng" else q
                if best is None or src[key] > (best[0] if mode == "qeng" else best[1])[key]:
                    best = (r, q, Eb, Te, x_b, lo)
    return best


def no_fusion(fuel, q, p, c, on):
    """Same point with the fusion power scaled to zero: what the ledger gives a pure power recirculator."""
    z = dict(q, P_fus=q["P_fus"] * 1e-12, P_ch=q["P_ch"] * 1e-12, P_n=q["P_n"] * 1e-12)
    return ledger_c(fuel, z, p, c, on)["Q_eng"]


def show(tag, best, fuel=None, p=None, c=None, on=None):
    r, q, Eb, Te, x_b, ne = best
    if fuel is not None:
        tag = tag + f" [no-fusion Q_eng {no_fusion(fuel, q, p, c, on):.3f}]"
    print(f"   {tag:52s} Q_eng {r['Q_eng']:.3f}  Q_sci {q['Q_sci']:.3f}  (E_b {Eb:.0f} keV, Te {Te:.1f} keV, "
          f"n_b/n_t {x_b}, n_e {ne:.3g}, B {q['B']:.2f} T, T_i {q['T_i']:.1f} keV, k_sc {q['k_sc']:.2f}, "
          f"coil {r['P_coil']*1e3:.0f} kW)")


def main():
    print("== refute c1-held-resonant-beam ==")
    pn, cn = M.POINTS["nominal"], CORR["nominal"]
    # 0. proposer's nominal D-He3 point and the coil-only checks
    q0, r0, Pc0 = M.ledger_point("DHe3", 483.0, 6.0, 1.0, 1.72e20, pn, "proposer")
    print(f"-- 0. proposer nominal D-He3 reproduced: Q_eng {r0['Q_eng']:.3f}, Q_sci {q0['Q_sci']:.3f}, B "
          f"{q0['B']:.2f} T, coil {Pc0*1e3:.0f} kW")
    B = q0["B"]
    Jl = B / (MU0 * 0.10 * 0.8)
    print(f"   coil at {B:.2f} T: ideal long solenoid {Pc0*1e3:.0f} kW (J {Jl/1e6:.0f} A/mm^2); same 1.0 m coil, "
          f"exact finite-length centre field {coil_long_finite(B)*1e-3:.0f} kW")
    for Rm in (2.0, 3.0, 4.0):
        P, Jc, Jm = coil_set_power(B, Rm)
        print(f"   mirror coil set R_m {Rm:.0f}: {P*1e-3:.0f} kW (central J {Jc/1e6:.0f} A/mm^2, mirror J "
              f"{Jm/1e6:.0f} A/mm^2)")
    P_fus_W = q0["P_fus"] * V_PL
    burn = P_fus_W / (18.35e6 * E_CH) * 3.016 * AMU * 86400 * 1e6        # mg/day
    print(f"   He-3 burn at P_fus {P_fus_W/1e3:.0f} kW: {burn:.1f} mg/day (README: 'micrograms per day')")

    # 1. leakage coefficients
    print("-- 1. derived bucket-leak coefficient k_sc (proposer: 1.0 / 0.5 / 0.2)")
    for fuel in ("DHe3", "pB"):
        x_b = 1.0 if fuel == "DHe3" else 3.0
        print("   " + fuel + ": " + ", ".join(f"{n} {k_leak(fuel, x_b, 23.0, CORR[n]):.2f}" for n in CORR))

    # 2. one correction at a time, nominal D-He3, Q_eng-optimised
    off = {k: False for k in ALL_ON}
    print("-- 2a. recycling artefact: nominal D-He3, Q_eng maximised directly (proposer physics, then all fixes)")
    show("proposer physics, Q_eng search", optimise("DHe3", pn, cn, off, mode="qeng"), "DHe3", pn, cn, off)
    show("all corrections, Q_eng search", optimise("DHe3", pn, cn, ALL_ON, mode="qeng"), "DHe3", pn, cn, ALL_ON)
    print("-- 2b. nominal D-He3, Q_sci-optimised (the proposer's criterion), corrections one at a time")
    show("none (proposer physics)", optimise("DHe3", pn, cn, off), "DHe3", pn, cn, off)
    for k in ALL_ON:
        o = dict(off, **{k: True})
        show(f"only {k}", optimise("DHe3", pn, cn, o), "DHe3", pn, cn, o)
    full = {}
    print("-- 3. all corrections, each point, D-He3 and p-B11 (D-T reference)")
    for name in ("pessimistic", "nominal", "optimistic"):
        for fuel in ("DHe3", "pB", "DT"):
            b = optimise(fuel, M.POINTS[name], CORR[name], ALL_ON)
            full[(name, fuel)] = b
            show(f"{name} {fuel}", b, fuel, M.POINTS[name], CORR[name], ALL_ON)
            r, q = b[0], b[1]
            if fuel == "DHe3":
                V = V_PL * 1e-3
                print(f"      kW: P_fus {q['P_fus']*V:.4g}, P_bi {q['P_bi']*V:.4g}, P_be {q['P_be']*V:.4g}, P_sc "
                      f"{q['P_sc']*V:.4g}, P_ext {q['P_ext']*V:.4g}, P_end {q['P_end']*V:.4g}, P_ion {q['P_ion']*V:.4g}"
                      f"; tau_p {q['tau_p']*1e3:.3g} ms, f_dir {r['f_dir']:.2f}, throughput {r['thr']:.3g} mbar L/s; "
                      f"gross {r['P_gross']*1e3:.4g} kW, recirc {r['P_recirc']*1e3:.4g} kW")
    # 4. coil-free ceiling with all physics corrections (structural bound eta_rf*eta_rec*(1+Q_sci))
    print("-- 4. coils free (bench loads kept), all physics corrections, and the structural ceiling")
    for name in ("pessimistic", "nominal", "optimistic"):
        r, q = full[(name, "DHe3")][:2]
        p, c = M.POINTS[name], CORR[name]
        bound = p["eta_rf"] * max(c["eta_i"], c["eta_e"], p["eta_p"]) * (1 + q["Q_sci"])
        cf = dict(ALL_ON, coilfree=True)
        rc = ledger_c("DHe3", q, p, c, cf)
        print(f"   {name}: D-He3 Q_sci {q['Q_sci']:.3f}; coil-free Q_eng {rc['Q_eng']:.3f} (no-fusion "
              f"{no_fusion('DHe3', q, p, c, cf):.3f}); bound eta_rf * max(eta) * (1 + Q_sci) = {bound:.3f}")
    print("-- summary")
    for (name, fuel), b in full.items():
        print(f"   {name:12s} {fuel:5s} Q_sci {b[1]['Q_sci']:.3f}  Q_eng {b[0]['Q_eng']:.3f}")


if __name__ == "__main__":
    main()
