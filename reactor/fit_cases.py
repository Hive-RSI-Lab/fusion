"""R1b per-case fit: SPARC V2 (PRD), ARC V3A and ITER 500 MW with each paper's own dilution,
profile peaking and heating power, then the published external power held fixed.

Method (see benchmark.md section 6):
  1. Each case runs at its published volume-averaged density, on a fine temperature grid.
  2. Profiles, impurities, Ti/Te and peaking come from the paper (page or table cited in SETTINGS),
     or are marked "assumption:" with the reason.
  3. cfspopcon's power balance gives P_in = W / tau_E with tau_E = H * tau_98(P_in). The heating
     that balance needs is P_aux_req = P_in + f_rad * P_rad - P_alpha - P_ohmic, where f_rad is
     the share of core radiation the paper takes out of its loss power before tau_98 (cfspopcon
     itself takes none out). The temperature T* where P_aux_req equals the published absorbed
     external power is the operating point; P_fus and Q are read there.
  4. Also reported: the model at the published (n, T) pinned, and the H98 the model would need
     there to close the balance at the published heating power.

Run from reactor/:  heavy --quick ../.envs/sys/bin/python fit_cases.py
Writes results/fit.json.
"""
import json
import os
from pathlib import Path

import cfspopcon
import numpy as np
import xarray as xr
from cfspopcon.algorithm_class import Algorithm, CompositeAlgorithm, registry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
T_GRID = dict(min=4.0, max=25.0, num=421, spacing="linear")  # 0.05 keV steps

