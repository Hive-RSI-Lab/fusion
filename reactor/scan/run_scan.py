"""R2 tokamak design scan.

POPCON over (n, T) for a grid of machines (R0, B0, q*), two families (positive and negative
triangularity), two confinement scalings (IPB98(y,2) and the 2026 current-dominated fit, used as
published) and three plasma variants (nominal, adverse, hot). The 2026 fit is also run with the family
H98 multiplied on top ("double-penalised", a sensitivity column, not in the gate). Then the plant ledger
and cost from reactor/plant.py (`power_ledger`, `cost`, and the adverse corner of `r2_corner`) on every
point, the margins, the R2 gate, and a ranking by overnight cost per net kWe (lean basis; the
fabricated basis is reported beside it).

The gate (lab lead's revision after the R2 review, review/R-review.md): heating wall-plug 0.5, dwell
300 s, thermal 0.40; nominal Q_eng >= 3; line Greenwald <= 0.90 at every operating point; the adverse
plasma re-tuned to its best (n, T) inside the installed heating must give Q_eng > 1 with the cooling,
pump, fuel-cycle and site loads held at their design (nominal) size, on both scalings.

One command reruns everything; finished POPCON runs are cached in results/scan_cache and reused
(delete the folder, or change a setting, to redo them):

    cd reactor && heavy timeout 5400 ../.envs/sys/bin/python scan/run_scan.py

    --systems-only   skip POPCON and redo the plant side from the cache (after plant.py changes)
    --workers N      worker processes (default 4; 8 is the lab's cap, but 8 took 5 GB and the
                     tower's memory guard killed the run)
    --quick          one machine per family, for a smoke test (writes scan_quick.*)

Writes results/scan.json.gz and results/scan_tables.md; reactor/scan.md quotes the tables.
"""
import argparse
import gzip
import hashlib
import json
import math
import sys
import time
from dataclasses import asdict, replace
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REACTOR = HERE.parent
sys.path.insert(0, str(REACTOR))
sys.path.insert(0, str(HERE))

import plant  # noqa: E402

RESULTS = REACTOR / "results"
CACHE = RESULTS / "scan_cache"

# ----------------------------------------------------------------------------- inputs

# name -> (cfspopcon scaling, H offset added to the family H98). H98 is defined against IPB98(y,2); the
# 2026 fit already carries its own high-Z wall factor (0.8958), so it is used as published: H 1.0 nominal
# and 0.85 adverse for PT (offset +0.11 on the family 0.89). NT keeps the same gap to PT as under IPB98
# (0.90 / 0.75). "ITPA26dp" multiplies the family H98 onto the fit (the R2 scan's original form), kept as
# a sensitivity column; it is not part of the gate.
SCALING_RUNS = {"IPB98": ("ITER98y2", 0.0), "ITPA26": ("ITPA26_N3wall", 0.11), "ITPA26dp": ("ITPA26_N3wall", 0.0)}
SCALINGS = {k: v[0] for k, v in SCALING_RUNS.items()}
GATE_SCALINGS = ("IPB98", "ITPA26")
CACHE_LABEL = {"ITER98y2": "IPB98", "ITPA26_N3wall": "ITPA26"}   # cache files are named by the cfspopcon scaling

# Shared R1b settings (reactor/fit_cases.py, benchmark.md): fixed density peaking from Hillesheim
# Table 3, Ti/Te 0.9, a/L_T 1.8, ARC V3A impurity mix (Z_eff ~1.35).
_COMMON = dict(nu_ne=1.52, nu_ni=1.42, Ti_Te=0.9, a_LT=1.8,
               impurities={"Helium": 0.06, "Tungsten": 1.5e-5, "Oxygen": 3.1e-3})
FAMILIES = {
    # ARC V3A shape, PRF profiles, H-mode: P_SOL must stay above the L-H threshold
    "PT": dict(_COMMON, eps=0.2554, kappa_A=1.6, delta95=0.361, profiles="prf", H=0.89,
               beta_N_max=2.8, needs_LH=True),
    # MANTA shape (R0 4.55, a 1.2, kappa 1.4, delta -0.5 at the separatrix), analytic profiles,
    # L-mode edge: no L-H requirement, MANTA's own H98 0.79 and a lower beta limit
    "NT": dict(_COMMON, eps=1.2 / 4.55, kappa_A=1.4, delta95=-0.5 / 1.8, profiles="analytic", H=0.79,
               beta_N_max=2.0, needs_LH=False, triangularity_ratio_sep_to_psi95=1.8),
}
NU_T = 2.5
VARIANTS = {
    "nom": dict(dH=0.0, dnu=0.0, extra_O=0.0),
    # benchmark.md pessimistic corner: peaking -0.4 (temperature and both densities), H98 -0.15,
    # Z_eff +0.3. Oxygen at 0.3/56 adds 0.3 to Z_eff (Z(Z-1) = 56 per fully stripped oxygen ion).
    "adv": dict(dH=-0.15, dnu=-0.4, extra_O=0.3 / 56),
    # peaking +0.4 (temperature and densities) at nominal H: more fusion at the same averages; the
    # wall limits (neutron load, coil life, q_par) must hold here too
    "hot": dict(dH=0.0, dnu=+0.4, extra_O=0.0),
}


def variant_peaking(fam, vname):
    """(nu_ne, nu_ni, nu_T) of a family under a variant."""
    dnu = VARIANTS[vname]["dnu"]
    return round(fam["nu_ne"] + dnu, 4), round(fam["nu_ni"] + dnu, 4), round(NU_T + dnu, 4)
