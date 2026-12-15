"""D-D cross sections, PSTAR stopping and thick-target yields (rung R1) with the HFNG benchmark.

Cross sections: Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table IV fit (coefficients as used in
research/novel/r1/scripts/nuclear-tricks/garage.py). [X]
Stopping: NIST PSTAR proton electronic stopping, used at equal velocity (E_p = E_d * m_p/m_d). [M]
"""
import os
import numpy as np
from common import DATA, E_CHG, N_A, E_PER_NEUTRON_J, wjson, wcsv

BG = 31.3970  # sqrt(keV)
A_DDP = (5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10)   # D(d,p)T
A_DDN = (5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9)   # D(d,n)3He
MP_MD = 1.007276 / 2.013553


def sigma_cm2(E_cm_keV, branch="n"):
    """Bosch-Hale cross section in cm^2 for centre-of-mass energy in keV (valid 0.5-5000 keV)."""
    a = A_DDN if branch == "n" else A_DDP
    E = np.asarray(E_cm_keV, dtype=float)
    S = a[0] + E * (a[1] + E * (a[2] + E * (a[3] + E * a[4])))      # keV mb
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        s = S / (E * np.exp(BG / np.sqrt(E)))                        # mb
    s = np.where(E > 0.05, s, 0.0)
    return s * 1e-27