# Each value is (value, source). A source starting "assumption:" is not stated by the paper.
SETTINGS = {
    "SPARC_PRD": {
        "label": "SPARC V2 (Creely et al. 2020, JPP 86 865860502)",
        "published": dict(P_fus=140.0, Q=11.0, n=31.0, Te=7.3, P_aux=11.1, P_ohm=1.7, tauE=0.77),
        "q_denominator": "P_RF + P_ohmic",
        "profiles": ("analytic", "Creely uses simplified parabolic profiles, X0/<X> = nu: Hillesheim 2026 p.12 names this as the departure from Creely; Creely p.12 defines nu as central over volume average"),
        "temperature_peaking": (2.5, "Creely Table 2 (nu_Te 2.5) and p.13 text"),
        "ion_to_electron_temp_ratio": (1.0, "Creely p.13: Te = Ti; Table 2"),
        "electron_density_peaking": (1.43, "Creely p.12: nu_ne = nu_Angioni - 0.1, nu_ni = nu_Angioni - 0.2, so nu_ne = nu_ni + 0.1 with nu_ni = 1.33 from Table 2"),
        "ion_density_peaking": (1.33, "Creely Table 2 (nu_ni 1.33)"),
        "normalized_inverse_temp_scale_length": (2.5, "unused with parabolic profiles"),
        "impurities": ({"Helium": 0.06, "Tungsten": 1.5e-5, "Oxygen": 3.1e-3},
                       "Creely p.13: He 6 %, W 1.5e-5 and a Z = 8 lump; the lump is oxygen at 3.1e-3 as in the cfsPOPCON SPARC PRD input (Body et al. 2023), "
                       "which gives the Table 2 dilution 0.85. Creely's Zeff 1.5 cannot hold at the same time with these species (see zeff in results)"),
        "H": (1.0, "Creely Table 2 (H98 1.0)"),
        "f_rad": (1.0, "Creely p.10: P_loss in tau_98 does not include radiated power"),
        "radiated_power_method": ("PostJensen", "Creely p.13: bremsstrahlung plus impurity radiation from the average ion model of Jensen et al. 1977 (Post-Jensen), not Radas"),
    },
    "ARC_V3A": {
        "label": "ARC V3A (Hillesheim et al. 2026, JPP doi:10.1017/S0022377826101706)",
        "published": dict(P_fus=1133.0, Q=51.0, n=24.4, Te=11.4, P_aux=21.5, P_ohm=0.8, tauE=0.93),
        "q_denominator": "P_RF + P_ohmic",
        "profiles": ("prf", "Hillesheim p.12: model H-mode profiles with an edge transport barrier (Body et al. 2024 cfsPOPCON), not Creely's parabolic ones"),
        "temperature_peaking": (2.5, "assumption: the paper does not state nu_T; p.11-12 lists Ti/Te, a/LT and H98 as its only departures from the SPARC PRD cfsPOPCON input (Body et al. 2023), which uses 2.5"),
        "ion_to_electron_temp_ratio": (0.9, "Hillesheim p.12 (Ti/Te 0.9 from Howard 2026); Table 4 has 10.3/11.4"),
        "electron_density_peaking": (1.52, "Hillesheim Table 3 (nu_ne 1.52, Angioni)"),
        "ion_density_peaking": (1.42, "Hillesheim Table 3 (nu_ni = nu_ne - 0.1)"),
        "normalized_inverse_temp_scale_length": (1.8, "Hillesheim p.12 (a/LT 1.8 from Howard 2026)"),
        "impurities": ({"Helium": 0.06, "Tungsten": 1.5e-5, "Oxygen": 3.1e-3},
                       "Hillesheim p.11: Zeff and dilution 'equivalent to the assumptions for the SPARC PRD (Body et al. 2023)', i.e. that input's mix; Table 3 gives Zeff 1.52, dilution 0.85"),
        "H": (0.9, "Hillesheim Table 3 (H98 0.9)"),
        "radiated_power_method": ("Radas", "assumption: the paper names no radiation model; the cfsPOPCON default is kept (it does not enter the balance, f_rad 0)"),
        "f_rad": (0.0, "Hillesheim Table 4 balances with no radiation taken out: Wth/tauE = 231/0.93 = 248 = P_alpha 227 + P_RF 21.5 + P_ohm 0.8"),
    },
    "ITER_Q10": {
        "label": "ITER inductive 500 MW (ITER Technical Basis 2001, Plant Description Document ch.4)",
        "published": dict(P_fus=500.0, Q=10.0, n=11.3, Te=8.9, P_aux=50.0, P_ohm=1.0, tauE=3.4),
        "q_denominator": "P_aux (RF + NB)",
        "profiles": ("prf", "ITER ch.4 p.28: H-mode with a pedestal (Table 4.5.2-1)"),
        "temperature_peaking": (None, "set so that Te at the pedestal top (rho 0.95) is 3.5 keV, the middle of Tped 3-4 keV in ITER ch.4 Table 4.5.2-1; 3.0 and 4.0 keV are run as the spread. "
                                "The PRF fit table stops at nu_T 3.0, which at <Te> 8.9 keV gives Tped 3.8 keV, so targets below 3.8 keV are clipped to nu_T 3.0 (flagged in results). The main case is therefore Tped 3.8 keV, clipped"),
        "ion_to_electron_temp_ratio": (8.1 / 8.9, "ITER Table 4.3.1-1 (<Ti> 8.1, <Te> 8.9)"),
        "electron_density_peaking": (1.0, "ITER s.1.3.7: flat density profile; 1.0 is the flattest the PRF fit table allows"),
        "ion_density_peaking": (1.0, "as electron density"),
        "normalized_inverse_temp_scale_length": (2.5, "assumption: not stated; the cfsPOPCON default, kept"),
        "impurities": ({"Helium": 0.032, "Beryllium": 0.02, "Argon": 0.0014},
                       "ITER Table 4.3.1-1, 500 MW column: f_He 3.2 % (volume average; 4.4 % on axis), f_Be 2 % and f_Ar 0.14 % (axis values, used as uniform: assumption); no W or O. Table Zeff 1.72"),
        "H": (1.0, "ITER Table 4.3.1-1 (HH98 1.0)"),
        "f_rad": ((151.0 - 104.0) / 61.0, "ITER Table 4.3.1-1: P_tot 151, P_loss 104, P_rad 61, so 47 of 61 MW is taken out before tau_98 (ch.4 p.7: P_loss is the power across the pedestal top)"),
        "radiated_power_method": ("Radas", "assumption: ch.4 gives P_rad 61 MW but no model; the cfsPOPCON default is kept and its P_rad is compared with 61 MW in the results"),
        "tped_targets": [3.0, 3.5, 4.0],
    },
}


def mag(da, unit):
    if hasattr(da, "pint") and da.pint.units is not None:
        return np.asarray(da.pint.to(unit).pint.magnitude, dtype=float)
    return np.asarray(da, dtype=float)