R0S = [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0]
B0S = [6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
QSTARS = [3.36, 3.0, 2.6]          # 3.36 = the model's q* for ARC V3A at 12 MA (the paper's table gives 3.23);
                                   # MANTA at 10 MA is 3.33 in the model
N_GRID = (0.15, 1.0, 25)           # volume-average density as a fraction of the Greenwald density
T_GRID = (4.0, 30.0, 27)           # volume-average electron temperature, keV

# ----------------------------------------------------------------------------- limits and rules

LIM = dict(
    f_GW_line=0.90,     # Greenwald fraction on the line-average density (n_GW is defined on it), at every
                        # operating point, nominal and adverse (ARC V3A runs at 1.00 by this measure in this
                        # model, 0.87 on the volume average; the lab lead's revised gate caps it at 0.90)
    B_peak=23.0,        # T on the TF winding: ARC V0's design peak
    J_ratio=0.70,       # winding-pack current density / REBCO Je(B_peak, 20 K)
    q_par=40.0,         # GW/m^2 upstream parallel heat flux at the Eich lambda_q: "ARC V3A class" (an unbuilt
                        # design's value, not a demonstrated one); P_sep*B/R and f_rad for 10 GW/m^2 are reported
    NWL=2.5,            # MW/m^2 average neutron wall load
    coil_life=10.0,     # full-power years to the REBCO fluence limit
    t_flat_min=300.0,   # s, pulsed flat-top
    Q_eng_nom=3.0,
    Q_eng_adv=1.0,
)
PULSE = dict(t_dwell=300.0, ramp_MA_s=0.5, t_flat_cap=7200.0)   # 300 s: plant.md's pulsed example; the
                                                                 # solenoid recharge must fit inside installed power
# Scan ledger settings on top of plant.Assumptions: one heating wall-plug value for R1 and R2 (the R1
# benchmark's 0.5, ICRF and ECRH alike); thermal efficiency stays at plant's 0.40.
SCAN_ASM = dict(eta_heat=0.5)
# Blanket choice (plant.BLANKETS): its multiplication in the ledger, its Be layer in the cost, its extra radial
# build in the TF coil. "assumed" is the screening M 1.2 with no Be account; a SCAN_ASM M_n overrides it.
BLANKET = "assumed"
HELD = True          # adverse cooling, pump, fuel-cycle and site loads held at the larger of design and adverse size (the gate)
ADV_PFUS = 1.0       # multiplier on the adverse fusion power in the ledger (sensitivity only)
Q_PAR_DIV = 10.0     # GW/m^2: radiated fraction needed to bring q_par to this is reported
YEARS = 30.0         # plant life for the pulse count, at plant.CostAssumptions' capacity factor
# tritium burned per MW of D-T fusion per full-power year: 1 MW / 17.59 MeV x m_T x 3.156e7 s
T_KG_PER_MW_FPY = 1e6 / (17.59 * 1.602176634e-13) * 5.0074e-27 * 3.156e7
PHI_CS_ARC3, R0_ARC3 = 215.0, 4.62     # ARC V3A CS flux, Wb; scaled with R0^2 (same CS field and build)
GW_Q = 10.0                            # GW-class check: Q_plasma >= 10
HEAT_FLOOR = 1 / 50                    # pulsed: absorbed heating >= P_fus/50 (ARC V3A: 21.5 MW RF absorbed
                                       # + 0.8 MW ohmic at 1133 MW, [ARC3] Table 4, i.e. P_fus/52.7 RF alone)
GAMMA_CD = 0.3                         # steady state: current-drive efficiency, 1e20 A/(W m^2) (ECCD, ITER class)
P_INST = [20, 30, 50, 75, 100, 150, 200, 300]   # installed absorbed heating levels, MW
# HTS: ARC V0's winding pack carries ~520 A/mm^2 at 23 T peak. Holding the build fractions, J scales
# as B_peak / R_inboard. REBCO Je ~1170 A/mm^2 at 20 T, 20 K, falling as B^-0.7.
J_ARC0, BPK_ARC0 = 520.0, 23.0
JE_20T, JE_ALPHA = 1170.0, 0.7
STRAIN_DESIGN, STRAIN_IRREV = 0.2, 0.4  # %: an assumption, not computed: the structure is sized at the
                                        # stress plant.CostAssumptions uses, taken to hold this strain
# coil fluence: ARC V0 reaches 9 FPY at its neutron wall load; lifetime scales inversely with the wall load
COIL_LIFE_ARC0 = 9.0
ARC0 = dict(R0=3.3, a=1.13, kappa=1.84, B0=9.2, P_n=420.0)


def greenwald_n19(R0, B0, q_star, fam):
    """Greenwald density (1e19 m^-3) and Ip (MA) from the q* that cfspopcon uses (ITER Physics Basis)."""
    e, k, d = fam["eps"], fam["kappa_A"], fam["delta95"]
    f = ((1 + k ** 2 * (1 + 2 * d ** 2 - 1.2 * d ** 3)) / 2) * ((1.17 - 0.65 * e) / (1 - e ** 2) ** 2)
    a = e * R0
    Ip = 5 * a * a * B0 * f / (R0 * q_star)
    return 10 * Ip / (math.pi * a * a), Ip


def machines(quick=False):
    if quick:
        return [(4.5, 11.0, 3.0)]
    return [(r, b, q) for r in R0S for b in B0S for q in QSTARS]


def variant_H(fam, sname, vname):
    """The confinement multiplier on a scaling: family H98 + the scaling's offset + the variant's change."""
    return round(fam["H"] + SCALING_RUNS[sname][1] + VARIANTS[vname]["dH"], 4)


def jobs(quick=False):
    out = []
    for fname, fam in FAMILIES.items():
        for (R0, B0, qs) in machines(quick):
            nGW, _ = greenwald_n19(R0, B0, qs, fam)
            grid = (N_GRID[0] * nGW, N_GRID[1] * nGW, N_GRID[2], *T_GRID)
            machine = dict(R0=R0, B0=B0, q_star=qs, CS_flux=PHI_CS_ARC3 * (R0 / R0_ARC3) ** 2)
            base = {k: fam[k] for k in ("eps", "kappa_A", "delta95", "profiles", "nu_ne", "nu_ni",
                                         "Ti_Te", "a_LT", "impurities", "triangularity_ratio_sep_to_psi95")
                    if k in fam}
            for sname, (scaling, dH) in SCALING_RUNS.items():
                for vname, v in VARIANTS.items():
                    nu_ne, nu_ni, nu_T = variant_peaking(fam, vname)
                    family = dict(base, nu_ne=nu_ne, nu_ni=nu_ni)
                    variant = dict(H=variant_H(fam, sname, vname), nu_T=nu_T, extra_O=v["extra_O"])
                    key = dict(family=fname, R0=R0, B0=B0, q_star=qs, scaling=sname, variant=vname)
                    out.append((key, machine, family, variant, scaling, grid))
    return out


def cache_path(job):
    key, machine, family, variant, scaling, grid = job
    h = hashlib.sha1(json.dumps([machine, family, variant, scaling, grid], sort_keys=True).encode()).hexdigest()[:10]
    k = key
    lab = CACHE_LABEL[scaling]     # two runs with the same inputs share a file (ITPA26dp is the R2 scan's ITPA26)
    return CACHE / f"{k['family']}_R{k['R0']}_B{k['B0']}_q{k['q_star']}_{lab}_{k['variant']}_{h}.npz"


def _run_one(job):
    p = cache_path(job)
    if p.exists():
        return str(p), 0.0
    import popcon
    t = time.time()
    _, machine, family, variant, scaling, grid = job
    out = popcon.run(machine, family, variant, scaling, grid)
    out.pop("dims", None)
    tmp = p.with_name(p.stem + ".part.npz")
    np.savez_compressed(tmp, **out)
    tmp.rename(p)
    return str(p), time.time() - t


def run_popcon(job_list, workers):
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = list({str(cache_path(j)): j for j in job_list if not cache_path(j).exists()}.values())
    print(f"POPCON: {len(job_list)} runs, {len(todo)} to do, {workers} workers", flush=True)
    if not todo:
        return
    t0 = time.time()
    with get_context("spawn").Pool(workers, maxtasksperchild=40) as pool:
        for i, _ in enumerate(pool.imap_unordered(_run_one, todo, chunksize=1), 1):
            if i % 50 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} done, {time.time() - t0:.0f} s", flush=True)


# ----------------------------------------------------------------------------- systems side

def tf_margins(R0, a, kappa, B0, ca):
    tf = plant.tf_coil(R0, a, kappa, B0, ca.d_in, ca.d_out)
    c0 = plant.CostAssumptions()     # ARC V0 at its own build: a thicker blanket moves our coil, not ARC's
    tf0 = plant.tf_coil(ARC0["R0"], ARC0["a"], ARC0["kappa"], ARC0["B0"], c0.d_in, c0.d_out)
    J = J_ARC0 * (tf["B_peak"] / BPK_ARC0) * (tf0["R_inboard"] / tf["R_inboard"])
    Je = JE_20T * (20.0 / tf["B_peak"]) ** JE_ALPHA
    return dict(B_peak=tf["B_peak"], R_inboard=tf["R_inboard"], J_wp=J, Je_crit=Je, J_ratio=J / Je,
                strain=STRAIN_DESIGN, strain_limit=STRAIN_IRREV)


def nwl_arc0():
    return ARC0["P_n"] / plant._surface(ARC0["R0"], ARC0["a"], ARC0["kappa"], 0.0)


def wall_load(P_fus, R0, a, kappa):
    """Average neutron wall load (MW/m^2) on the same surface nwl_arc0 uses (plant._surface at the
    plasma edge), so the coil-life ratio to ARC V0 compares like with like."""
    return plant.F_NEUTRON * np.asarray(P_fus, dtype=float) / plant._surface(R0, a, kappa, 0.0)


@lru_cache(maxsize=None)
def line_over_volume(profiles, nu_ne, nu_T, a_LT):
    """Line-average (central chord, in rho) over volume-average electron density for cfspopcon's own
    profile shape at this peaking. Analytic profiles: n ~ (1 - rho^2)^(nu - 1); PRF: cfspopcon's fit."""
    rho = np.linspace(0.0, 1.0, 2001)
    if profiles == "analytic":
        n = nu_ne * (1 - rho ** 2) ** (nu_ne - 1)
    else:
        from cfspopcon.formulas.plasma_profiles.numerical_profile_fits import \
            evaluate_density_and_temperature_profile_fits as ev
        _, n = ev.unitless_func(rho=rho, T_avol=10.0, n_avol=1.0, temperature_peaking=nu_T, nu_n=nu_ne,
                                aLT=a_LT, dataset="PRF")
        n = np.asarray(n)
    return float(np.trapezoid(n, rho) / np.trapezoid(2 * rho * n, rho))


def line_ratio(fam, vname="nom"):
    nu_ne, _, nu_T = variant_peaking(fam, vname)
    return line_over_volume(fam["profiles"], nu_ne, nu_T, fam["a_LT"])


def plasma_base(d, fam, vname="nom"):
    with np.errstate(invalid="ignore"):
        f_line = d["greenwald_fraction"] * line_ratio(fam, vname)
        ok = (f_line <= LIM["f_GW_line"]) & (d["normalized_beta"] <= fam["beta_N_max"]) & (d["P_fusion"] > 0)
        # cfspopcon clips the auxiliary power at zero; a point whose alpha and ohmic heating exceed the loss
        # power is over-ignited and not a steady operating point, so drop it (0.5 MW tolerance)
        ok &= d["P_in"] - d["P_alpha"] - d["P_ohmic"] >= -0.5
        # a point that radiates all its heating has no power across the separatrix (cfspopcon clips it at zero):
        # it is a radiative collapse, not an operating point, and its divertor numbers are meaningless
        ok &= d["power_crossing_separatrix"] > 0
        if fam["needs_LH"]:
            ok &= d["ratio_of_P_SOL_to_P_LH"] >= 1.0
    return ok


def plasma_side(d, fam, mode, R0, vname="nom"):
    """Absorbed heating, current-drive power, flat-top and the plasma-side validity mask for one run."""
    P_fus, P_aux, P_ohm = d["P_fusion"], d["P_auxiliary_absorbed"], d["P_ohmic"]
    ok = plasma_base(d, fam, vname)
    with np.errstate(invalid="ignore"):
        n20 = d["average_electron_density"] / 10.0
        I_CD = d["plasma_current"] * (1 - np.clip(d["bootstrap_fraction"], 0, 1))
        P_CD = n20 * R0 * I_CD / GAMMA_CD / 1e6                    # MW
        if mode == "pulsed":
            P_heat = P_aux.copy()
            ok &= P_aux >= HEAT_FLOOR * P_fus
            t_flat = np.minimum(d["max_flattop_duration"], PULSE["t_flat_cap"])
            ok &= t_flat >= LIM["t_flat_min"]
        else:
            P_heat = P_aux + P_ohm      # no transformer: the sources replace the ohmic power too
            ok &= P_heat >= P_CD
            t_flat = np.full_like(P_fus, np.nan)
    return ok, P_heat, P_CD, t_flat


