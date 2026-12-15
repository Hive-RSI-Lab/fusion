"""Shared constants, Bosch-Hale reactivities and the round-1 Q_eng ledger.

All numbers here are either physical constants, cited fits (Bosch & Hale 1992),
or the round-1 ledger assumptions (tagged [N] in the README).
"""
import json, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
DATA = os.path.join(ROOT, "data")

MU0 = 4e-7 * math.pi
QE = 1.602176634e-19
MEV = 1e6 * QE
KB_EV = QE  # J per eV

# Fusion energies (MeV)
E_DT = 17.59
E_DDN = 3.27   # D(d,n)He3
E_DDP = 4.03   # D(d,p)T
E_PB = 8.68
# D-D energy released per emitted neutron (both branches, ~equal rates) [N conversion]
E_PER_DD_NEUTRON_J = (E_DDN + E_DDP) * MEV
E_PER_DT_NEUTRON_J = E_DT * MEV

# ---------------- Bosch-Hale 1992 (sigma v in cm^3/s, T in keV) -------------
_BH = {
    "DT":  dict(BG=34.3827, mrc2=1124656., C=[1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]),
    "DDn": dict(BG=31.3970, mrc2=937814., C=[5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0]),
    "DDp": dict(BG=31.3970, mrc2=937814., C=[5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0]),
}


def sigv(reac, T_keV):
    """Bosch-Hale Maxwellian reactivity in m^3/s. Valid 0.2-100 keV; clipped."""
    p = _BH[reac]
    C1, C2, C3, C4, C5, C6, C7 = p["C"]
    T = np.clip(np.asarray(T_keV, dtype=float), 0.2, 100.0)
    theta = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (p["BG"] ** 2 / (4 * theta)) ** (1.0 / 3.0)
    sv = C1 * theta * np.sqrt(xi / (p["mrc2"] * T ** 3)) * np.exp(-3 * xi)
    return sv * 1e-6


def bh_selfcheck():
    """Bosch-Hale Table VIII values at 10 keV (cm^3/s): DT 1.136e-16."""
    return {"DT_10keV_cm3s": float(sigv("DT", 10.0) * 1e6), "DT_ref": 1.136e-16}


# ---------------- Round-1 ledger (research/novel/r1/pulsed-power.md) ----------
LEDGER = dict(eta_th=0.40, M=1.15, eta_ch=0.90, eta_rt=0.85, f_aux=0.05)


def q_eng(E_bank, E_chamber, E_fus, f_n, r=0.0, E_dc=0.0, **kw):
    """Round-1 pulsed-power ledger.

    Q_eng = (eta_th*E_heat + E_rec + E_dc) / (E_bank/eta_ch + f_aux*eta_th*E_heat)
    E_heat = M*f_n*E_fus + (1-f_n)*E_fus + (1-r)*E_chamber
    E_rec  = r*eta_rt*E_chamber   (recovered drive: recycled, pays eta_rt)
    E_bank: energy drawn from the store per shot; E_chamber: energy delivered
    to the chamber (ends as heat unless recovered).
    """
    p = dict(LEDGER); p.update(kw)
    E_heat = p["M"] * f_n * E_fus + (1 - f_n) * E_fus + (1 - r) * E_chamber
    num = p["eta_th"] * E_heat + r * p["eta_rt"] * E_chamber + E_dc
    den = E_bank / p["eta_ch"] + p["f_aux"] * p["eta_th"] * E_heat
    return num / den


def qsci_needed(E_bank_over_chamber=1.0, f_n=0.8, r=0.0, **kw):
    """Fusion gain E_fus/E_chamber needed for Q_eng = 1 (bisection)."""
    lo, hi = 0.0, 1e6
    if q_eng(E_bank_over_chamber, 1.0, 0.0, f_n, r, **kw) >= 1:
        return 0.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if q_eng(E_bank_over_chamber, 1.0, mid, f_n, r, **kw) >= 1:
            hi = mid
        else:
            lo = mid
    return hi


def save(name, obj):
    os.makedirs(RES, exist_ok=True)
    path = os.path.join(RES, name)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))
    return path