def register_fixed_peaking(nu_e, nu_i):
    """Composite profile algorithms that use fixed density peaking instead of the Angioni scaling."""

    def fixed_electron(average_electron_density):
        return nu_e * (average_electron_density / average_electron_density), average_electron_density * nu_e

    def fixed_ion(average_electron_density, dilution):
        return nu_i * (dilution / dilution), average_electron_density * dilution * nu_i

    e_alg = Algorithm.from_single_function(fixed_electron, return_keys=["electron_density_peaking", "peak_electron_density"], name="fixed_electron_density_peaking")
    i_alg = Algorithm.from_single_function(fixed_ion, return_keys=["ion_density_peaking", "peak_fuel_ion_density"], name="fixed_ion_density_peaking")
    reg = registry
    for kind in ("prf", "analytic"):
        name = f"fit_peaking_and_{kind}_profiles"
        Algorithm.instances[name] = CompositeAlgorithm(
            [reg["calc_effective_collisionality"], i_alg, e_alg, reg["calc_peak_electron_temp"], reg["calc_peak_ion_temp"],
             reg["define_radial_grid"], reg[f"calc_{kind}_profiles"]],
            name=name,
        )


def run_case(case, s, temperature_peaking, fixed_density=True):
    pub = s["published"]
    case_dir = HERE / "cases" / case
    with open(case_dir / "input.yaml") as f:
        import yaml
        base = yaml.safe_load(f)
    kind = s["profiles"][0]
    if fixed_density:
        register_fixed_peaking(s["electron_density_peaking"][0], s["ion_density_peaking"][0])
        new = f"fit_peaking_and_{kind}_profiles"
    else:
        new = f"calc_peaking_and_{kind}_profiles"
    algs = [new if a in ("calc_peaking_and_prf_profiles", "calc_peaking_and_analytic_profiles") else a for a in base["algorithms"]]
    overrides = {
        "algorithms": algs,
        "grid": {"average_electron_density": dict(min=pub["n"], max=pub["n"], num=1, spacing="linear"), "average_electron_temp": T_GRID},
        "temperature_peaking": float(temperature_peaking),
        "ion_to_electron_temp_ratio": float(s["ion_to_electron_temp_ratio"][0]),
        "normalized_inverse_temp_scale_length": float(s["normalized_inverse_temp_scale_length"][0]),
        "confinement_time_scalar": float(s["H"][0]),
        "intrinsic_impurity_concentration": dict(s["impurities"][0]),
        "radiated_power_method": s["radiated_power_method"][0],
    }
    params, algorithm, _, _ = cfspopcon.read_case(case_dir, kwargs=overrides)
    ds = algorithm.update_dataset(xr.Dataset(params))
    return ds.squeeze(drop=True)


def profile_stats(ds, idx):
    """Achieved peaking (axis over the input volume average) and pedestal-top values at T index idx."""
    rho = mag(ds["rho"], "")
    out = {}
    for key, avg_key, unit in (("electron_temp_profile", "average_electron_temp", "keV"), ("electron_density_profile", "average_electron_density", "n19"),
                               ("fuel_ion_density_profile", None, "n19"), ("ion_temp_profile", "average_ion_temp", "keV")):
        prof = mag(ds[key], unit)
        prof = prof[idx] if prof.ndim == 2 else prof
        vol_avg = float(np.trapezoid(prof * 2 * rho, rho) / np.trapezoid(2 * rho, rho))
        out[key] = dict(axis=float(prof[0]), rho095=float(np.interp(0.95, rho, prof)), volume_average_2rho=vol_avg, peaking=float(prof[0] / vol_avg))
    return out


