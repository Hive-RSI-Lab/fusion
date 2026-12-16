# Copy of deep/torax_pulse.py for conv/: n_rho 25 (memory), HERE points at deep/ so its imports resolve.
"""Whole-pulse 1.5-D transport + current diffusion of the W4 inductive ARC with TORAX.

TORAX (Citrin et al., arXiv:2406.06718, 2024) solves the coupled flux-diffusion (current), electron
and ion heat equations on a 1-D rho grid with Newton-Raphson; neoclassical conductivity is Sauter
(Sauter, Angioni, Lin-Liu, PoP 6 2834 (1999)) and the bootstrap current is Redl (Redl et al., PoP 28
022502 (2021)). L-H formation uses Martin 2008 (J. Phys. Conf. Ser. 123 012033, Eq. 3), sawteeth
the TORAX 'simple' trigger (crash when magnetic shear at q=1 exceeds s_critical) with the critical
shear taken from the Porcelli model in porcelli.py, and flattening redistribution.

Machine: the refuter's corrected nominal of the W4 inductive ARC (R0 4.40 m, a 1.13 m, B0 9.2 T,
Ip 7.8 MA, dI/dt 0.1 MA/s, 60 s burn access, flat-top ~1.6 h) [extrapolated from ARC, Sorbom et al.,
Fus. Eng. Des. 100 378 (2015)]. Geometry is TORAX 'circular' with elongation (no triangularity), so
q at the edge is underestimated [invented geometry].

Usage (repo root):
  heavy timeout 3000 .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/torax_pulse.py \
      --t_final 6200 --dt 1.0 --s_crit 0.2 --out research/invent/w4-inductive-ignited-arc/deep/out/pulse.nc
"""
import argparse
import json
import os
import time

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deep")

DEFAULT = dict(
    R0=4.40, a=1.13, B0=9.2, kappa=1.84,            # kappa at LCFS (ARC separatrix 1.84)
    Ip_start=0.8e6, Ip_flat=7.8e6, dIdt=0.1e6,       # 0.1 MA/s as in the proposer's model
    t_access=60.0,                                   # burn-access window after the ramp
    n_start=0.35e20, n_ramp_end=0.85e20, n_flat=1.3e20,   # line-average density [m^-3]
    t_n_flat=200.0,                                  # time density reaches the flat-top value
    P_ramp=13.6e6, P_access=50.0e6, P_ctrl=5.0e6,    # ICRF-like generic heating [W]
    Zeff=1.5,
    bgb=1.0,                                         # Bohm-gyroBohm multiplier (tuned, see deep.md)
    T_ped=5.0, n_ped_frac=0.85, rho_ped=0.92,        # H-mode pedestal target [invented, ARC-like]
    s_crit=0.2, sawteeth=True, mix=1.1, flat=1.01,
    t_final=6200.0, dt=1.0,
    P_ec=0.0, rho_ec=0.5, w_ec=0.03, zeta_ec=0.2, t_ec_on=1e9,  # optional ECCD (off by default)
)