def make_op(i, d, geo, mode, P_heat, P_CD, t_flat):
    R0, a, kappa, B0 = geo
    Pf, Ph = float(d["P_fusion"][i]), float(P_heat[i])
    if mode == "pulsed":
        t_ramp = float(d["plasma_current"][i]) / 1e6 / PULSE["ramp_MA_s"]
        return plant.OperatingPoint(P_fus=Pf, P_heat=Ph, R0=R0, a=a, kappa=kappa, B0=B0, heating={"ICRF": 1.0},
                                    t_flat=float(t_flat[i]), t_dwell=PULSE["t_dwell"], t_ramp_up=t_ramp,
                                    t_ramp_down=t_ramp)
    f_ec = min(1.0, float(P_CD[i]) / Ph) if Ph > 0 else 1.0
    heating = {"ECRH": 1.0} if f_ec >= 1.0 else {"ECRH": f_ec, "ICRF": 1 - f_ec}
    return plant.OperatingPoint(P_fus=Pf, P_heat=Ph, R0=R0, a=a, kappa=kappa, B0=B0, heating=heating)


def adverse_asm(asm, P_cryo_nominal):
    """plant.r2_corner's engineering side: heating wall-plug 40 %, cryoplant power x2."""
    return replace(asm, eta_heat=0.40, P_cryo_override=2 * P_cryo_nominal)


ASM_CASES = {
    "full": {},
    # plant.md Limitations item 1: site and cooling loads are scaled from EU-DEMO
    "no_site": dict(P_site_ref=0.0, f_site=0.0),
}


def scan_asm(asm_case="full"):
    """plant.Assumptions with the scan's blanket (BLANKET), settings (SCAN_ASM) and a ledger case."""
    b = plant.BLANKETS[BLANKET]
    base = replace(plant.Assumptions(), M_n=b.M_hot, M_low=b.M_low)
    return replace(base, **dict(SCAN_ASM, **ASM_CASES[asm_case]))


def scan_ca():
    """plant.CostAssumptions with the scan's blanket: Be layer and radial build."""
    return plant.with_blanket(BLANKET)[1]


def adv_arrays(leds, ops, asm):
    """The adverse ledgers as arrays, with each point's turbine factor (the share of thermal energy that reaches
    the turbine over a cycle when the dwell is bridged by storage; 1 for steady state or grid dwell)."""
    tc = np.array([l["t_cycle"] for l in leds], dtype=float)
    td = np.array([0.0 if l["steady"] else o.t_dwell for l, o in zip(leds, ops)], dtype=float)
    k = tc / (tc + (1 - asm.eta_store) / asm.eta_store * td) if asm.dwell_mode == "storage" else np.ones_like(tc)
    return dict(Eg=np.array([l["E_gross"] for l in leds], dtype=float),
                Er=np.array([l["E_recirc"] for l in leds], dtype=float),
                Pth=np.array([l["P_th_burn"] for l in leds], dtype=float),
                Pf=np.array([o.P_fus for o in ops], dtype=float), Ph=np.array([o.P_heat for o in ops], dtype=float),
                Qs=np.array([l["Q_eng"] for l in leds], dtype=float), tc=tc, k=k)


def held(A, asm, P_th_nom, P_fus_nom):
    """(Q_eng, P_net) of adverse points with the coolant pumps, the cooling water/air/BOP load and the fuel cycle
    held at the larger of the size of the nominal point they are built for and the adverse point's own size (the
    gate's reading), instead of scaling with the adverse thermal and fusion power. A weaker adverse plasma does
    not shrink the plant's loads; a re-tuned adverse plasma larger than the design (it can run at higher density)
    carries its own larger loads, not the design's. Closed form on plant.power_ledger: those loads are linear in
    P_th_burn and P_fus, so the held ledger is the adverse one plus the shortfall to design size, never minus
    (pump heat goes to the coolant and the turbine). test_scan checks both sides against power_ledger with the
    loads rescaled. With HELD off the loads scale (the upper end)."""
    on = 1.0 if HELD else 0.0
    dth = on * np.maximum(P_th_nom - A["Pth"], 0.0)
    dfus = on * np.maximum(P_fus_nom - A["Pf"], 0.0)
    dpump = asm.f_pump * dth
    Eg = A["Eg"] + asm.eta_th * A["k"] * asm.f_pump_heat * dpump * A["tc"]
    Er = A["Er"] + (dpump + asm.p_fuel_cycle * dfus + asm.f_site * dth) * A["tc"]
    return Eg / Er, (Eg - Er) / A["tc"]