def solve(case, s, tp, fixed_density=True):
    pub = s["published"]
    ds = run_case(case, s, tp, fixed_density)
    T = mag(ds["average_electron_temp"], "keV")
    P = {k: mag(ds[k], "MW") for k in ("P_in", "P_alpha", "P_ohmic", "P_radiation", "P_fusion")}
    f_rad = s["f_rad"][0]
    p_req = P["P_in"] + f_rad * P["P_radiation"] - P["P_alpha"] - P["P_ohmic"]
    g = p_req - pub["P_aux"]
    roots = []
    for i in range(len(T) - 1):
        if np.isfinite(g[i]) and np.isfinite(g[i + 1]) and g[i] * g[i + 1] <= 0 and g[i] != g[i + 1]:
            w = g[i] / (g[i] - g[i + 1])
            roots.append((float(T[i] + w * (T[i + 1] - T[i])), i, float(w)))

    def at(i, w, arr):
        if np.ndim(arr) == 0:
            return float(arr)
        return float(arr[i] + w * (arr[i + 1] - arr[i]))

    def point(i, w):
        pf = at(i, w, P["P_fusion"])
        pohm = at(i, w, P["P_ohmic"])
        q = pf / pub["P_aux"] if case == "ITER_Q10" else pf / (pub["P_aux"] + pohm)
        return dict(P_fusion_MW=pf, Q=q, P_ohmic_MW=pohm, P_alpha_MW=at(i, w, P["P_alpha"]), P_radiation_MW=at(i, w, P["P_radiation"]),
                    P_in_MW=at(i, w, P["P_in"]), tauE_s=at(i, w, mag(ds["energy_confinement_time"], "s")),
                    W_MJ=at(i, w, mag(ds["plasma_stored_energy"], "MJ")), beta_N=at(i, w, mag(ds["normalized_beta"], "percent * m * T / MA")),
                    greenwald_fraction=at(i, w, mag(ds["greenwald_fraction"], "")))

    # pinned point at the published temperature
    ip = int(np.argmin(np.abs(T - pub["Te"])))
    pin = point(min(ip, len(T) - 2), 0.0)
    pin["Te_keV"] = float(T[ip])
    # H98 the model needs at the published (n, T) with the published heating
    H = s["H"][0]
    p_loss = pin["P_alpha_MW"] + pub["P_aux"] + pin["P_ohmic_MW"] - f_rad * pin["P_radiation_MW"]
    tau98_pin = pin["tauE_s"] / H
    tau98_at_loss = tau98_pin * (p_loss / pin["P_in_MW"]) ** -0.69
    pin["P_loss_published_heating_MW"] = p_loss
    pin["H98_needed"] = (pin["W_MJ"] / p_loss) / tau98_at_loss
    pin["P_aux_required_MW"] = float(p_req[ip])
    pin["profiles"] = profile_stats(ds, ip)

    def sc(arr, i=ip):
        arr = np.asarray(arr)
        return float(arr) if arr.ndim == 0 else float(arr.ravel()[i])

    res = dict(temperature_peaking_input=float(tp), pinned=pin, roots_Te_keV=[r[0] for r in roots],
               dilution=sc(mag(ds["dilution"], "")), z_effective=sc(mag(ds["z_effective"], "")),
               electron_density_peaking=sc(mag(ds["electron_density_peaking"], "")),
               ion_density_peaking=sc(mag(ds["ion_density_peaking"], "")))
    # The core physics (Zeff, dilution, P_rad, P_fus) sees the intrinsic mix plus any core-seeded xenon. cfspopcon's
    # edge-seeding step (calc_edge_impurity_concentration) runs after the core and adds argon to the same array; that
    # argon is a divertor diagnostic and does not feed back into the numbers here, so it is reported apart.
    imp = ds["impurity_concentration"]
    final = {str(sp).split(".")[-1]: sc(mag(imp.sel(dim_species=sp), "")) for sp in imp["dim_species"].values}
    core = dict(s["impurities"][0])
    core["Xenon (core seed)"] = final.get("Xenon", 0.0)
    res["core_impurity_concentration"] = core
    res["edge_seed_argon_diagnostic_only"] = final.get("Argon", 0.0) - core.get("Argon", 0.0)
    res["P_radiation_model_MW_pinned"] = pin["P_radiation_MW"]
    if roots:
        r = min(roots, key=lambda r: abs(r[0] - pub["Te"]))
        op = point(r[1], r[2])
        op["Te_keV"] = r[0]
        op["profiles"] = profile_stats(ds, r[1] if r[2] < 0.5 else r[1] + 1)
        res["operating_point"] = op
    return res


