"""Shared physics for the killed-second-look track.

Units SI unless the name says otherwise (T_keV, E_keV).
"""
import json, math, os, sys
import numpy as np

e = 1.602176634e-19
me = 9.1093837e-31
mp = 1.67262192e-27
amu = 1.66053907e-27
eps0 = 8.8541878128e-12
mu0 = 4e-7 * math.pi
kB = 1.380649e-23
E_DT = 17.59e6 * e          # J per D-T reaction
E_ALPHA = 3.52e6 * e
F_N_DT = 14.07 / 17.59

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
RESULTS = os.path.join(TRACK, "results")
REPO = os.path.abspath(os.path.join(TRACK, "..", "..", "..", ".."))
os.makedirs(RESULTS, exist_ok=True)


def save(name, obj):
    """Write a JSON result into results/ (numpy values converted)."""
    def conv(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.bool_,)):
            return bool(o)
        raise TypeError(type(o))
    p = os.path.join(RESULTS, name)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, default=conv)
    return p


# ---------------------------------------------------------------- reactivities, Bosch & Hale NF 32 (1992) 611
_BH = {
    "DT": dict(BG=34.3827, mrc2=1124656, C=(1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5)),
    "DDn": dict(BG=31.3970, mrc2=937814, C=(5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0)),
    "DDp": dict(BG=31.3970, mrc2=937814, C=(5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0)),
}


def sigv(T_keV, r="DT"):
    """Maxwellian <sigma v> in m^3/s, Bosch-Hale fit (valid 0.2-100 keV)."""
    p = _BH[r]
    C1, C2, C3, C4, C5, C6, C7 = p["C"]
    T = np.asarray(T_keV, float)
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (p["BG"] ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * np.sqrt(xi / (p["mrc2"] * T ** 3)) * np.exp(-3 * xi) * 1e-6


def sigv_DD(T_keV):
    return sigv(T_keV, "DDn") + sigv(T_keV, "DDp")


# ---------------------------------------------------------------- collision times, NRL Plasma Formulary
def lnL(n, T_keV):
    T_eV = np.asarray(T_keV) * 1e3
    return 24 - np.log(np.sqrt(np.asarray(n) * 1e-6) / T_eV)


def tau_ii(n, T_keV, mu=2.5, Z=1):
    """Ion-ion collision time (s), NRL: 2.09e7 T^1.5 mu^0.5 / (n_cm3 lnL Z^4)."""
    T_eV = np.asarray(T_keV) * 1e3
    return 2.09e7 * T_eV ** 1.5 * np.sqrt(mu) / (np.asarray(n) * 1e-6 * lnL(n, T_keV) * Z ** 4)


def tau_e(n, T_keV):
    """Electron collision time (s), NRL: 3.44e5 T^1.5 / (n_cm3 lnL)."""
    T_eV = np.asarray(T_keV) * 1e3
    return 3.44e5 * T_eV ** 1.5 / (np.asarray(n) * 1e-6 * lnL(n, T_keV))


def tau_eq_ie(n, Te_keV, mu=2.5):
    """Ion-electron energy equilibration time (s) for Ti close to or below Te-ish regime:
    tau_eq = (m_i / 2 m_e) tau_e  (Spitzer)."""
    return mu * amu / (2 * me) * tau_e(n, Te_keV)


def tau_slow_e(n, Te_keV, mu=2.5):
    """Fast-ion slowing-down time on electrons (s), Spitzer: (m_i/m_e) tau_e * (3 sqrt(pi)/4)/... ~ 6.27e14 A Te^1.5/(Z^2 n lnL)."""
    T_eV = np.asarray(Te_keV) * 1e3
    return 6.27e14 * mu * T_eV ** 1.5 / (np.asarray(n) * lnL(n, Te_keV))


def brems(ne, T_keV, Zeff=1.0):
    """Bremsstrahlung power density W/m^3 (5.35e-37 ne^2 Zeff sqrt(T_keV))."""
    return 5.35e-37 * ne ** 2 * Zeff * np.sqrt(T_keV)


# ---------------------------------------------------------------- lab plant ledger
def lab_plant():
    """Import the lab ledger reactor/plant.py (repo-relative)."""
    sys.path.insert(0, os.path.join(REPO, "reactor"))
    import plant  # noqa
    return plant


def generic_ledger(P_fus, P_th_extra, P_hcd_el, P_dc_el=0.0, P_cryo=3.0, R_size=1.0,
                   M_n=1.2, eta_th=0.40, f_pump=0.01, f_site=0.0435, p_fuel=15.2 / 2000,
                   P_magnet_ps=2.0, P_site_fixed=10.0, fuel="DT"):
    """Ledger for non-tokamak concepts, using the same constants as reactor/plant.py Assumptions.
    P_th_extra: thermal power (MW) reaching the coolant apart from blanket-multiplied neutrons
    (alphas, heating, end losses not sent to a direct converter).  P_hcd_el: electric draw of heating
    and plug systems.  P_dc_el: electric output of a direct converter.  Returns dict."""
    fn = F_N_DT if fuel == "DT" else 0.35
    P_n = fn * P_fus
    P_th = M_n * P_n + P_th_extra
    P_pump = f_pump * P_th
    P_gross = eta_th * (P_th + 0.9 * P_pump) + P_dc_el
    P_recirc = (P_hcd_el + P_cryo + P_pump + p_fuel * P_fus + P_magnet_ps + P_site_fixed * R_size
                + f_site * P_th)
    return dict(P_th=P_th, P_gross=P_gross, P_recirc=P_recirc, P_net=P_gross - P_recirc,
                Q_eng=P_gross / P_recirc if P_recirc > 0 else float("inf"))