def evaluate_machine(args):
    """All designs (mode x installed heating) on one machine under one scaling and one ledger case."""
    key, paths, asm_case = args
    fam = FAMILIES[key["family"]]
    asm, ca = scan_asm(asm_case), scan_ca()
    ca_fab = replace(ca, basis="fabricated")
    runs = {}
    for v, p in paths.items():
        with np.load(p) as z:
            runs[v] = {k: np.asarray(z[k], dtype=float) for k in z.files}
    nom, adv, hot = runs["nom"], runs["adv"], runs["hot"]
    if ADV_PFUS != 1.0:
        adv["P_fusion"] = adv["P_fusion"] * ADV_PFUS
    R0, B0 = key["R0"], key["B0"]
    a = fam["eps"] * R0
    kappa = float(np.nanmedian(nom["separatrix_elongation"]))
    geo = (R0, a, kappa, B0)
    tf = tf_margins(R0, a, kappa, B0, ca)
    machine_ok = tf["B_peak"] <= LIM["B_peak"] and tf["J_ratio"] <= LIM["J_ratio"]
    nwl0 = nwl_arc0()
    H = dict(nom=variant_H(fam, key["scaling"], "nom"), adv=variant_H(fam, key["scaling"], "adv"))

    def walls(d):
        nwl = wall_load(d["P_fusion"], R0, a, kappa)
        with np.errstate(divide="ignore", invalid="ignore"):
            life = COIL_LIFE_ARC0 * nwl0 / nwl
            ok = (nwl <= LIM["NWL"]) & (life >= LIM["coil_life"]) & (d["q_parallel"] <= LIM["q_par"])
        return nwl, life, ok

    nwl, life, w_ok = walls(nom)
    h_nwl, h_life, hw_ok = walls(hot)    # the same (n, T) at peaking +0.4: the wall must take it too
    a_nwl, a_life, aw_ok = walls(adv)    # the adverse plasma must stay inside the same wall limits

    summary = dict(key=key, machine_ok=bool(machine_ok), tf=tf, kappa=kappa, a=a, modes={},
                   Ip_MA=float(np.nanmedian(nom["plasma_current"])) / 1e6)
    # GW-class check: the largest fusion power the plasma limits allow on this machine at Q_plasma >= 10
    Pf_lim = np.where(plasma_base(nom, fam) & (nom["P_auxiliary_absorbed"] <= nom["P_fusion"] / GW_Q),
                      nom["P_fusion"], -np.inf)
    summary["P_fus_max"] = float(np.max(Pf_lim)) if np.isfinite(np.max(Pf_lim)) else None
    walls_rec = dict(nwl=nwl, life=life, h_nwl=h_nwl, h_life=h_life, a_nwl=a_nwl, a_life=a_life)
    designs = []
    for mode in ("pulsed", "steady"):
        ok, P_heat, P_CD, t_flat = plasma_side(nom, fam, mode, R0)
        a_ok, aP_heat, aP_CD, at_flat = plasma_side(adv, fam, mode, R0, "adv")
        a_ok = a_ok & aw_ok
        ms = dict(n_plasma_ok=int(ok.sum()), n_wall_ok=int((ok & w_ok & hw_ok).sum()), Q_eng_max=None,
                  adv_Q_eng_max=None)
        summary["modes"][mode] = ms
        cand = list(zip(*np.nonzero(ok & w_ok & hw_ok)))
        adv_pts = [(i, make_op(i, adv, geo, mode, aP_heat, aP_CD, at_flat)) for i in zip(*np.nonzero(a_ok))]
        adv_cache, rt_cache = {}, {}

        def adv_set(c):
            # every valid adverse point's ledger at nominal cryo c (rounded up to 0.1 MW), loads scaling
            if c not in adv_cache:
                asm2 = adverse_asm(asm, c)
                leds = [plant.power_ledger(op2, asm2) for _, op2 in adv_pts]
                adv_cache[c] = (asm2, leds, adv_arrays(leds, [o for _, o in adv_pts], asm2) if leds else None)
            return adv_cache[c]

        def held_one(op, led, op2, led2):
            asm2 = adverse_asm(asm, math.ceil(led["P_cryo"] * 10) / 10)
            q, pn = held(adv_arrays([led2], [op2], asm2), asm2, led["P_th_burn"], op.P_fus)
            return dict(Q_eng=float(q[0]), P_net=float(pn[0]))

        def adverse_retuned(P_inst, op, led):
            # The gate's reading: the adverse plasma re-tuned to its best (n, T), valid there and inside the same
            # wall limits, with its heating inside the installed heating; best by Q_eng with the loads held at the
            # size of this nominal point. Also returns the best with the loads scaling (the upper end).
            c = math.ceil(led["P_cryo"] * 10) / 10
            k = (P_inst, c, led["P_th_burn"], op.P_fus)
            if k not in rt_cache:
                asm2, leds, A = adv_set(c)
                fit = A["Ph"] <= P_inst if A is not None else None
                if fit is None or not fit.any():
                    rt_cache[k] = (None, None)
                else:
                    qh, pnh = held(A, asm2, led["P_th_burn"], op.P_fus)
                    qs = A["Qs"]
                    mk = lambda j: (adv_pts[j][0], leds[j], adv_pts[j][1],
                                    dict(Q_eng=float(qh[j]), P_net=float(pnh[j])))
                    rt_cache[k] = (mk(int(np.where(fit, qh, -np.inf).argmax())),
                                   mk(int(np.where(fit, qs, -np.inf).argmax())))
            return rt_cache[k]

        pts = []
        for i in cand:
            op = make_op(i, nom, geo, mode, P_heat, P_CD, t_flat)
            led = plant.power_ledger(op, asm)
            if ms["Q_eng_max"] is None or led["Q_eng"] > ms["Q_eng_max"]:
                ms["Q_eng_max"] = led["Q_eng"]
            if led["Q_eng"] <= 1.0 or led["P_net"] <= 0:     # kept for the ranking; the gate is applied below
                continue
            c0 = plant.cost(op, led, ca)["overnight"]
            c1 = plant.cost(replace(op, P_heat=op.P_heat + 100.0), led, ca)["overnight"]
            # The strict reading: the adverse corner at the same (n, T): the machine is run at its operating point
            # and the plasma turns out worse there. The engineering side is plant.r2_corner's (cryo from this
            # point, rounded up to 0.1 MW), with the loads held at this point's size.
            same = None
            if a_ok[i]:
                op2 = make_op(i, adv, geo, mode, aP_heat, aP_CD, at_flat)
                led2 = plant.power_ledger(op2, adverse_asm(asm, math.ceil(led["P_cryo"] * 10) / 10))
                same = (op2, led2, held_one(op, led, op2, led2))
            pts.append((i, op, led, c0, (c1 - c0) / 100.0, same))     # overnight is linear in installed heating
        if adv_pts and cand:
            # best adverse Q_eng with no heating cap and the loads scaling, at the nominal cryo of the first
            # candidate (diagnostic)
            op0 = make_op(cand[0], nom, geo, mode, P_heat, P_CD, t_flat)
            ms["adv_Q_eng_max"] = float(adv_set(math.ceil(plant.power_ledger(op0, asm)["P_cryo"] * 10) / 10)[2]["Qs"].max())

        for P_inst in P_INST:
            best = best_pass = best_rt = best_close = None
            for p in pts:
                i, op, led, c0, s, same = p
                if op.P_heat > P_inst:
                    continue
                pk = (c0 + s * (P_inst - op.P_heat)) / led["P_net"] * 1e3
                if best is None or pk < best[0]:
                    best = (pk, p)
                if passes(machine_ok, led, same, P_inst) and (best_pass is None or pk < best_pass[0]):
                    best_pass = (pk, p)
                rt = adverse_retuned(P_inst, op, led)[0]
                if passes_retuned(machine_ok, led, rt) and (best_rt is None or pk < best_rt[0]):
                    best_rt = (pk, p)
                # the point closest to the gate: the highest gate margin (the lower of nominal Q_eng / 3 and the
                # adverse re-tuned Q_eng with the loads held), then the cheapest
                mg = (gate_margin(led["Q_eng"], rt and rt[3]["Q_eng"]), -pk)
                if best_close is None or mg > best_close[2]:
                    best_close = (pk, p, mg)
            if best is None:
                continue
            # the cheapest point that passes the gate (re-tuned), the cheapest that passes the strict reading, the
            # point closest to the gate and the cheapest point whatever the gate, each once
            chosen = []
            for c in (best_rt, best_pass, best_close and best_close[:2], best):
                if c is not None and all(c[1] is not o[1] for o in chosen):
                    chosen.append(c)
            for pk, (i, op, led, c0, s, same) in chosen:
                rt, rt_scale = adverse_retuned(P_inst, op, led)
                r2c = None
                if same is not None:
                    r2c = plant.r2_corner(op, asm, P_fus_adverse=same[0].P_fus,
                                          P_heat_adverse=same[0].P_heat)[1]["Q_eng"]
                op_inst = replace(op, P_heat=float(P_inst))
                exact, fab = plant.cost(op_inst, led, ca), plant.cost(op_inst, led, ca_fab)
                d = dict(
                    key=dict(key, mode=mode, P_inst=P_inst), asm_case=asm_case, machine_ok=bool(machine_ok), tf=tf,
                    H=H, per_kWe=exact["per_kWe_net"], per_kWe_linear=pk, overnight=exact["overnight"],
                    COE=exact["COE"], per_kWe_fab=fab["per_kWe_net"], overnight_fab=fab["overnight"],
                    COE_fab=fab["COE"], TF_struct_t=exact["tf"]["M_struct_t"],
                    op=asdict(op),
                    nom=point_record(nom, hot, i, op, led, mode, P_CD, walls_rec, fam, P_inst),
                    adv=(None if same is None else
                         adv_record(adv, (i, same[1], same[0], same[2]), mode, aP_CD, walls_rec, fam)),
                    adv_retuned=(None if rt is None else adv_record(adv, rt, mode, aP_CD, walls_rec, fam)),
                    adv_retuned_scale=(None if rt_scale is None else
                                       adv_record(adv, rt_scale, mode, aP_CD, walls_rec, fam)),
                    adv_r2_corner_Q_eng=r2c,
                )
                d["gate"] = gate(d)
                d["gate_retuned"] = gate_retuned(d)
                assert d["gate"] == passes(machine_ok, led, same, P_inst)
                assert d["gate_retuned"] == passes_retuned(machine_ok, led, rt)
                designs.append(d)
    return summary, designs


def point_record(d, hot, i, op, led, mode, P_CD, w, fam, P_inst):
    g = lambda k: float(d[k][i])
    q_par = g("q_parallel")
    q_narrow = 10 * q_par
    P_SOL, P_rad, P_in = g("power_crossing_separatrix"), g("P_radiation"), g("P_in")
    f_sol = max(0.0, 1 - Q_PAR_DIV / q_par) if q_par > 0 else 0.0    # share of P_SOL to radiate for 10 GW/m^2
    pulsed = mode == "pulsed"
    cf = plant.CostAssumptions().capacity_factor
    return dict(
        n19=g("average_electron_density"), T_keV=g("average_electron_temp"), Ip_MA=g("plasma_current") / 1e6,
        P_fus=op.P_fus, P_heat=op.P_heat, heating=op.heating, P_CD=float(P_CD[i]) if mode == "steady" else None,
        P_ohmic=g("P_ohmic"), f_BS=g("bootstrap_fraction"), f_GW=g("greenwald_fraction"),
        f_GW_line=g("greenwald_fraction") * line_ratio(fam),
        beta_N=g("normalized_beta"), P_SOL=P_SOL, P_SOL_over_P_LH=g("ratio_of_P_SOL_to_P_LH"),
        P_rad=P_rad, P_in=P_in, Z_eff=g("z_effective"), tau_E=g("energy_confinement_time"),
        W_MJ=g("plasma_stored_energy"), PB_over_R=g("PB_over_R"),
        lambda_q_mm=g("lambda_q"), q_par=q_par, q_par_narrow=q_narrow,
        # extra dissipation needed at lambda_q/10 to bring q_par back to the 40 GW/m^2 ARC V3A runs at
        f_diss_extra_narrow=max(0.0, 1 - LIM["q_par"] / q_narrow) if q_narrow > 0 else 0.0,
        # radiated fraction needed for q_par 10 GW/m^2: of P_SOL (SOL and divertor), and in total (core
        # radiation plus that) as a share of the power into the plasma
        f_rad_sol_10=f_sol, f_rad_total_10=(P_rad + f_sol * P_SOL) / P_in if P_in > 0 else None,
        NWL=float(w["nwl"][i]), coil_life_FPY=float(w["life"][i]), cold_load_kW=led["Q_cold_kW"],
        coil_nuclear_kW=plant.Assumptions().f_coil_nuc * led["P_n"] * 1e3,
        hot=dict(P_fus=float(hot["P_fusion"][i]), NWL=float(w["h_nwl"][i]), coil_life_FPY=float(w["h_life"][i]),
                 q_par=float(hot["q_parallel"][i]), beta_N=float(hot["normalized_beta"][i]),
                 f_GW_line=float(hot["greenwald_fraction"][i]) * line_ratio(fam, "hot")),
        t_flat=op.t_flat, t_cycle=led["t_cycle"], duty=led["duty"], V_loop=g("loop_voltage"),
        pulses_life=(YEARS * cf * 3.156e7 / led["t_cycle"]) if pulsed else 0.0,
        E_CS_MJ=led["E_CS_MJ"], P_cs_charge=led["P_cs_charge"], P_inst=P_inst,
        T_burn_kg_FPY=op.P_fus * T_KG_PER_MW_FPY,
        Q_plasma=led["Q_plasma"], Q_eng=led["Q_eng"], P_net=led["P_net"], P_gross=led["P_gross"],
        P_recirc=led["P_recirc"], P_cryo=led["P_cryo"], P_th_burn=led["P_th_burn"], breakdown=led["breakdown"],
    )