def build(p):
    t_ramp = (p["Ip_flat"] - p["Ip_start"]) / p["dIdt"]
    t_acc_end = t_ramp + p["t_access"]
    Ip = {0.0: p["Ip_start"], t_ramp: p["Ip_flat"], p["t_final"]: p["Ip_flat"]}
    nbar = {0.0: p["n_start"], t_ramp: p["n_ramp_end"], p["t_n_flat"]: p["n_flat"], p["t_final"]: p["n_flat"]}
    # step-like heating waveform (1 s edges)
    P_heat = {0.0: p["P_ramp"], t_ramp: p["P_ramp"], t_ramp + 1: p["P_access"],
              t_acc_end: p["P_access"], t_acc_end + 1: p["P_ctrl"], p["t_final"]: p["P_ctrl"]}
    cfg = {
        "plasma_composition": {
            "main_ion": {"D": 0.5, "T": 0.5},
            "impurity": {"impurity_mode": "fractions", "species": "Ne"},
            "Z_eff": p["Zeff"],
        },
        "profile_conditions": {
            "I_p": Ip,
            "I_p_source": "profile_conditions",
            "psi_source": "j", "current_profile_nu": 2.0, "initial_j_is_total_current": True,
            "T_i": {0.0: {0.0: 1.5, 1.0: 0.1}},
            "T_e": {0.0: {0.0: 1.5, 1.0: 0.1}},
            "T_i_right_bc": 0.15,
            "T_e_right_bc": 0.15,
            "n_e_bar_is_f_GW": False,
            "n_e_bar": nbar,
            "n_e_right_bc_is_f_GW": False,
            "n_e_right_bc": {0.0: 0.15e20, p["t_n_flat"]: 0.4e20},
            "n_e": {0.0: {0.0: 1.3e20, 1.0: 1.0e20}},
            "normalize_n_e": True,
        },
        "numerics": {
            "evolve_ion_heat": True,
            "evolve_electron_heat": True,
            "evolve_current": True,
            "evolve_density": False,
            "current_diffusion_time_reduction_factor": 1.0,
        },
        "geometry": {
            "model_name": "circular",
            "R_major": p["R0"], "a_minor": p["a"], "B_0": p["B0"],
            "elongation_LCFS": p["kappa"], "n_rho": 25,
        },
        "neoclassical": {
            "bootstrap_current": {"model_name": "redl", "bootstrap_multiplier": 1.0},
            "conductivity": {"model_name": "sauter"},
        },
        "sources": {
            "ohmic": {},
            "fusion": {},
            "ei_exchange": {},
            "bremsstrahlung": {},
            "generic_heat": {
                "gaussian_location": 0.25, "gaussian_width": 0.2,
                "P_total": P_heat, "electron_heat_fraction": 0.5,
            },
        },
        "pedestal": {
            "mode": "internal_boundary_condition",
            "transition_time_width": 5.0,
            "formation_model": {"model_name": "martin_scaling", "P_LH_hysteresis_factor": 0.8,
                                "initial_confinement_mode": "l_mode"},
            "structure_model": {
                "model_name": "set_T_top_n_top",
                "T_i_top": p["T_ped"], "T_e_top": p["T_ped"],
                "n_e_top": p["n_ped_frac"] * p["n_flat"], "n_e_top_is_f_GW": False,
                "rho_norm_top": p["rho_ped"],
            },
        },
        "transport": {
            "core_transport_models": {
                "bgb": {
                    "model_name": "bohm_gyrobohm",
                    "chi_e_bohm_multiplier": p["bgb"], "chi_i_bohm_multiplier": p["bgb"],
                    "chi_e_gyrobohm_multiplier": p["bgb"], "chi_i_gyrobohm_multiplier": p["bgb"],
                },
            },
            "chi_min": 0.05, "chi_max": 100.0, "smoothing_width": 0.05,
        },
        "solver": {
            "solver_type": "newton_raphson",
            "use_pereverzev": True,
            "chi_pereverzev": 30, "D_pereverzev": 15,
        },
        "time_step_calculator": {
            "calculator_type": "fixed", "dt": p["dt"], "dt_backtracking_factor": 2.0,
            "t_final": p["t_final"], "min_dt": 1e-4,
        },
    }
    if p["sawteeth"]:
        cfg["mhd"] = {"sawtooth": {
            "trigger_model": {"model_name": "simple", "s_critical": p["s_crit"], "minimum_radius": 0.05},
            "redistribution_model": {"model_name": "simple", "flattening_factor": p["flat"],
                                     "mixing_radius_multiplier": p["mix"]},
            "crash_step_duration": 1e-3,
        }}
    if p["P_ec"] > 0:
        cfg["sources"]["ecrh"] = {
            "gaussian_location": p["rho_ec"], "gaussian_width": p["w_ec"],
            "P_total": {0.0: 0.0, p["t_ec_on"]: 0.0, p["t_ec_on"] + 1: p["P_ec"], p["t_final"]: p["P_ec"]},
            "current_drive_efficiency": p["zeta_ec"],
        }
    return cfg


def main():
    ap = argparse.ArgumentParser()
    for k, v in DEFAULT.items():
        ap.add_argument("--" + k, type=(lambda s: s.lower() in ("1", "true", "yes")) if isinstance(v, bool)
                        else type(v), default=v)
    ap.add_argument("--out", default=os.path.join(HERE, "out", "pulse.nc"))
    a = ap.parse_args()
    p = {k: getattr(a, k) for k in DEFAULT}
    import torax
    cfg = torax.ToraxConfig.from_dict(build(p))
    t0 = time.time()
    hist = torax.run_simulation(cfg, progress_bar=False, log_timestep_info=False)
    dtw = time.time() - t0
    dt_tree = hist.simulation_output_to_xr()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    dt_tree.to_netcdf(a.out)
    with open(a.out.replace(".nc", ".json"), "w") as f:
        json.dump(dict(params=p, wall_s=dtw, sim_error=str(getattr(hist, "sim_error", ""))), f, indent=1)
    print(f"done in {dtw:.0f} s -> {a.out}; sim_error {getattr(hist, 'sim_error', None)}")


if __name__ == "__main__":
    main()