def ped_peaking(case, s, target, lo=1.5, hi=3.0):
    """temperature_peaking giving Te(rho 0.95) = target at the published <Te> (bisection; Tped falls as peaking rises)."""
    pub = s["published"]
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        ds = run_case(case, s, mid)
        T = mag(ds["average_electron_temp"], "keV")
        ip = int(np.argmin(np.abs(T - pub["Te"])))
        tped = profile_stats(ds, ip)["electron_temp_profile"]["rho095"]
        if tped > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def verdict(model, published, bound):
    err = model / published - 1.0
    return dict(model=model, published=published, error=err, bound=bound, met=bool(abs(err) <= bound))


def main():
    os.chdir(ROOT / ".data")  # radas_dir is WORKING_DIR/radas_dir
    out = {"method": __doc__.split("Run from")[0].strip(), "cfspopcon": cfspopcon.__version__, "cases": {}}
    import sys
    only = sys.argv[1:]
    for case, s in SETTINGS.items():
        if only and case not in only:
            continue
        rec = {"label": s["label"], "published": s["published"], "q_denominator": s["q_denominator"],
               "settings": {k: {"value": v[0], "source": v[1]} for k, v in s.items() if isinstance(v, tuple)}}
        if case == "ITER_Q10":
            sweep = {}
            for tgt in s["tped_targets"]:
                tp = ped_peaking(case, s, tgt)
                r = solve(case, s, tp)
                r["Tped_target_keV"] = tgt
                r["Tped_achieved_keV"] = r["pinned"]["profiles"]["electron_temp_profile"]["rho095"]
                r["clipped_at_prf_limit"] = bool(tp > 2.999)
                sweep[f"Tped_{tgt}"] = r
            main_res = sweep["Tped_3.5"]
            rec["settings"]["temperature_peaking"]["value"] = main_res["temperature_peaking_input"]
            rec["tped_spread"] = {k: dict(temperature_peaking=v["temperature_peaking_input"],
                                          P_fusion_MW=v.get("operating_point", {}).get("P_fusion_MW"),
                                          Q=v.get("operating_point", {}).get("Q"),
                                          Te_keV=v.get("operating_point", {}).get("Te_keV"),
                                          pinned_P_fusion_MW=v["pinned"]["P_fusion_MW"], Tped_achieved_keV=v["Tped_achieved_keV"],
                                          clipped_at_prf_limit=v["clipped_at_prf_limit"]) for k, v in sweep.items()}
        else:
            main_res = solve(case, s, s["temperature_peaking"][0])
        rec["fit"] = main_res
        # what cfspopcon's own Angioni scaling (with the case offsets) gives, for comparison
        ang = solve(case, s, main_res["temperature_peaking_input"], fixed_density=False)
        rec["angioni_density_peaking_check"] = dict(electron=ang["electron_density_peaking"], ion=ang["ion_density_peaking"],
                                                   pinned_P_fusion_MW=ang["pinned"]["P_fusion_MW"],
                                                   operating_P_fusion_MW=ang.get("operating_point", {}).get("P_fusion_MW"))
        op = main_res.get("operating_point")
        pub = s["published"]
        rec["bounds"] = {
            "P_fusion_pinned": verdict(main_res["pinned"]["P_fusion_MW"], pub["P_fus"], 0.15),
            "P_fusion": verdict(op["P_fusion_MW"], pub["P_fus"], 0.15) if op else None,
            "Q": verdict(op["Q"], pub["Q"], 0.25) if op else None,
        }
        out["cases"][case] = rec
        b = rec["bounds"]
        print(case, "pinned P_fus %.0f" % main_res["pinned"]["P_fusion_MW"],
              "| T* %s" % (f"{op['Te_keV']:.2f} P_fus {op['P_fusion_MW']:.0f} Q {op['Q']:.1f}" if op else "none"),
              "| roots", [round(r, 2) for r in main_res["roots_Te_keV"]],
              "| Zeff %.2f dil %.3f H98_needed %.2f" % (main_res["z_effective"], main_res["dilution"], main_res["pinned"]["H98_needed"]))
    (HERE / "results").mkdir(exist_ok=True)
    if only:
        print(json.dumps(out["cases"], indent=1, default=float)[:6000])
        return
    with open(HERE / "results" / "fit.json", "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("wrote results/fit.json")


if __name__ == "__main__":
    main()