def adv_record(d, ab, mode, P_CD, w, fam):
    """An adverse point: Q_eng and P_net with the loads held at design size (the gate's), and with them
    scaling (`_scale`, the upper end)."""
    i, led, op, hd = ab
    g = lambda k: float(d[k][i])
    return dict(op=asdict(op), n19=g("average_electron_density"), T_keV=g("average_electron_temp"), P_fus=op.P_fus,
                P_heat=op.P_heat, P_CD=float(P_CD[i]) if mode == "steady" else None, f_GW=g("greenwald_fraction"),
                f_GW_line=g("greenwald_fraction") * line_ratio(fam, "adv"),
                beta_N=g("normalized_beta"), Z_eff=g("z_effective"), t_flat=op.t_flat, Q_plasma=led["Q_plasma"],
                Q_eng=hd["Q_eng"], P_net=hd["P_net"], Q_eng_scale=led["Q_eng"], P_net_scale=led["P_net"],
                P_cryo=led["P_cryo"], NWL=float(w["a_nwl"][i]), coil_life_FPY=float(w["a_life"][i]),
                q_par=g("q_parallel"))


def passes(machine_ok, led, same, P_inst):
    return bool(machine_ok and led["Q_eng"] >= LIM["Q_eng_nom"] and same is not None
                and same[0].P_heat <= P_inst and same[2]["Q_eng"] > LIM["Q_eng_adv"])


def passes_retuned(machine_ok, led, rt):
    return bool(machine_ok and led["Q_eng"] >= LIM["Q_eng_nom"] and rt is not None
                and rt[3]["Q_eng"] > LIM["Q_eng_adv"])


def gate_retuned(des):
    """The R2 gate (lab lead's revision): coil limits, nominal Q_eng >= 3, and Q_eng > 1 with the loads held at
    design size at the adverse plasma's best (n, T) inside the installed heating and the same wall and Greenwald
    limits (adv_retuned). Wall limits are applied before a point is kept."""
    a = des["adv_retuned"]
    return bool(des["machine_ok"] and des["nom"]["Q_eng"] >= LIM["Q_eng_nom"] and a is not None
                and a["P_heat"] <= des["key"]["P_inst"] and a["Q_eng"] > LIM["Q_eng_adv"])


def gate(des):
    """The strict reading, shown beside the gate: the adverse corner at the same (n, T), loads held, with the
    adverse heating inside the installed heating."""
    a = des["adv"]
    return bool(des["machine_ok"] and des["nom"]["Q_eng"] >= LIM["Q_eng_nom"] and a is not None
                and a["P_heat"] <= des["key"]["P_inst"] and a["Q_eng"] > LIM["Q_eng_adv"])


def run_systems(job_list, workers):
    groups = {}
    for job in job_list:
        k = job[0]
        g = (k["family"], k["R0"], k["B0"], k["q_star"], k["scaling"])
        groups.setdefault(g, {})[k["variant"]] = str(cache_path(job))
    tasks = []
    for case in ASM_CASES:
        for g, paths in sorted(groups.items()):
            key = dict(family=g[0], R0=g[1], B0=g[2], q_star=g[3], scaling=g[4])
            tasks.append((key, paths, case))
    t0 = time.time()
    with get_context("spawn").Pool(workers) as pool:
        res = pool.map(evaluate_machine, tasks, chunksize=2)
    out = {c: dict(machines=[], designs=[]) for c in ASM_CASES}
    for (key, paths, case), (summ, des) in zip(tasks, res):
        out[case]["machines"].append(summ)
        out[case]["designs"] += des
    n = sum(len(v["designs"]) for v in out.values())
    print(f"systems: {len(tasks)} machine-scaling-ledger cases, {n} designs, {time.time() - t0:.0f} s", flush=True)
    return out


# ----------------------------------------------------------------------------- report

def mkey(k):
    return (k["family"], k["R0"], k["B0"], k["q_star"], k["mode"], k["P_inst"])


GATES = (("gate_retuned", "the gate: adverse plasma re-tuned to its best n, T inside the installed heating, loads held"),
         ("gate", "strict reading: adverse plasma at the same n, T, loads held"))
SC_LABEL = {"IPB98": "IPB98(y,2)", "ITPA26": "2026 fit", "ITPA26dp": "2026 fit x family H98 (double-penalised)"}


def best_of(designs, g="gate_retuned", **filt):
    ds = [d for d in designs if d.get(g) and all(d["key"].get(f) == v for f, v in filt.items())]
    return min(ds, key=lambda d: d["per_kWe"]) if ds else None


def one_per_key(designs, g="gate_retuned", prefer_gate=True):
    """A key can carry up to four records (cheapest pass, cheapest strict pass, closest to the gate, cheapest
    overall): keep the one passing gate g if there is one, else the cheaper."""
    by = {}
    for d in designs:
        k = (mkey(d["key"]), d["key"]["scaling"])
        o = by.get(k)
        if o is None or ((bool(d.get(g)) and prefer_gate), -d["per_kWe"]) > (
                (bool(o.get(g)) and prefer_gate), -o["per_kWe"]):
            by[k] = d
    return by


def _pair(by):
    return [v for v in by.values() if all(s in v for s in GATE_SCALINGS)]


def both_scalings(designs, g="gate_retuned"):
    """Designs that pass gate g under both gate scalings, ranked by the worse of the two costs."""
    by = {}
    for d in designs:
        if d.get(g) and d["key"]["scaling"] in GATE_SCALINGS:
            o = by.setdefault(mkey(d["key"]), {}).get(d["key"]["scaling"])
            if o is None or d["per_kWe"] < o["per_kWe"]:
                by[mkey(d["key"])][d["key"]["scaling"]] = d
    pairs = [(max(v[s]["per_kWe"] for s in GATE_SCALINGS), v) for v in _pair(by)]
    pairs.sort(key=lambda x: x[0])
    return pairs


def cheapest_pairs(designs):
    """The cheapest point on each design within machine limits, passing or not, paired across the gate scalings."""
    by = {}
    for (mk, sc), d in one_per_key([d for d in designs if d["machine_ok"]], prefer_gate=False).items():
        if sc in GATE_SCALINGS:
            by.setdefault(mk, {})[sc] = d
    return sorted([(max(x[s]["per_kWe"] for s in GATE_SCALINGS), x) for x in _pair(by)], key=lambda t: t[0])


def gate_margin(q_nom, q_adv):
    """How far a point is from the gate as one number: the lower of nominal Q_eng / 3 and the adverse re-tuned
    Q_eng (loads held) / 1, so 1 or more on both means the Q_eng part of the gate is met; no adverse point inside
    the installed heating counts as 0."""
    return min(q_nom / LIM["Q_eng_nom"], max(q_adv if q_adv is not None else 0.0, 0.0) / LIM["Q_eng_adv"])


def d_margin(d):
    return gate_margin(d["nom"]["Q_eng"], d["adv_retuned"]["Q_eng"] if d.get("adv_retuned") else None)


def closest_pairs(designs):
    """Designs closest to the gate: machine within limits on both gate scalings, ranked by the worse of the two gate
    margins (see gate_margin), then by the worse cost; on each scaling the record with the highest margin."""
    by = {}
    for d in designs:
        if d["machine_ok"] and d["key"]["scaling"] in GATE_SCALINGS:
            o = by.setdefault(mkey(d["key"]), {}).get(d["key"]["scaling"])
            if o is None or (d_margin(d), -d["per_kWe"]) > (d_margin(o), -o["per_kWe"]):
                by[mkey(d["key"])][d["key"]["scaling"]] = d
    out = [(min(d_margin(v[s]) for s in GATE_SCALINGS), v) for v in _pair(by)]
    return sorted(out, key=lambda t: (-t[0], max(t[1][s]["per_kWe"] for s in GATE_SCALINGS)))


def per_machine(pairs):
    """Keep the first pair on each machine and mode: one row per machine, at its best installed heating."""
    seen, out = set(), []
    for c, v in pairs:
        k = mkey(v[GATE_SCALINGS[0]]["key"])[:5]
        if k not in seen:
            seen.add(k)
            out.append((c, v))
    return out


def headline(designs):
    """The headline design and which reading picked it: the gate, else the design closest to it, else cheapest."""
    pr = both_scalings(designs, "gate_retuned")
    if pr:
        return pr[0][1], "the cheapest design that passes the gate under both scalings"
    pr = closest_pairs(designs)
    if pr:
        return pr[0][1], ("no design passes the gate; this is the design closest to it (the highest worse-scaling gate "
                          "margin: the lower of nominal Q_eng / 3 and adverse re-tuned Q_eng, loads held)")
    pr = cheapest_pairs(designs)
    return (pr[0][1], "cheapest design within limits (no design reaches nominal Q_eng 3)") if pr else (None, "none")


def fmt(x, f="{:.3g}"):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "-"
    return f.format(x)


def adv_cell(a, scale=False):
    """Adverse Q_eng (net MWe, line Greenwald fraction)."""
    if a is None:
        return "-"
    if scale:
        return f"{a['Q_eng_scale']:.2f} ({a['P_net_scale']:.0f})"
    return f"{a['Q_eng']:.2f} ({a['P_net']:.0f}, {a['f_GW_line']:.2f})"