def load_pstar(z):
    """Return (E_MeV, S_elec, S_nuc) in MeV cm^2/g from data/pstar_<z>.txt."""
    rows = []
    with open(os.path.join(DATA, f"pstar_{z:03d}.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) == 4:
                try:
                    rows.append([float(v) for v in p])
                except ValueError:
                    pass
    a = np.array(rows)
    return a[:, 0], a[:, 1], a[:, 2]


# element -> (PSTAR material number, molar mass used to convert per-gram to per-atom)
ELEM = {"H": (1, 1.00794), "Ti": (22, 47.867), "Ag": (47, 107.8682), "Mo": (42, 95.95)}
# Pd is approximated by Ag (Z 46 vs 47) and Zr by Mo (Z 40 vs 42) because PSTAR has no Pd or Zr entry;
# per-atom stopping is evaluated with the proxy's own molar mass (proxy uncertainty ~5-10 %). [A]
_CACHE = {}


def eps_atom(elem, E_d_keV, nuclear=False):
    """Stopping cross section of a deuteron of lab energy E_d (keV) in eV cm^2 per atom of elem."""
    if elem not in _CACHE:
        z, A = ELEM[elem]
        E, Se, Sn = load_pstar(z)
        _CACHE[elem] = (E, Se, Sn, A)
    E, Se, Sn, A = _CACHE[elem]
    Ep = np.asarray(E_d_keV, dtype=float) * MP_MD * 1e-3     # MeV proton at same velocity
    lo = E[0]
    s = np.interp(np.log(np.maximum(Ep, lo)), np.log(E), np.log(Se))
    s = np.exp(s) * np.where(Ep < lo, np.sqrt(np.maximum(Ep, 1e-9) / lo), 1.0)   # velocity-proportional below table
    if nuclear:
        # nuclear stopping for D is approx the proton value at the same reduced energy; used only as a
        # pessimistic sensitivity (adds energy loss that makes no reactions). [A]
        sn = np.exp(np.interp(np.log(np.maximum(Ep * 2, lo)), np.log(E), np.log(Sn)))
        s = s + sn
    return s * 1e6 * A / N_A     # MeV cm2/g -> eV cm2/atom


def thick_yield(E0_keV, host="Ti", x=2.0, branch="n", nuclear=False, n=4000):
    """Neutrons (or protons) per incident deuteron of energy E0 stopping in host-D_x. [N]"""
    if E0_keV <= 1:
        return 0.0
    E = np.linspace(1.0, E0_keV, n)
    eps = eps_atom(host, E, nuclear) + x * eps_atom("H", E, nuclear)    # eV cm2 per molecule (Bragg)
    f = x * sigma_cm2(E / 2.0, branch) / eps                             # per eV
    return float(np.trapezoid(f, E * 1e3))


def beam_yield(V_kV, species=(1.0, 0.0, 0.0), f_E=1.0, **kw):
    """Neutrons per incident *ion charge* for a D+/D2+/D3+ mix at bias V. f_E scales the energy
    actually reached (glow-discharge diodes lose energy to charge exchange). [N]"""
    y = 0.0
    for k, frac in enumerate(species, start=1):
        if frac > 0:
            y += frac * k * thick_yield(f_E * V_kV / k, **kw)
    return y


def r1_crude_eps(E_lab_keV):
    """r1 nuclear-tricks crude ZrD2 stopping, eV cm^2 per atom (3 atoms per molecule)."""
    return 1.5e-15 * np.sqrt(E_lab_keV / 10.0)


def run():
    out = {}
    # ---- stopping sanity check: Ti at 15 keV proton (PSTAR row) ----
    E, Se, _ = load_pstar(22)
    i = np.argmin(abs(E - 0.015))
    out["check_Ti_15keV_p_MeVcm2g"] = float(Se[i])
    out["check_Ti_15keV_p_eVcm2_per_atom"] = float(Se[i] * 1e6 * 47.867 / N_A)

    # ---- thick-target table ----
    rows = []
    for V in [10, 20, 30, 40, 44, 60, 80, 100, 120]:
        r = {"E_d_keV": V}
        for host, x in [("Ti", 1.0), ("Ti", 1.5), ("Ti", 2.0), ("Ag", 0.7), ("Mo", 2.0)]:
            r[f"Yn_per_D_{host}D{x}"] = thick_yield(V, host, x)
        r["Yn_per_D_TiD2_with_nuclear_stopping"] = thick_yield(V, "Ti", 2.0, nuclear=True)
        rows.append(r)
    wcsv("thick_target_yield.csv", rows)
    out["thick_target_table"] = "thick_target_yield.csv"

    # ---- r1 cross-check: ZrD2 with r1 crude stopping vs PSTAR (Mo proxy for Zr), p branch ----
    cc = []
    for El in [10, 20, 30]:
        Eg = np.linspace(0.5, El, 3000)
        y_crude = np.trapezoid((2 / 3) * sigma_cm2(Eg / 2, "p") / (r1_crude_eps(Eg) * 1e-3), Eg)
        y_pstar = thick_yield(El, "Mo", 2.0, branch="p")
        eps_ratio = float((eps_atom("Mo", El) + 2 * eps_atom("H", El)) / 3 / r1_crude_eps(El))
        cc.append({"E_lab_keV": El, "Yp_r1_crude": float(y_crude), "Yp_pstar": y_pstar,
                   "ratio_r1_over_pstar": float(y_crude / y_pstar), "eps_pstar_over_r1": eps_ratio})
    out["r1_crosscheck"] = cc

    # ---- HFNG benchmark (Ayllon et al., arXiv:1803.03723) ----
    # Review G: 3.7 mA is the extraction limit of one ion source; the HFNG has two, so 7.4 mA is also carried.
    # [M] ~3e8 n/s total at 100-120 kV, max extractable 3.7 mA (19 apertures), TiD_x, >=90 % D+ "in some cases".
    Y_meas = 3e8
    grid = []
    for V in (100.0, 120.0):
        for x in (1.0, 1.5, 2.0):
            for fm in (0.9, 1.0):
                sp = (fm, 1 - fm, 0.0)
                y = beam_yield(V, sp, host="Ti", x=x)
                grid.append({"V_kV": V, "x": x, "f_D+": fm, "Yn_per_charge": y,
                             "Y_at_1.4mA": y * 1.4e-3 / E_CHG, "Y_at_3.7mA": y * 3.7e-3 / E_CHG,
                             "Y_at_7.4mA": y * 7.4e-3 / E_CHG,
                             "I_needed_for_3e8_mA": Y_meas * E_CHG / y * 1e3})
    wcsv("hfng_benchmark.csv", grid)
    ys = np.array([g["Y_at_3.7mA"] for g in grid])
    In = np.array([g["I_needed_for_3e8_mA"] for g in grid])
    y74 = np.array([g["Y_at_7.4mA"] for g in grid])
    out["hfng"] = {"measured_total_n_per_s": Y_meas, "measured_tag": "M",
                   "model_Y_at_3.7mA_range": [float(ys.min()), float(ys.max())],
                   "model_over_measured_at_3.7mA_range": [float(ys.min() / Y_meas), float(ys.max() / Y_meas)],
                   "implied_current_mA_range": [float(In.min()), float(In.max())],
                   "model_Y_at_7.4mA_two_sources_range": [float(y74.min()), float(y74.max())],
                   "model_over_measured_at_7.4mA_range": [float(y74.min() / Y_meas), float(y74.max() / Y_meas)],
                   "model_over_measured_if_3e8_was_one_source_at_3.7mA": [float(ys.min() / Y_meas), float(ys.max() / Y_meas)],
                   # review G quotes 0.65-1.9x "if both sources ran"; that is the 3.7 mA ratio halved, i.e. the model at
                   # 1.85 mA (3.7 mA split over two sources). More beam current at a fixed measured 3e8 n/s raises the
                   # model/measured ratio, so both-sources is the 7.4 mA bracket above (2.6-7.6x), not 0.65-1.9x.
                   "model_over_measured_at_1.85mA_review_G_figure": [float(ys.min() / Y_meas / 2), float(ys.max() / Y_meas / 2)],
                   "model_over_measured_bracket_one_or_two_sources": [float(ys.min() / Y_meas), float(y74.max() / Y_meas)],
                   "measured_flux_ratio_19hole_over_1hole": 2.30 / 1.04,
                   "model_ratio_linear_in_current": 3.7 / 1.4,
                   "consistent": bool(In.max() <= 3.7),
                   "note": "model needs I_needed mA to make 3e8 n/s; consistent if <= 3.7 mA (one source) or 7.4 mA (two sources)"}

    # ---- R1 rung prediction: solid target diode on the fusor supply ----
    # Supply envelope from fusor/INTERFACES.md: 50 kV / 20 mA rated, OVP 44 kV. Operating points scanned.
    # Glow-discharge diode: ion fraction of current 1/(1+gamma); species mix and energy fraction scanned. [A]
    pred = []
    for V in (30.0, 40.0, 44.0):
        for I_mA in (5.0, 10.0, 20.0):
            for sp_name, sp in (("D+ only", (1, 0, 0)), ("glow mix 0.2/0.5/0.3", (0.2, 0.5, 0.3))):
                for fE in (0.3, 0.6, 1.0):
                    for gam in (0.5, 1.0, 3.0):
                        for x in (0.3, 1.0, 1.5):
                            for m in (1.0, 3.0):      # fast-neutral multiplier (charge exchange) [A]
                                y = m * beam_yield(V, sp, f_E=fE, host="Ti", x=x)
                                Ii = I_mA * 1e-3 / (1 + gam)
                                S = y * Ii / E_CHG
                                P = V * 1e3 * I_mA * 1e-3
                                pred.append({"V_kV": V, "I_mA": I_mA, "species": sp_name, "f_E": fE,
                                             "gamma": gam, "x_loading": x, "fast_neutral_mult": m,
                                             "n_per_s": S, "n_per_J": S / P, "Q_sci": S / P * E_PER_NEUTRON_J})
    wcsv("r1_target_diode_prediction.csv", pred)
    best = [p for p in pred if p["V_kV"] == 40 and p["I_mA"] == 10]
    ns = np.array([p["n_per_s"] for p in best])
    nj = np.array([p["n_per_J"] for p in best])
    out["r1_at_40kV_10mA"] = {"n_per_s_range": [float(ns.min()), float(ns.max())],
                              "n_per_J_range": [float(nj.min()), float(nj.max())],
                              "nominal_n_per_s": float(np.median(ns))}
    nsall = np.array([p["n_per_s"] for p in pred])
    out["r1_all_points_n_per_s_range"] = [float(nsall.min()), float(nsall.max())]
    out["r1_prior_width_decades"] = float(np.log10(ns.max() / ns.min()))
    lns = np.log(ns)
    out["r1_prior_sigma_ln"] = float(lns.std())
    out["r1_at_40kV_10mA"]["p10_p90_n_per_s"] = [float(np.percentile(ns, 10)), float(np.percentile(ns, 90))]
    out["r1_at_40kV_10mA"]["Q_sci_range"] = [float(nj.min() * E_PER_NEUTRON_J), float(nj.max() * E_PER_NEUTRON_J)]
    wjson("ddphys.json", out)
    return out


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
