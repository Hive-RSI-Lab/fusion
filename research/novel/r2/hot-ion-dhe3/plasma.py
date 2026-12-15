"""1.5-D (prescribed-profile, radially resolved) two-temperature evaluator.

Profiles: n(rho) = n0 (1-rho^2)^an, T(rho) = T0 (1-rho^2)^aT, Te/Ti fixed in radius.
Volume element dV = V 2 rho drho with V = 2 pi^2 R a^2 kappa.
Composition fractions are relative to n_e and constant in radius.
Returns global powers (W), stored energies (J) and fast-ion heating splits.
"""
import numpy as np
from physics import (sigv_bh, Q, PRODUCTS, NEUTRON, MEV, E_CH, brems_stott, brems_rider,
                     p_syn_albajar, p_ie, stix_Ec, stix_ion_fraction)

SPECIES = {  # name: (A, Z)
    "D": (2.0141, 1), "He3": (3.0160, 2), "T": (3.0160, 1), "a": (4.0026, 2),
    "p": (1.0073, 1), "Be": (9.0122, 4),
}


def grid(n=201):
    rho = np.linspace(0.0, 1.0, n)
    return rho


def vint(f, rho, V):
    return np.trapezoid(f * 2 * rho, rho) * V


def evaluate(geom, ne0, Ti0, Te0, frac, an=0.5, aT=1.0, Rw=0.9, brems="stott", n=201,
             Rw_list=None):
    """geom: dict R, a, kappa, B. frac: dict of n_j/n_e for D, He3, T, a, p, Be."""
    R, a, kap, B = geom["R"], geom["a"], geom["kappa"], geom["B"]
    V = 2 * np.pi ** 2 * R * a ** 2 * kap
    rho = grid(n)
    s = np.clip(1 - rho ** 2, 0, None)
    ne = ne0 * s ** an + 1e14          # tiny floor avoids log(0) at the edge
    Ti = Ti0 * s ** aT + 1e-3
    Te = Te0 * s ** aT + 1e-3
    nj = {k: frac.get(k, 0.0) * ne for k in SPECIES}
    ions = [(nj[k], SPECIES[k][0], SPECIES[k][1]) for k in SPECIES if frac.get(k, 0.0) > 0]
    ni_tot = sum(nj.values())
    Zeff = sum(frac.get(k, 0.0) * SPECIES[k][1] ** 2 for k in SPECIES)

    # reaction rates (m^-3 s^-1)
    rate = {
        "DHe3": nj["D"] * nj["He3"] * sigv_bh("DHe3", Ti),
        "DDn": 0.5 * nj["D"] ** 2 * sigv_bh("DDn", Ti),
        "DDp": 0.5 * nj["D"] ** 2 * sigv_bh("DDp", Ti),
        "DT": nj["D"] * nj["T"] * sigv_bh("DT", Ti),
    }
    out = {"V": V, "Zeff": Zeff, "ne0": ne0, "Ti0": Ti0, "Te0": Te0}
    P_fus = P_n = 0.0
    P_ch_other_ion = P_ch_other = 0.0
    P_p = 0.0
    P_p_coll_ion = 0.0
    for r, rr in rate.items():
        Pr = vint(rr * Q[r] * MEV, rho, V)
        out["P_" + r] = Pr
        P_fus += Pr
        P_n += vint(rr * NEUTRON[r] * MEV, rho, V)
        for name, E0, Af, Zf in PRODUCTS[r]:
            Ec = stix_Ec(Te, Af, ions, ne)
            fi = stix_ion_fraction(E0 * 1e3, Ec)
            pk = rr * E0 * MEV
            if r == "DHe3" and name == "p":   # the 14.7 MeV proton: channelling target
                P_p += vint(pk, rho, V)
                P_p_coll_ion += vint(pk * fi, rho, V)
            else:
                P_ch_other += vint(pk, rho, V)
                P_ch_other_ion += vint(pk * fi, rho, V)
    out.update(P_fus=P_fus, P_n=P_n, P_ch=P_fus - P_n, P_p=P_p,
               fcoll_p=P_p_coll_ion / P_p if P_p > 0 else 0.0,
               P_other=P_ch_other, P_other_ion=P_ch_other_ion)
    out["P_br_stott"] = vint(brems_stott(ne, Te, Zeff), rho, V)
    out["P_br_rider"] = vint(brems_rider(ne, Te, Zeff), rho, V)
    out["P_br"] = out["P_br_" + brems]
    if Rw_list is None:
        out["P_syn"] = p_syn_albajar(R, a, kap, B, ne0, Te0, Rw, an, aT)
    else:
        out["P_syn"] = np.array([p_syn_albajar(R, a, kap, B, ne0, Te0, w, an, aT) for w in Rw_list])
    out["P_ie"] = vint(p_ie(ne, Te, Ti, ions), rho, V)
    out["W_i"] = vint(1.5 * ni_tot * Ti * 1e3 * E_CH, rho, V)
    out["W_e"] = vint(1.5 * ne * Te * 1e3 * E_CH, rho, V)
    out["ne_avg"] = vint(ne, rho, V) / V
    out["ne_line"] = np.trapezoid(ne, rho)
    out["beta_t"] = 2 * 4e-7 * np.pi * (out["W_i"] + out["W_e"]) / 1.5 / V / B ** 2
    # fuel mass for IPB98
    fuel = {k: frac.get(k, 0.0) for k in ("D", "He3", "T")}
    out["M"] = sum(fuel[k] * SPECIES[k][0] for k in fuel) / max(sum(fuel.values()), 1e-30)
    return out


def ne0_from_beta(beta, B, Ti0, r, frac, an, aT):
    """Peak density for a target volume-averaged toroidal beta."""
    fi = sum(frac.values())
    p_avg = beta * B ** 2 / (2 * 4e-7 * np.pi)
    shape = 1.0 / (1 + an + aT)     # <(1-rho^2)^(an+aT)> over dV = V 2 rho drho
    return p_avg / (Ti0 * 1e3 * E_CH * (r + fi) * shape)


def dhe3_fractions(x, fa, fp, fBe, fT=0.0):
    """n_j/n_e for D-He3 with n_He3/n_D = x and ash fractions of n_e."""
    rest = 1 - 2 * fa - fp - 4 * fBe - fT
    fD = rest / (1 + 2 * x)
    return {"D": fD, "He3": x * fD, "T": fT, "a": fa, "p": fp, "Be": fBe}