def design_row(d):
    k, n = d["key"], d["nom"]
    return ("| {fam} | {R0} | {B0} | {qs} | {sc} | {mode} | {Pi} | {Ip:.1f} | {n19:.1f} | {T:.1f} | {fgw:.2f} | "
            "{Pf:.0f} | {Ph:.0f} | {Qe:.2f} | {Pn:.0f} | {Qr} | {Qs} | {Qa} | {pk:,.0f} | {pf:,.0f} | {coe:.0f} | "
            "{g} |").format(
        g=gate_label(d), fam=k["family"], R0=k["R0"], B0=k["B0"], qs=k["q_star"], sc=k["scaling"], mode=k["mode"],
        Pi=k["P_inst"], Ip=n["Ip_MA"], n19=n["n19"], T=n["T_keV"], fgw=n["f_GW_line"], Pf=n["P_fus"], Ph=n["P_heat"],
        Qe=n["Q_eng"], Pn=n["P_net"], Qr=adv_cell(d["adv_retuned"]), Qs=adv_cell(d["adv_retuned_scale"], True),
        Qa=adv_cell(d["adv"]), pk=d["per_kWe"], pf=d["per_kWe_fab"], coe=d["COE"])


def gate_label(d):
    return "pass" if d.get("gate_retuned") else "fail"


