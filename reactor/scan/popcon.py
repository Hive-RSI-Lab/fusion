"""POPCON side of the R2 design scan: one cfspopcon run over an (n, T) grid for one machine,
one family (positive or negative triangularity), one confinement scaling and one plasma variant.

Settings are R1b's fitted ARC V3A case (reactor/fit_cases.py, benchmark.md section 6) unless a
family overrides them. Everything returned is a plain numpy array on the (n, T) grid.
"""
import os
import sys
from pathlib import Path

import numpy as np
import xarray as xr
import yaml

HERE = Path(__file__).resolve().parent
REACTOR = HERE.parent
ROOT = REACTOR.parent
sys.path.insert(0, str(REACTOR))

import cfspopcon  # noqa: E402
from cfspopcon.algorithm_class import registry  # noqa: E402
from fit_cases import mag, register_fixed_peaking  # noqa: E402

TEMPLATE = REACTOR / "cases" / "ARC_V3A"

# 2026 current-dominated fit (arXiv 2604.22728, N=3 plus wall term, high-Z wall factor 0.8958):
# tau_E = 0.1226 * 0.8958 * Ip[MA]^1.3082 * P[MW]^-0.4915 * R[m]^1.0521. Units inferred from the
# paper's tables (MA, MW, m). No density, field, shape or mass dependence.
ITPA26 = "ITPA26_N3wall"
ITPA26_COEF = dict(C=0.1226 * 0.8958, Ip=1.3082, P=-0.4915, R=1.0521)


def register_itpa26():
    from cfspopcon.formulas.energy_confinement.read_energy_confinement_scalings import ConfinementScaling
    if ITPA26 in ConfinementScaling.instances:
        return
    data = dict(
        metadata=dict(reference="arXiv 2604.22728 (2026), N=3 + wall fit, high-Z wall", notes="current-dominated fit",
                      regime="H-mode"),
        params=dict(constant=ITPA26_COEF["C"], mass_ratio_alpha=0.0, field_on_axis_alpha=0.0,
                    plasma_current_alpha=ITPA26_COEF["Ip"], input_power_alpha=ITPA26_COEF["P"],
                    major_radius_alpha=ITPA26_COEF["R"], triangularity_alpha=0.0, inverse_aspect_ratio_alpha=0.0,
                    areal_elongation_alpha=0.0, separatrix_elongation_alpha=0.0, average_density_alpha=0.0,
                    qstar_alpha=0.0),
    )
    ConfinementScaling(ITPA26, data)


# Keys pulled out of each run (unit, cfspopcon name).
OUT = {
    "P_fusion": "MW", "P_alpha": "MW", "P_neutron": "MW", "P_in": "MW", "P_ohmic": "MW",
    "P_auxiliary_absorbed": "MW", "P_radiation": "MW", "power_crossing_separatrix": "MW",
    "P_LH_thresh": "MW", "ratio_of_P_SOL_to_P_LH": "", "greenwald_fraction": "", "normalized_beta": "percent * m * T / MA", "separatrix_elongation": "",
    "bootstrap_fraction": "", "plasma_current": "A", "q_star": "", "z_effective": "", "dilution": "",
    "lambda_q": "mm", "q_parallel": "GW/m**2", "q_perp": "MW/m**2", "neutron_power_flux_to_walls": "MW/m**2",
    "surface_area": "m**2", "plasma_volume": "m**3", "minor_radius": "m", "loop_voltage": "V",
    "max_flattop_duration": "s", "flux_needed_from_CS_over_rampup": "Wb", "energy_confinement_time": "s",
    "plasma_stored_energy": "MJ", "PB_over_R": "MW*T/m", "edge_impurity_concentration": "",
    "average_electron_density": "1e19/m**3", "average_electron_temp": "keV",
}


def run(machine, family, variant, scaling, grid):
    """machine: R0, B0, q_star, CS_flux. family: dict of shape/profile settings. variant: H,
    nu_T, extra_O. scaling: 'ITER98y2' or ITPA26. grid: (n_min, n_max, n_num, T_min, T_max, T_num)."""
    os.chdir(ROOT / ".data")  # radas_dir is WORKING_DIR/radas_dir
    register_itpa26()
    with open(TEMPLATE / "input.yaml") as f:
        base = yaml.safe_load(f)
    register_fixed_peaking(family["nu_ne"], family["nu_ni"])
    prof = f"fit_peaking_and_{family['profiles']}_profiles"
    algs = []
    for a in base["algorithms"]:
        if a in ("calc_peaking_and_prf_profiles", "calc_peaking_and_analytic_profiles"):
            a = prof
        if a == "calc_q_star_from_plasma_current":
            a = "calc_plasma_current_from_qstar"
        algs.append(a)
    imp = dict(family["impurities"])
    imp["Oxygen"] = imp.get("Oxygen", 0.0) + variant.get("extra_O", 0.0)
    n0, n1, nn, T0, T1, nT = grid
    overrides = {
        "algorithms": algs,
        "grid": {"average_electron_density": dict(min=n0, max=n1, num=nn, spacing="linear"),
                 "average_electron_temp": dict(min=T0, max=T1, num=nT, spacing="linear")},
        "major_radius": machine["R0"], "magnetic_field_on_axis": machine["B0"],
        "inverse_aspect_ratio": family["eps"], "areal_elongation": family["kappa_A"],
        "triangularity_psi95": family["delta95"], "q_star": machine["q_star"],
        "total_flux_available_from_CS": machine["CS_flux"],
        "temperature_peaking": variant["nu_T"],
        "ion_to_electron_temp_ratio": family["Ti_Te"],
        "normalized_inverse_temp_scale_length": family["a_LT"],
        "confinement_time_scalar": variant["H"], "energy_confinement_scaling": scaling,
        "intrinsic_impurity_concentration": imp,
    }
    if "triangularity_ratio_sep_to_psi95" in family:
        overrides["triangularity_ratio_sep_to_psi95"] = family["triangularity_ratio_sep_to_psi95"]
    params, algorithm, _, _ = cfspopcon.read_case(TEMPLATE, kwargs=overrides)
    params.pop("plasma_current", None)
    ds = algorithm.update_dataset(xr.Dataset(params))
    dn, dT = "dim_average_electron_density", "dim_average_electron_temp"
    ref = ds["P_fusion"]
    out = {}
    for k, u in OUT.items():
        if k not in ds:
            continue
        v = ds[k]
        if dn in v.dims or dT in v.dims or v.ndim == 0:
            v = v.broadcast_like(ref).transpose(dn, dT)   # cfspopcon orders the grid (T, n); return (n, T)
        else:
            continue
        arr = mag(v, "1/m**3") / 1e19 if u == "1e19/m**3" else mag(v, u)
        out[k] = arr.copy()
    out["dims"] = [dn, dT]
    return out