HDR = ("| Family | R0 (m) | B0 (T) | q* | Scaling | Mode | Installed heating (MW) | Ip (MA) | n (1e19) | T (keV) | "
       "fGW line | P_fus (MW) | P_heat (MW) | Q_eng nom | P_net nom (MWe) | adverse re-tuned, loads held: Q_eng "
       "(MWe net, fGW line) | upper end, loads scale: Q_eng (MWe net) | strict, same n, T: Q_eng (MWe net, fGW line) | "
       "$/kWe net, lean | $/kWe net, fabricated | COE lean ($/MWh) | Gate |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def margins_table(d):
    n, tf, a, r, rs = d["nom"], d["tf"], d["adv"], d["adv_retuned"], d["adv_retuned_scale"]
    fam = FAMILIES[d["key"]["family"]]
    steady = n["P_CD"] is not None
    R0, B0 = d["key"]["R0"], d["key"]["B0"]
    rows = [
        ("Greenwald fraction, line average", n["f_GW_line"], f"<= {LIM['f_GW_line']}",
         n["f_GW_line"] <= LIM["f_GW_line"]),
        ("Greenwald fraction, volume average", n["f_GW"], "reported", None),
        ("Greenwald fraction, line average, peaking +0.4 (not an operating point)", n["hot"]["f_GW_line"],
         "reported", None),
        ("beta_N", n["beta_N"], f"<= {fam['beta_N_max']}", n["beta_N"] <= fam["beta_N_max"]),
        ("H on this scaling, nominal / adverse", f"{d['H']['nom']:.2f} / {d['H']['adv']:.2f}",
         f"family H98 {fam['H']} <= 0.89; the 2026 fit is used as published", fam["H"] <= 0.89),
        ("P_SOL / P_LH", n["P_SOL_over_P_LH"], ">= 1 (PT only)" if fam["needs_LH"] else "not required (NT)",
         (n["P_SOL_over_P_LH"] >= 1) if fam["needs_LH"] else None),
        ("P_SOL / R (MW/m)", n["P_SOL"] / R0, "reported", None),
        ("P_sep B / R (MW T/m)", n["P_SOL"] * B0 / R0, "reported (ITER: about 85 at 100 MW, 5.3 T, 6.2 m)", None),
        ("lambda_q, Eich (mm)", n["lambda_q_mm"], "reported", None),
        ("q_par at Eich lambda_q (GW/m^2)", n["q_par"], f"<= {LIM['q_par']}: ARC V3A class (an unbuilt design's value)",
         n["q_par"] <= LIM["q_par"]),
        (f"radiated share of P_SOL needed for q_par {Q_PAR_DIV:.0f} GW/m^2", n["f_rad_sol_10"], "reported", None),
        (f"total radiated fraction (core + SOL) of P_in needed for q_par {Q_PAR_DIV:.0f} GW/m^2", n["f_rad_total_10"],
         "reported", None),
        ("q_par at lambda_q / 10 (GW/m^2)", n["q_par_narrow"], "reported", None),
        ("extra dissipation to bring lambda_q / 10 back to the q_par limit", n["f_diss_extra_narrow"], "reported",
         None),
        ("q_par at Eich lambda_q, peaking +0.4 (GW/m^2)", n["hot"]["q_par"], f"<= {LIM['q_par']}",
         n["hot"]["q_par"] <= LIM["q_par"]),
        ("neutron wall load (MW/m^2)", n["NWL"], f"<= {LIM['NWL']}", n["NWL"] <= LIM["NWL"]),
        ("neutron wall load, peaking +0.4 (MW/m^2)", n["hot"]["NWL"], f"<= {LIM['NWL']}", n["hot"]["NWL"] <= LIM["NWL"]),
        ("coil lifetime (FPY)", n["coil_life_FPY"], f">= {LIM['coil_life']}", n["coil_life_FPY"] >= LIM["coil_life"]),
        ("coil lifetime margin (lifetime / limit), nominal / peaking +0.4",
         f"{n['coil_life_FPY'] / LIM['coil_life']:.2f} / {n['hot']['coil_life_FPY'] / LIM['coil_life']:.2f}",
         ">= 1", n["hot"]["coil_life_FPY"] >= LIM["coil_life"]),
        ("coil nuclear heating (kW at 20 K)", n["coil_nuclear_kW"], "in the cryo load", None),
        ("total 20 K load, peak (kW)", n["cold_load_kW"], "in the cryo load", None),
        ("TF peak field (T); margin to the limit", f"{tf['B_peak']:.1f}; {LIM['B_peak'] - tf['B_peak']:.1f}",
         f"<= {LIM['B_peak']}", tf["B_peak"] <= LIM["B_peak"]),
        ("winding-pack J / REBCO Je (current-sharing margin = 1 - this)", tf["J_ratio"], f"<= {LIM['J_ratio']}",
         tf["J_ratio"] <= LIM["J_ratio"]),
        ("winding-pack J (A/mm^2)", tf["J_wp"], "reported", None),
        ("HTS strain (%) [A]", tf["strain"], f"< {tf['strain_limit']} irreversible (assumed, not computed)", None),
        ("flat-top (s)", n["t_flat"], f">= {LIM['t_flat_min']}" if not steady else "steady state",
         None if steady else n["t_flat"] >= LIM["t_flat_min"]),
        (f"pulses in {YEARS:.0f} years at {plant.CostAssumptions().capacity_factor:.0%} availability",
         n["pulses_life"], "reported; CS and TF fatigue not modelled" if not steady else "steady state", None),
        ("solenoid recharge in the dwell (MW grid)", n["P_cs_charge"], "inside the cycle ledger", None),
        ("tritium burned (kg per full-power year)", n["T_burn_kg_FPY"],
         "reported; breeding ratio untested until R3", None),
        ("current drive / absorbed heating (MW)", f"{fmt(n['P_CD'])} / {n['P_heat']:.1f}",
         "P_CD <= P_heat" if steady else f"P_heat >= P_fus/{1 / HEAT_FLOOR:.0f}",
         (n["P_CD"] <= n["P_heat"]) if steady else (n["P_heat"] >= HEAT_FLOOR * n["P_fus"])),
        ("Q_eng nominal, cycle average", n["Q_eng"], f">= {LIM['Q_eng_nom']}", n["Q_eng"] >= LIM["Q_eng_nom"]),
        ("P_net nominal (MWe)", n["P_net"], "reported", None),
        ("Q_eng adverse, re-tuned inside the installed heating, loads held (the gate)", r and r["Q_eng"],
         f"> {LIM['Q_eng_adv']}", r is not None and r["Q_eng"] > LIM["Q_eng_adv"]),
        ("P_net adverse, re-tuned, loads held (MWe)", r and r["P_net"], "reported", None),
        ("re-tuned adverse n (1e19) / T (keV) / P_fus (MW) / P_heat (MW)", "-" if r is None else
         f"{r['n19']:.1f} / {r['T_keV']:.1f} / {r['P_fus']:.0f} / {r['P_heat']:.1f}", "inside installed heating",
         None if r is None else r["P_heat"] <= d["key"]["P_inst"]),
        ("re-tuned adverse Greenwald line / NWL / coil life", "-" if r is None else
         f"{r['f_GW_line']:.2f} / {r['NWL']:.2f} / {r['coil_life_FPY']:.1f}", "same limits", None if r is None else bool(
             r["f_GW_line"] <= LIM["f_GW_line"] and r["NWL"] <= LIM["NWL"] and r["coil_life_FPY"] >= LIM["coil_life"])),
        ("upper end: Q_eng / P_net adverse re-tuned with the loads scaling", "-" if rs is None else
         f"{rs['Q_eng_scale']:.2f} / {rs['P_net_scale']:.0f}", "reported", None),
        ("strict: Q_eng / P_net adverse at the same n, T, loads held", "-" if a is None else
         f"{a['Q_eng']:.2f} / {a['P_net']:.0f}", f"> {LIM['Q_eng_adv']} (shown, not the gate)", None),
        ("strict: adverse heating / installed (MW); Greenwald line", "-" if a is None else
         f"{a['P_heat']:.1f} / {d['key']['P_inst']}; {a['f_GW_line']:.2f}", "reported", None),
        ("Q_eng adverse via plant.r2_corner (nominal pulse, loads scale)", d["adv_r2_corner_Q_eng"], "cross-check", None),
        ("$/kWe net, lean / fabricated basis", f"{d['per_kWe']:,.0f} / {d['per_kWe_fab']:,.0f}", "reported", None),
        ("overnight cost, lean / fabricated ($B)", f"{d['overnight'] / 1e3:.2f} / {d['overnight_fab'] / 1e3:.2f}",
         "reported", None),
        ("COE, lean / fabricated ($/MWh)", f"{d['COE']:.0f} / {d['COE_fab']:.0f}", "reported", None),
    ]
    out = ["| Margin | Value | Limit | Pass |", "|---|---|---|---|"]
    for name, v, lim, ok in rows:
        vs = v if isinstance(v, str) else fmt(v)
        out.append(f"| {name} | {vs} | {lim} | {'-' if ok is None else ('yes' if ok else 'NO')} |")
    return "\n".join(out)


def headline_no_site(d):
    """Q_eng of a design's own nominal and adverse points with P_site_ref = f_site = 0 (adverse loads held)."""
    asm = scan_asm("no_site")
    op = plant.OperatingPoint(**d["op"])
    led = plant.power_ledger(op, asm)
    asm2 = adverse_asm(asm, math.ceil(led["P_cryo"] * 10) / 10)
    q = []
    for k in ("adv", "adv_retuned"):
        if d[k] is None:
            q.append(None)
            continue
        op2 = plant.OperatingPoint(**d[k]["op"])
        q.append(float(held(adv_arrays([plant.power_ledger(op2, asm2)], [op2], asm2), asm2,
                            led["P_th_burn"], op.P_fus)[0][0]))
    return led["Q_eng"], q[0], q[1]


SENS = [
    ("base (wall-plug 0.5, dwell 300 s, thermal 0.40, M_n 1.2, fGW line <= 0.90, loads held)", {}),
    ("heating wall-plug 0.7", dict(SCAN_ASM=dict(eta_heat=0.7))),
    ("heating wall-plug 0.4", dict(SCAN_ASM=dict(eta_heat=0.4))),
    ("dwell 60 s", dict(PULSE=dict(PULSE, t_dwell=60.0))),
    ("dwell 600 s", dict(PULSE=dict(PULSE, t_dwell=600.0))),
    ("thermal efficiency 0.38", dict(SCAN_ASM=dict(SCAN_ASM, eta_th=0.38))),
    ("blanket multiplication 1.1", dict(SCAN_ASM=dict(SCAN_ASM, M_n=1.1))),
    ("Greenwald cap 0.85 (line)", dict(LIM=dict(LIM, f_GW_line=0.85))),
    ("adverse fusion power -5 % in the ledger", dict(ADV_PFUS=0.95)),
    ("adverse loads scale with power (upper end)", dict(HELD=False)),
]


def _eval_at(key, paths, mode, P_inst, patch):
    """Re-evaluate one machine with module settings patched; the design at (mode, P_inst): the cheapest that
    passes the gate, else the one closest to it, else the cheapest."""
    g = globals()
    old = {k: g[k] for k in patch}
    try:
        g.update(patch)
        _, des = evaluate_machine((key, paths, "full"))
    finally:
        g.update(old)
    ds = [d for d in des if d["key"]["mode"] == mode and d["key"]["P_inst"] == P_inst]
    if not ds:
        return None
    return max(ds, key=lambda d: (bool(d["gate_retuned"]), d_margin(d), -d["per_kWe"]))


def sensitivity(head, job_list):
    """The headline design (machine, mode, installed heating) re-evaluated with one setting changed at a time."""
    paths = {}
    for job in job_list:
        k = job[0]
        paths.setdefault((k["family"], k["R0"], k["B0"], k["q_star"], k["scaling"]), {})[k["variant"]] = \
            str(cache_path(job))
    k0 = head[GATE_SCALINGS[0]]["key"]
    cases = [(name, p, sc) for name, p in SENS for sc in GATE_SCALINGS] + \
            [("2026 fit x family H98 (double-penalised)", {}, "ITPA26dp")]
    rows = {}
    for name, patch, sc in cases:
        mk = (k0["family"], k0["R0"], k0["B0"], k0["q_star"], sc)
        if mk not in paths:
            continue
        key = dict(family=k0["family"], R0=k0["R0"], B0=k0["B0"], q_star=k0["q_star"], scaling=sc)
        rows.setdefault(name, {})[sc] = _eval_at(key, paths[mk], k0["mode"], k0["P_inst"], patch)
    return rows


def sens_cell(d):
    if d is None:
        return "no point within limits"
    r = d["adv_retuned"]
    adv = "-" if r is None else f"{r['Q_eng']:.2f} ({r['P_net']:.0f} MWe)"
    return f"{d['nom']['Q_eng']:.2f} / {adv} / {d['per_kWe']:,.0f} / {'pass' if d['gate_retuned'] else 'fail'}"


def tables(res, job_list=None):
    full, nosite = res["full"], res["no_site"]
    D = full["designs"]
    f2 = lambda x, f="{:.2f}": fmt(x, f)
    L = ["# R2 scan tables (generated by scan/run_scan.py; do not edit)", "",
         "Gate scalings: IPB98(y,2) with the family H98, and the 2026 fit as published (ITPA26: H 1.0 PT, 0.90 NT "
         "nominal; 0.15 lower adverse). ITPA26dp is the 2026 fit with the family H98 on top (double-penalised), a "
         "sensitivity only. Adverse Q_eng is printed as Q_eng (net MWe, line Greenwald fraction).", ""]
    L += [f"Designs (machine, mode, installed heating) with a point at Q_eng > 1 and P_net > 0, full ledger: "
          f"{len(one_per_key(D))}."]
    for g, why in GATES:
        cnt = {sc: sum(bool(d.get(g)) for d in D if d["key"]["scaling"] == sc) for sc in SCALINGS}
        L += [f"Passing {why}: " + ", ".join(f"{SC_LABEL[sc]} {cnt[sc]}" for sc in SCALINGS) + " records."]
    L += [""]
    for g, why in GATES:
        pairs = both_scalings(D, g)
        L += [f"## Best designs passing {why}, under both gate scalings (ranked by the worse $/kWe)", ""]
        L += (["One pair of rows per machine and mode, at its cheapest installed heating.", "", HDR]
              + [design_row(v[s]) for _, v in per_machine(pairs)[:6] for s in GATE_SCALINGS]) if pairs else ["None."]
        L += [""]
    L += ["## Closest to the gate (ranked by the worse-scaling gate margin: the lower of nominal Q_eng / 3 and "
          "adverse Q_eng re-tuned with the loads held; 1 or more on both scalings meets the Q_eng part of the gate)",
          "", "One pair of rows per machine and mode, at the installed heating with the highest margin.", "", HDR]
    L += [design_row(v[s]) for _, v in per_machine(closest_pairs(D))[:8] for s in GATE_SCALINGS]
    L += ["", f"## Best per family, mode and scaling, passing {GATES[0][1]}", "", HDR]
    for fam in FAMILIES:
        for mode in ("pulsed", "steady"):
            for sc in SCALINGS:
                b = best_of(D, "gate_retuned", family=fam, mode=mode, scaling=sc)
                L.append(design_row(b) if b else f"| {fam} | - | - | - | {sc} | {mode} | none passes |" + " |" * 15)
    L += ["", "## Highest Q_eng reached per family, mode and scaling (any machine within limits, gate or not)", "",
          "| Family | Mode | Scaling | Q_eng nominal max | machine | adverse Q_eng max (no heating cap, loads scale) "
          "| machine |", "|---|---|---|---|---|---|---|"]
    for fam in FAMILIES:
        for mode in ("pulsed", "steady"):
            for sc in SCALINGS:
                ms = [m for m in full["machines"] if m["key"]["family"] == fam and m["key"]["scaling"] == sc
                      and m["machine_ok"]]
                q = [(m["modes"][mode]["Q_eng_max"], m) for m in ms if m["modes"][mode]["Q_eng_max"] is not None]
                qa = [(m["modes"][mode]["adv_Q_eng_max"], m) for m in ms if m["modes"][mode]["adv_Q_eng_max"] is not None]
                s = lambda t: f"R{t[1]['key']['R0']} B{t[1]['key']['B0']} q*{t[1]['key']['q_star']}" if t else "-"
                bq, ba = (max(q, key=lambda t: t[0]) if q else None), (max(qa, key=lambda t: t[0]) if qa else None)
                L.append(f"| {fam} | {mode} | {sc} | {fmt(bq and bq[0], '{:.2f}')} | {s(bq)} | "
                         f"{fmt(ba and ba[0], '{:.2f}')} | {s(ba)} |")
    # side by side: the passes if any, else the closest designs
    base = [v["IPB98"] for _, v in both_scalings(D, "gate_retuned")]
    src = "passing the gate"
    if not base:
        base = [v["IPB98"] for _, v in closest_pairs(D)]
        src = "closest to the gate (none passes)"
    L += ["", f"## Scalings side by side: the best IPB98 designs ({src}) on the same machine under the 2026 fit", "",
          "One row per machine and mode. A dash means no point on that design meets the limits under that scaling. "
          "Adverse is re-tuned, loads held.", "",
          "| Family | R0 | B0 | q* | Mode | Inst. heating | Ip (MA) | T (keV) IPB98 / 2026 | P_fus IPB98 / 2026 | "
          "Q_eng IPB98 / 2026 / 2026 double-penalised | adverse Q_eng IPB98 / 2026 / double-penalised | "
          "$/kWe IPB98 / 2026 |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    idx = one_per_key(D)
    seen = set()
    for d in base:
        if mkey(d["key"])[:5] in seen:
            continue
        seen.add(mkey(d["key"])[:5])
        if len(seen) > 12:
            break
        o, dp = idx.get((mkey(d["key"]), "ITPA26")), idx.get((mkey(d["key"]), "ITPA26dp"))
        k, n = d["key"], d["nom"]
        aq = lambda x: fmt(x and x["adv_retuned"] and x["adv_retuned"]["Q_eng"], "{:.2f}")
        L.append(f"| {k['family']} | {k['R0']} | {k['B0']} | {k['q_star']} | {k['mode']} | {k['P_inst']} | "
                 f"{n['Ip_MA']:.1f} | {n['T_keV']:.1f} / {f2(o and o['nom']['T_keV'], '{:.1f}')} | "
                 f"{n['P_fus']:.0f} / {f2(o and o['nom']['P_fus'], '{:.0f}')} | "
                 f"{n['Q_eng']:.2f} / {f2(o and o['nom']['Q_eng'])} / {f2(dp and dp['nom']['Q_eng'])} | "
                 f"{aq(d)} / {aq(o)} / {aq(dp)} | {d['per_kWe']:,.0f} / {f2(o and o['per_kWe'], '{:,.0f}')} |")
    L += ["", "## GW-class check: the smallest plasma current that reaches 1 GW of fusion inside the plasma limits",
          "", "Plasma limits (Greenwald, beta_N, L-H for PT, not over-ignited), Q_plasma >= 10, coil limits applied; no wall limits.", "",
          "| Family | Scaling | smallest Ip reaching P_fus >= 1000 MW (MA) | machine | its P_fus max (MW) |",
          "|---|---|---|---|---|"]
    for fam in FAMILIES:
        for sc in SCALINGS:
            ms = [m for m in full["machines"] if m["key"]["family"] == fam and m["key"]["scaling"] == sc
                  and m["machine_ok"] and m["P_fus_max"] is not None and m["P_fus_max"] >= 1000]
            if ms:
                m = min(ms, key=lambda m: m["Ip_MA"])
                k = m["key"]
                L.append(f"| {fam} | {sc} | {m['Ip_MA']:.1f} | R{k['R0']} B{k['B0']} q*{k['q_star']} | {m['P_fus_max']:.0f} |")
            else:
                L.append(f"| {fam} | {sc} | none reaches 1 GW | - | - |")
    L += ["", "## Cheapest designs whatever the gate (machine limits and wall limits met), full ledger", "",
          "Ranked by the worse $/kWe of the two gate scalings on the same machine, mode and installed heating "
          "(the cheapest point on each design, passing or not); one pair of rows per machine and mode.", "", HDR]
    L += [design_row(v[s]) for _, v in per_machine(cheapest_pairs(D))[:6] for s in GATE_SCALINGS]
    head, why = headline(D)
    L += ["", "## Headline design: margins", "", f"Picked as: {why}.", ""]
    if head:
        for sc in GATE_SCALINGS:
            d = head[sc]
            L += [f"### {SC_LABEL[sc]}", "", HDR, design_row(d), "", margins_table(d), "",
                  "Cycle-averaged electric loads (MW): " + ", ".join(
                      f"{k} {v:.1f}" for k, v in d["nom"]["breakdown"].items()), ""]
        if job_list is not None:
            k = head[GATE_SCALINGS[0]]["key"]
            L += ["## Headline design: sensitivity", "",
                  f"The same machine, mode and installed heating ({k['family']} R{k['R0']} B{k['B0']} q*{k['q_star']} "
                  f"{k['mode']} {k['P_inst']} MW) re-evaluated with one setting changed; the operating point is "
                  "re-picked under each. The adverse corner keeps plant.r2_corner's 0.40 heating wall-plug and x2 "
                  "cryo throughout. Each cell: Q_eng nominal / adverse Q_eng re-tuned (net MWe) / $/kWe lean / gate.",
                  "", "| Case | " + " | ".join(SC_LABEL[s] for s in GATE_SCALINGS) + " |",
                  "|---|" + "---|" * len(GATE_SCALINGS)]
            for name, r in sensitivity(head, job_list).items():
                L.append(f"| {name} | " + " | ".join(sens_cell(r[s]) if s in r else "-" for s in GATE_SCALINGS)
                         + " |" if "ITPA26dp" not in r else
                         f"| {name} | - | {sens_cell(r['ITPA26dp'])} |")
            L += [""]
    L += ["## The gate with and without the EU-DEMO-scaled site and cooling loads", "",
          "| Ledger | Reading | passing records (both gate scalings) | best both-scalings design | Q_eng nom IPB98 / 2026 | "
          "adverse re-tuned IPB98 / 2026 | strict IPB98 / 2026 | $/kWe IPB98 / 2026 |",
          "|---|---|---|---|---|---|---|---|"]
    for case, r in (("full", full), ("no site loads", nosite)):
        for g, why in GATES:
            pr = both_scalings(r["designs"], g)
            npass = sum(bool(d.get(g)) for d in r["designs"] if d["key"]["scaling"] in GATE_SCALINGS)
            rd = why.split(":")[0]
            if pr:
                v = pr[0][1]
                k = v["IPB98"]["key"]
                aq = lambda x, f: fmt(x[f] and x[f]["Q_eng"], "{:.2f}")
                L.append(f"| {case} | {rd} | {npass} | {k['family']} R{k['R0']} B{k['B0']} q*{k['q_star']} {k['mode']} "
                         f"{k['P_inst']} MW | {v['IPB98']['nom']['Q_eng']:.2f} / {v['ITPA26']['nom']['Q_eng']:.2f} | "
                         f"{aq(v['IPB98'], 'adv_retuned')} / {aq(v['ITPA26'], 'adv_retuned')} | "
                         f"{aq(v['IPB98'], 'adv')} / {aq(v['ITPA26'], 'adv')} | "
                         f"{v['IPB98']['per_kWe']:,.0f} / {v['ITPA26']['per_kWe']:,.0f} |")
            else:
                L.append(f"| {case} | {rd} | {npass} | none | - | - | - | - |")
    if head:
        L += ["", "Headline design with the site and cooling loads set to zero (same operating points, nominal, "
              "adverse re-tuned and adverse at the same n, T, recomputed in the ledger, loads held):", ""]
        for sc in GATE_SCALINGS:
            q = headline_no_site(head[sc])
            d = head[sc]
            L.append(f"- {SC_LABEL[sc]}: without site loads Q_eng {q[0]:.2f} nominal, {fmt(q[2], '{:.2f}')} adverse "
                     f"re-tuned, {fmt(q[1], '{:.2f}')} adverse same n, T; with them {d['nom']['Q_eng']:.2f}, "
                     f"{fmt(d['adv_retuned'] and d['adv_retuned']['Q_eng'], '{:.2f}')} and "
                     f"{fmt(d['adv'] and d['adv']['Q_eng'], '{:.2f}')}.")
    return "\n".join(L) + "\n"


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, tuple):
        return list(o)
    raise TypeError(type(o))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems-only", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--quick", action="store_true")
    o = ap.parse_args()
    w = max(1, min(8, o.workers))
    job_list = jobs(o.quick)
    if not o.systems_only:
        run_popcon(job_list, w)
    missing = [j for j in job_list if not cache_path(j).exists()]
    if missing:
        sys.exit(f"{len(missing)} POPCON runs missing from the cache; run without --systems-only")
    res = run_systems(job_list, w)
    tag = "scan_quick" if o.quick else "scan"
    settings = dict(LIM=LIM, PULSE=PULSE, HEAT_FLOOR=HEAT_FLOOR, GAMMA_CD=GAMMA_CD, P_INST=P_INST,
                    FAMILIES=FAMILIES, VARIANTS=VARIANTS, NU_T=NU_T, R0S=R0S, B0S=B0S, QSTARS=QSTARS,
                    N_GRID=N_GRID, T_GRID=T_GRID, SCALING_RUNS=SCALING_RUNS, GATE_SCALINGS=GATE_SCALINGS,
                    ASM_CASES=ASM_CASES, SCAN_ASM=SCAN_ASM, HELD=HELD, ADV_PFUS=ADV_PFUS, Q_PAR_DIV=Q_PAR_DIV,
                    YEARS=YEARS, BLANKET=BLANKET)
    with gzip.open(RESULTS / f"{tag}.json.gz", "wt") as f:      # ~15 MB as plain JSON
        json.dump(dict(settings=settings, results=res), f, default=_json, allow_nan=True)
    (RESULTS / f"{tag}_tables.md").write_text(tables(res, job_list))
    print(f"wrote results/{tag}.json.gz and results/{tag}_tables.md")


if __name__ == "__main__":
    main()
