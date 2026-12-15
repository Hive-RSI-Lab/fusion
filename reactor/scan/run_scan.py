"""R2 tokamak design scan.

POPCON over (n, T) for a grid of machines (R0, B0, q*), two families (positive and negative
triangularity), two confinement scalings (IPB98(y,2) and the 2026 current-dominated fit) and three
plasma variants (nominal, adverse, hot). Then the plant ledger and cost from reactor/plant.py
(`power_ledger`, `cost`, and the adverse corner of `r2_corner`) on every point, the margins, the R2
gate, and a ranking by overnight cost per net kWe.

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

SCALINGS = {"IPB98": "ITER98y2", "ITPA26": "ITPA26_N3wall"}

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
QSTARS = [3.36, 3.0, 2.6]          # 3.36 = ARC V3A at 12 MA; MANTA at 10 MA is 3.33
N_GRID = (0.15, 1.0, 25)           # volume-average density as a fraction of the Greenwald density
T_GRID = (4.0, 30.0, 27)           # volume-average electron temperature, keV

# ----------------------------------------------------------------------------- limits and rules

LIM = dict(
    f_GW_line=1.0,      # Greenwald fraction on the line-average density (n_GW is defined on it); ARC V3A
                        # runs at 1.00 by this measure in this model (0.87 on the volume average)
    B_peak=23.0,        # T on the TF winding: ARC V0's design peak
    J_ratio=0.70,       # winding-pack current density / REBCO Je(B_peak, 20 K)
    q_par=40.0,         # GW/m^2 upstream parallel heat flux at the Eich lambda_q
    NWL=2.5,            # MW/m^2 average neutron wall load
    coil_life=10.0,     # full-power years to the REBCO fluence limit
    t_flat_min=300.0,   # s, pulsed flat-top
    Q_eng_nom=3.0,
    Q_eng_adv=1.0,
)
PULSE = dict(t_dwell=60.0, ramp_MA_s=0.5, t_flat_cap=7200.0)
PHI_CS_ARC3, R0_ARC3 = 215.0, 4.62     # ARC V3A CS flux, Wb; scaled with R0^2 (same CS field and build)
GW_Q = 10.0                            # GW-class check: Q_plasma >= 10
HEAT_FLOOR = 1 / 50                    # pulsed: absorbed heating >= P_fus/50 (ARC V3A runs ~23 MW at 1133 MW)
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
            for sname, scaling in SCALINGS.items():
                for vname, v in VARIANTS.items():
                    nu_ne, nu_ni, nu_T = variant_peaking(fam, vname)
                    family = dict(base, nu_ne=nu_ne, nu_ni=nu_ni)
                    variant = dict(H=round(fam["H"] + v["dH"], 4), nu_T=nu_T, extra_O=v["extra_O"])
                    key = dict(family=fname, R0=R0, B0=B0, q_star=qs, scaling=sname, variant=vname)
                    out.append((key, machine, family, variant, scaling, grid))
    return out


def cache_path(job):
    key, machine, family, variant, scaling, grid = job
    h = hashlib.sha1(json.dumps([machine, family, variant, scaling, grid], sort_keys=True).encode()).hexdigest()[:10]
    k = key
    return CACHE / f"{k['family']}_R{k['R0']}_B{k['B0']}_q{k['q_star']}_{k['scaling']}_{k['variant']}_{h}.npz"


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
    todo = [j for j in job_list if not cache_path(j).exists()]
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
    tf0 = plant.tf_coil(ARC0["R0"], ARC0["a"], ARC0["kappa"], ARC0["B0"], ca.d_in, ca.d_out)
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


def evaluate_machine(args):
    """All designs (mode x installed heating) on one machine under one scaling and one ledger case."""
    key, paths, asm_case = args
    fam = FAMILIES[key["family"]]
    asm, ca = replace(plant.Assumptions(), **ASM_CASES[asm_case]), plant.CostAssumptions()
    runs = {}
    for v, p in paths.items():
        with np.load(p) as z:
            runs[v] = {k: np.asarray(z[k], dtype=float) for k in z.files}
    nom, adv, hot = runs["nom"], runs["adv"], runs["hot"]
    R0, B0 = key["R0"], key["B0"]
    a = fam["eps"] * R0
    kappa = float(np.nanmedian(nom["separatrix_elongation"]))
    geo = (R0, a, kappa, B0)
    tf = tf_margins(R0, a, kappa, B0, ca)
    machine_ok = tf["B_peak"] <= LIM["B_peak"] and tf["J_ratio"] <= LIM["J_ratio"]
    nwl0 = nwl_arc0()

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
            # The adverse corner is taken at the same (n, T): the machine is run at its operating point and the
            # plasma turns out worse there. The engineering side is plant.r2_corner's (cryo from this point,
            # rounded up to 0.1 MW).
            same = None
            if a_ok[i]:
                op2 = make_op(i, adv, geo, mode, aP_heat, aP_CD, at_flat)
                same = (op2, plant.power_ledger(op2, adverse_asm(asm, math.ceil(led["P_cryo"] * 10) / 10)))
            pts.append((i, op, led, c0, (c1 - c0) / 100.0, same))     # overnight is linear in installed heating
        adv_pts = [(i, make_op(i, adv, geo, mode, aP_heat, aP_CD, at_flat)) for i in zip(*np.nonzero(a_ok))]
        if adv_pts and cand:
            # best adverse Q_eng with no heating cap, at the nominal cryo of the first candidate (diagnostic)
            op0 = make_op(cand[0], nom, geo, mode, P_heat, P_CD, t_flat)
            asm2 = adverse_asm(asm, plant.power_ledger(op0, asm)["P_cryo"])
            ms["adv_Q_eng_max"] = max(plant.power_ledger(op2, asm2)["Q_eng"] for _, op2 in adv_pts)
        adv_cache, rt_cache = {}, {}

        def adverse_retuned(P_inst, P_cryo_nom):
            # The second reading of the gate: the adverse plasma re-tuned to its best (n, T), valid there and
            # inside the same wall limits, with its heating inside the installed heating.
            c = math.ceil(P_cryo_nom * 10) / 10
            if c not in adv_cache:
                asm2 = adverse_asm(asm, c)
                adv_cache[c] = [(i, plant.power_ledger(op2, asm2), op2) for i, op2 in adv_pts]
            k = (P_inst, c)
            if k not in rt_cache:
                fit = [t for t in adv_cache[c] if t[2].P_heat <= P_inst]
                rt_cache[k] = max(fit, key=lambda t: t[1]["Q_eng"]) if fit else None
            return rt_cache[k]

        for P_inst in P_INST:
            best = best_pass = best_rt = None
            for p in pts:
                i, op, led, c0, s, same = p
                if op.P_heat > P_inst:
                    continue
                pk = (c0 + s * (P_inst - op.P_heat)) / led["P_net"] * 1e3
                if best is None or pk < best[0]:
                    best = (pk, p)
                if passes(machine_ok, led, same, P_inst) and (best_pass is None or pk < best_pass[0]):
                    best_pass = (pk, p)
                if (best_rt is None or pk < best_rt[0]) and passes_retuned(
                        machine_ok, led, adverse_retuned(P_inst, led["P_cryo"]) if led["Q_eng"] >= LIM["Q_eng_nom"]
                        else None):
                    best_rt = (pk, p)
            if best is None:
                continue
            # the cheapest point that passes the gate, the cheapest that passes it with the adverse plasma
            # re-tuned, and the cheapest point whatever the gate, each once
            chosen = []
            for c in (best_pass, best_rt, best):
                if c is not None and all(c[1] is not o[1] for o in chosen):
                    chosen.append(c)
            for pk, (i, op, led, c0, s, same) in chosen:
                rt = adverse_retuned(P_inst, led["P_cryo"])
                r2c = None
                if same is not None:
                    r2c = plant.r2_corner(op, asm, P_fus_adverse=same[0].P_fus,
                                          P_heat_adverse=same[0].P_heat)[1]["Q_eng"]
                exact = plant.cost(replace(op, P_heat=float(P_inst)), led, ca)
                d = dict(
                    key=dict(key, mode=mode, P_inst=P_inst), asm_case=asm_case, machine_ok=bool(machine_ok), tf=tf,
                    per_kWe=exact["per_kWe_net"], per_kWe_linear=pk, overnight=exact["overnight"], COE=exact["COE"],
                    TF_struct_t=exact["tf"]["M_struct_t"],
                    op=asdict(op),
                    nom=point_record(nom, hot, i, op, led, mode, P_CD, walls_rec, fam),
                    adv=(None if same is None else adv_record(adv, (i, same[1], same[0]), mode, aP_CD, walls_rec, fam)),
                    adv_retuned=(None if rt is None else adv_record(adv, rt, mode, aP_CD, walls_rec, fam)),
                    adv_r2_corner_Q_eng=r2c,
                )
                d["gate"] = gate(d)
                d["gate_retuned"] = gate_retuned(d)
                assert d["gate"] == passes(machine_ok, led, same, P_inst)
                assert d["gate_retuned"] == passes_retuned(machine_ok, led, rt)
                designs.append(d)
    return summary, designs


def point_record(d, hot, i, op, led, mode, P_CD, w, fam):
    g = lambda k: float(d[k][i])
    q_par = g("q_parallel")
    q_narrow = 10 * q_par
    return dict(
        n19=g("average_electron_density"), T_keV=g("average_electron_temp"), Ip_MA=g("plasma_current") / 1e6,
        P_fus=op.P_fus, P_heat=op.P_heat, heating=op.heating, P_CD=float(P_CD[i]) if mode == "steady" else None,
        P_ohmic=g("P_ohmic"), f_BS=g("bootstrap_fraction"), f_GW=g("greenwald_fraction"),
        f_GW_line=g("greenwald_fraction") * line_ratio(fam),
        beta_N=g("normalized_beta"), P_SOL=g("power_crossing_separatrix"), P_SOL_over_P_LH=g("ratio_of_P_SOL_to_P_LH"),
        P_rad=g("P_radiation"), Z_eff=g("z_effective"), tau_E=g("energy_confinement_time"),
        W_MJ=g("plasma_stored_energy"), PB_over_R=g("PB_over_R"),
        lambda_q_mm=g("lambda_q"), q_par=q_par, q_par_narrow=q_narrow,
        # extra dissipation needed at lambda_q/10 to bring q_par back to the 40 GW/m^2 ARC V3A runs at
        f_diss_extra_narrow=max(0.0, 1 - LIM["q_par"] / q_narrow) if q_narrow > 0 else 0.0,
        NWL=float(w["nwl"][i]), coil_life_FPY=float(w["life"][i]), cold_load_kW=led["Q_cold_kW"],
        coil_nuclear_kW=plant.Assumptions().f_coil_nuc * led["P_n"] * 1e3,
        hot=dict(P_fus=float(hot["P_fusion"][i]), NWL=float(w["h_nwl"][i]), coil_life_FPY=float(w["h_life"][i]),
                 q_par=float(hot["q_parallel"][i]), beta_N=float(hot["normalized_beta"][i]),
                 f_GW_line=float(hot["greenwald_fraction"][i]) * line_ratio(fam, "hot")),
        t_flat=op.t_flat, t_cycle=led["t_cycle"], duty=led["duty"], V_loop=g("loop_voltage"),
        Q_plasma=led["Q_plasma"], Q_eng=led["Q_eng"], P_net=led["P_net"], P_gross=led["P_gross"],
        P_recirc=led["P_recirc"], P_cryo=led["P_cryo"], breakdown=led["breakdown"],
    )


def adv_record(d, ab, mode, P_CD, w, fam):
    i, led, op = ab
    g = lambda k: float(d[k][i])
    return dict(op=asdict(op), n19=g("average_electron_density"), T_keV=g("average_electron_temp"), P_fus=op.P_fus,
                P_heat=op.P_heat, P_CD=float(P_CD[i]) if mode == "steady" else None, f_GW=g("greenwald_fraction"),
                f_GW_line=g("greenwald_fraction") * line_ratio(fam, "adv"),
                beta_N=g("normalized_beta"), Z_eff=g("z_effective"), t_flat=op.t_flat, Q_plasma=led["Q_plasma"],
                Q_eng=led["Q_eng"], P_net=led["P_net"], P_cryo=led["P_cryo"],
                NWL=float(w["a_nwl"][i]), coil_life_FPY=float(w["a_life"][i]), q_par=g("q_parallel"))


def passes(machine_ok, led, same, P_inst):
    return bool(machine_ok and led["Q_eng"] >= LIM["Q_eng_nom"] and same is not None
                and same[0].P_heat <= P_inst and same[1]["Q_eng"] > LIM["Q_eng_adv"])


def passes_retuned(machine_ok, led, rt):
    return bool(machine_ok and led["Q_eng"] >= LIM["Q_eng_nom"] and rt is not None
                and rt[1]["Q_eng"] > LIM["Q_eng_adv"])


def gate_retuned(des):
    """The gate's second reading: the adverse plasma moves to its best (n, T) inside the installed heating
    and the same wall limits (adv_retuned), rather than staying at the nominal (n, T)."""
    a = des["adv_retuned"]
    return bool(des["machine_ok"] and des["nom"]["Q_eng"] >= LIM["Q_eng_nom"] and a is not None
                and a["P_heat"] <= des["key"]["P_inst"] and a["Q_eng"] > LIM["Q_eng_adv"])


def gate(des):
    """R2 gate: coil limits, nominal Q_eng >= 3, and Q_eng > 1 at the adverse corner taken at the same (n, T),
    with the adverse heating inside the installed heating (wall limits are applied before a point is kept)."""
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


GATES = (("gate", "strict: adverse at the same n, T"),
         ("gate_retuned", "re-tuned: adverse at its best n, T inside the installed heating"))


def best_of(designs, g="gate", **filt):
    ds = [d for d in designs if d.get(g) and all(d["key"].get(f) == v for f, v in filt.items())]
    return min(ds, key=lambda d: d["per_kWe"]) if ds else None


def one_per_key(designs, g="gate", prefer_gate=True):
    """A key can carry up to three records (cheapest strict pass, cheapest re-tuned pass, cheapest overall):
    keep the one passing gate g if there is one, else the cheaper."""
    by = {}
    for d in designs:
        k = (mkey(d["key"]), d["key"]["scaling"])
        o = by.get(k)
        if o is None or ((bool(d.get(g)) and prefer_gate), -d["per_kWe"]) > (
                (bool(o.get(g)) and prefer_gate), -o["per_kWe"]):
            by[k] = d
    return by


def both_scalings(designs, g="gate"):
    """Designs that pass gate g under both scalings, ranked by the worse of the two costs."""
    by = {}
    for d in designs:
        if d.get(g):
            o = by.setdefault(mkey(d["key"]), {}).get(d["key"]["scaling"])
            if o is None or d["per_kWe"] < o["per_kWe"]:
                by[mkey(d["key"])][d["key"]["scaling"]] = d
    pairs = [(max(v["IPB98"]["per_kWe"], v["ITPA26"]["per_kWe"]), v) for v in by.values() if len(v) == 2]
    pairs.sort(key=lambda x: x[0])
    return pairs


def cheapest_pairs(designs):
    """The cheapest point on each design within machine limits, passing or not, paired across the scalings."""
    by = {}
    for (mk, sc), d in one_per_key([d for d in designs if d["machine_ok"]], prefer_gate=False).items():
        by.setdefault(mk, {})[sc] = d
    v = [v for v in by.values() if len(v) == 2]
    return sorted([(max(x["IPB98"]["per_kWe"], x["ITPA26"]["per_kWe"]), x) for x in v], key=lambda t: t[0])


def per_machine(pairs):
    """Keep the first (cheapest) pair on each machine and mode: one row per machine, at its best installed heating."""
    seen, out = set(), []
    for c, v in pairs:
        k = mkey(v["IPB98"]["key"])[:5]
        if k not in seen:
            seen.add(k)
            out.append((c, v))
    return out


def headline(designs):
    """The headline design and which reading picked it: strict gate, else re-tuned gate, else cheapest."""
    for g, why in (("gate", "passes the strict gate under both scalings"),
                   ("gate_retuned", "passes the re-tuned gate under both scalings (nothing passes the strict one)")):
        pr = both_scalings(designs, g)
        if pr:
            return pr[0][1], why
    pr = cheapest_pairs(designs)
    return (pr[0][1], "cheapest design within limits (no design passes either reading)") if pr else (None, "none")


def fmt(x, f="{:.3g}"):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "-"
    return f.format(x)


def design_row(d):
    k, n, a = d["key"], d["nom"], d["adv"]
    return ("| {fam} | {R0} | {B0} | {qs} | {sc} | {mode} | {Pi} | {Ip:.1f} | {n19:.1f} | {T:.1f} | {Pf:.0f} | {Ph:.0f} | "
            "{Qe:.2f} | {Qa} | {Qr} | {Pn:.0f} | {pk:,.0f} | {coe:.0f} | {g} |").format(g=gate_label(d),
        fam=k["family"], R0=k["R0"], B0=k["B0"], qs=k["q_star"], sc=k["scaling"], mode=k["mode"], Pi=k["P_inst"],
        Ip=n["Ip_MA"], n19=n["n19"], T=n["T_keV"], Pf=n["P_fus"], Ph=n["P_heat"], Qe=n["Q_eng"],
        Qa=fmt(a and a["Q_eng"], "{:.2f}"), Qr=fmt(d["adv_retuned"] and d["adv_retuned"]["Q_eng"], "{:.2f}"),
        Pn=n["P_net"], pk=d["per_kWe"], coe=d["COE"])


def gate_label(d):
    return "pass" if d["gate"] else ("re-tuned only" if d.get("gate_retuned") else "fail")


HDR = ("| Family | R0 (m) | B0 (T) | q* | Scaling | Mode | Installed heating (MW) | Ip (MA) | n (1e19) | T (keV) | "
       "P_fus (MW) | P_heat (MW) | Q_eng nom | Q_eng adverse, same n, T | Q_eng adverse, re-tuned | P_net (MWe) | "
       "$/kWe net | COE ($/MWh) | Gate |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def margins_table(d):
    n, tf, a = d["nom"], d["tf"], d["adv"]
    fam = FAMILIES[d["key"]["family"]]
    steady = n["P_CD"] is not None
    rows = [
        ("Greenwald fraction, line average", n["f_GW_line"], f"<= {LIM['f_GW_line']}",
         n["f_GW_line"] <= LIM["f_GW_line"]),
        ("Greenwald fraction, volume average", n["f_GW"], "reported", None),
        ("Greenwald fraction, line average, peaking +0.4", n["hot"]["f_GW_line"], "reported", None),
        ("beta_N", n["beta_N"], f"<= {fam['beta_N_max']}", n["beta_N"] <= fam["beta_N_max"]),
        ("H98 used (model)", fam["H"], "<= 0.89", fam["H"] <= 0.89),
        ("P_SOL / P_LH", n["P_SOL_over_P_LH"], ">= 1 (PT only)" if fam["needs_LH"] else "not required (NT)",
         (n["P_SOL_over_P_LH"] >= 1) if fam["needs_LH"] else None),
        ("P_SOL / R (MW/m)", n["P_SOL"] / d["key"]["R0"], "reported", None),
        ("lambda_q, Eich (mm)", n["lambda_q_mm"], "reported", None),
        ("q_par at Eich lambda_q (GW/m^2)", n["q_par"], f"<= {LIM['q_par']}", n["q_par"] <= LIM["q_par"]),
        ("q_par at lambda_q / 10 (GW/m^2)", n["q_par_narrow"], "reported", None),
        ("extra dissipation to bring lambda_q / 10 back to the q_par limit", n["f_diss_extra_narrow"], "reported",
         None),
        ("q_par at Eich lambda_q, peaking +0.4 (GW/m^2)", n["hot"]["q_par"], f"<= {LIM['q_par']}",
         n["hot"]["q_par"] <= LIM["q_par"]),
        ("neutron wall load (MW/m^2)", n["NWL"], f"<= {LIM['NWL']}", n["NWL"] <= LIM["NWL"]),
        ("neutron wall load, peaking +0.4 (MW/m^2)", n["hot"]["NWL"], f"<= {LIM['NWL']}", n["hot"]["NWL"] <= LIM["NWL"]),
        ("coil lifetime (FPY)", n["coil_life_FPY"], f">= {LIM['coil_life']}", n["coil_life_FPY"] >= LIM["coil_life"]),
        ("coil lifetime, peaking +0.4 (FPY)", n["hot"]["coil_life_FPY"], f">= {LIM['coil_life']}",
         n["hot"]["coil_life_FPY"] >= LIM["coil_life"]),
        ("coil nuclear heating (kW at 20 K)", n["coil_nuclear_kW"], "in the cryo load", None),
        ("total 20 K load, peak (kW)", n["cold_load_kW"], "in the cryo load", None),
        ("TF peak field (T)", tf["B_peak"], f"<= {LIM['B_peak']}", tf["B_peak"] <= LIM["B_peak"]),
        ("winding-pack J / REBCO Je", tf["J_ratio"], f"<= {LIM['J_ratio']}", tf["J_ratio"] <= LIM["J_ratio"]),
        ("winding-pack J (A/mm^2)", tf["J_wp"], "reported", None),
        ("HTS strain (%) [A]", tf["strain"], f"< {tf['strain_limit']} irreversible (assumed, not computed)", None),
        ("flat-top (s)", n["t_flat"], f">= {LIM['t_flat_min']}" if not steady else "steady state",
         None if steady else n["t_flat"] >= LIM["t_flat_min"]),
        ("current drive / absorbed heating (MW)", f"{fmt(n['P_CD'])} / {n['P_heat']:.1f}",
         "P_CD <= P_heat" if steady else f"P_heat >= P_fus/{1 / HEAT_FLOOR:.0f}",
         (n["P_CD"] <= n["P_heat"]) if steady else (n["P_heat"] >= HEAT_FLOOR * n["P_fus"])),
        ("Q_eng nominal, cycle average", n["Q_eng"], f">= {LIM['Q_eng_nom']}", n["Q_eng"] >= LIM["Q_eng_nom"]),
        ("Q_eng adverse corner at the same n, T, cycle average", a and a["Q_eng"], f"> {LIM['Q_eng_adv']}",
         a is not None and a["Q_eng"] > LIM["Q_eng_adv"]),
        ("adverse heating / installed (MW)", f"{fmt(a and a['P_heat'])} / {d['key']['P_inst']}", "fits",
         a is not None and a["P_heat"] <= d["key"]["P_inst"]),
        ("adverse Greenwald line / NWL / coil life", f"{fmt(a and a['f_GW_line'])} / {fmt(a and a['NWL'])} / "
         f"{fmt(a and a['coil_life_FPY'])}", "same limits", None if a is None else bool(
             a["f_GW_line"] <= LIM["f_GW_line"] and a["NWL"] <= LIM["NWL"] and a["coil_life_FPY"] >= LIM["coil_life"])),
        ("Q_eng adverse, n and T re-tuned inside the installed heating (second reading)",
         d["adv_retuned"] and d["adv_retuned"]["Q_eng"], f"> {LIM['Q_eng_adv']}",
         d["adv_retuned"] is not None and d["adv_retuned"]["Q_eng"] > LIM["Q_eng_adv"]),
        ("re-tuned adverse n (1e19) / T (keV) / P_heat (MW)", "-" if d["adv_retuned"] is None else
         f"{d['adv_retuned']['n19']:.1f} / {d['adv_retuned']['T_keV']:.1f} / {d['adv_retuned']['P_heat']:.1f}",
         "reported", None),
        ("Q_eng adverse via plant.r2_corner (nominal pulse)", d["adv_r2_corner_Q_eng"], "cross-check", None),
    ]
    out = ["| Margin | Value | Limit | Pass |", "|---|---|---|---|"]
    for name, v, lim, ok in rows:
        vs = v if isinstance(v, str) else fmt(v)
        out.append(f"| {name} | {vs} | {lim} | {'-' if ok is None else ('yes' if ok else 'NO')} |")
    return "\n".join(out)


def headline_no_site(d):
    """Q_eng of a design's own nominal and adverse points with P_site_ref = f_site = 0."""
    asm = replace(plant.Assumptions(), **ASM_CASES["no_site"])
    led = plant.power_ledger(plant.OperatingPoint(**d["op"]), asm)
    asm2 = adverse_asm(asm, math.ceil(led["P_cryo"] * 10) / 10)
    q = [plant.power_ledger(plant.OperatingPoint(**d[k]["op"]), asm2)["Q_eng"] if d[k] is not None else None
         for k in ("adv", "adv_retuned")]
    return led["Q_eng"], q[0], q[1]


def tables(res):
    full, nosite = res["full"], res["no_site"]
    D = full["designs"]
    f2 = lambda x, f="{:.2f}": fmt(x, f)
    L = ["# R2 scan tables (generated by scan/run_scan.py; do not edit)", ""]
    L += [f"Designs (machine, mode, installed heating) with a point at Q_eng > 1 and P_net > 0, full ledger: "
          f"{len(one_per_key(D))}."]
    for g, why in GATES:
        L += [f"Passing the gate, {why}: {sum(bool(d.get(g)) for d in D)} records "
              f"(IPB98 {sum(bool(d.get(g)) for d in D if d['key']['scaling'] == 'IPB98')}, "
              f"2026 fit {sum(bool(d.get(g)) for d in D if d['key']['scaling'] == 'ITPA26')})."]
    L += [""]
    for g, why in GATES:
        pairs = both_scalings(D, g)
        L += [f"## Best designs passing the gate under both scalings, {why} (ranked by the worse $/kWe)", ""]
        L += (["One pair of rows per machine and mode, at its cheapest installed heating.", "", HDR]
              + [design_row(v[s]) for _, v in per_machine(pairs)[:6] for s in ("IPB98", "ITPA26")]) if pairs else ["None."]
        L += ["", f"## Best per family, mode and scaling, {why}", "", HDR]
        for fam in FAMILIES:
            for mode in ("pulsed", "steady"):
                for sc in SCALINGS:
                    b = best_of(D, g, family=fam, mode=mode, scaling=sc)
                    L.append(design_row(b) if b else f"| {fam} | - | - | - | {sc} | {mode} | none passes |" + " |" * 12)
        L += [""]
    L += ["## Highest Q_eng reached per family, mode and scaling (any machine within limits, gate or not)", "",
          "| Family | Mode | Scaling | Q_eng nominal max | machine | adverse Q_eng max (no heating cap) | machine |",
          "|---|---|---|---|---|---|---|"]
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
    # side by side: the strict passes if any, else the re-tuned passes, else the cheapest designs
    base = [d for d in D if d["gate"] and d["key"]["scaling"] == "IPB98"]
    g_side, src = "gate", "passing the strict gate"
    if not base:
        base = [d for d in D if d.get("gate_retuned") and d["key"]["scaling"] == "IPB98"]
        g_side, src = "gate_retuned", "passing the re-tuned gate (none passes the strict one)"
    if not base:
        base = [v["IPB98"] for _, v in cheapest_pairs(D)]
        g_side, src = None, "cheapest within limits (none passes either reading)"
    L += ["", f"## Scalings side by side: the best IPB98 designs ({src}) on the same machine under the 2026 fit", "",
          "One row per machine and mode, at its cheapest installed heating. A dash under the 2026 fit means no point "
          "on that design meets the limits under that scaling.", "",
          "| Family | R0 | B0 | q* | Mode | Inst. heating | Ip (MA) | T (keV) IPB98 / 2026 | P_fus IPB98 / 2026 | "
          "Q_eng IPB98 / 2026 | adverse same n, T IPB98 / 2026 | adverse re-tuned IPB98 / 2026 | $/kWe IPB98 / 2026 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    idx = one_per_key(D, g_side or "gate", prefer_gate=g_side is not None)
    seen = set()
    for d in sorted(base, key=lambda d: d["per_kWe"]):
        if mkey(d["key"])[:5] in seen:
            continue
        seen.add(mkey(d["key"])[:5])
        if len(seen) > 12:
            break
        o = idx.get((mkey(d["key"]), "ITPA26"))
        k, n = d["key"], d["nom"]
        aq = lambda x, f: fmt(x and x[f] and x[f]["Q_eng"], "{:.2f}")
        L.append(f"| {k['family']} | {k['R0']} | {k['B0']} | {k['q_star']} | {k['mode']} | {k['P_inst']} | "
                 f"{n['Ip_MA']:.1f} | {n['T_keV']:.1f} / {f2(o and o['nom']['T_keV'], '{:.1f}')} | "
                 f"{n['P_fus']:.0f} / {f2(o and o['nom']['P_fus'], '{:.0f}')} | "
                 f"{n['Q_eng']:.2f} / {f2(o and o['nom']['Q_eng'])} | {aq(d, 'adv')} / {aq(o, 'adv')} | "
                 f"{aq(d, 'adv_retuned')} / {aq(o, 'adv_retuned')} | {d['per_kWe']:,.0f} / "
                 f"{f2(o and o['per_kWe'], '{:,.0f}')} |")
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
          "Ranked by the worse $/kWe of the two scalings on the same machine, mode and installed heating "
          "(the cheapest point on each design, passing or not); one pair of rows per machine and mode.", "", HDR]
    L += [design_row(v[s]) for _, v in per_machine(cheapest_pairs(D))[:6] for s in ("IPB98", "ITPA26")]
    head, why = headline(D)
    L += ["", "## Headline design: margins", "", f"Picked as: {why}.", ""]
    if head:
        for sc in SCALINGS:
            d = head[sc]
            L += [f"### {sc}", "", HDR, design_row(d), "", margins_table(d), "",
                  "Cycle-averaged electric loads (MW): " + ", ".join(
                      f"{k} {v:.1f}" for k, v in d["nom"]["breakdown"].items()), ""]
    L += ["## The gate with and without the EU-DEMO-scaled site and cooling loads", "",
          "| Ledger | Reading | passing records | best both-scalings design | Q_eng nom IPB98 / 2026 | "
          "adverse same n, T IPB98 / 2026 | adverse re-tuned IPB98 / 2026 | $/kWe IPB98 / 2026 |",
          "|---|---|---|---|---|---|---|---|"]
    for case, r in (("full", full), ("no site loads", nosite)):
        for g, why in GATES:
            pr = both_scalings(r["designs"], g)
            npass = sum(bool(d.get(g)) for d in r["designs"])
            rd = why.split(":")[0]
            if pr:
                v = pr[0][1]
                k = v["IPB98"]["key"]
                aq = lambda x, f: fmt(x[f] and x[f]["Q_eng"], "{:.2f}")
                L.append(f"| {case} | {rd} | {npass} | {k['family']} R{k['R0']} B{k['B0']} q*{k['q_star']} {k['mode']} "
                         f"{k['P_inst']} MW | {v['IPB98']['nom']['Q_eng']:.2f} / {v['ITPA26']['nom']['Q_eng']:.2f} | "
                         f"{aq(v['IPB98'], 'adv')} / {aq(v['ITPA26'], 'adv')} | "
                         f"{aq(v['IPB98'], 'adv_retuned')} / {aq(v['ITPA26'], 'adv_retuned')} | "
                         f"{v['IPB98']['per_kWe']:,.0f} / {v['ITPA26']['per_kWe']:,.0f} |")
            else:
                L.append(f"| {case} | {rd} | {npass} | none | - | - | - | - |")
    if head:
        L += ["", "Headline design with the site and cooling loads set to zero (same operating points, nominal, "
              "adverse at the same n, T and adverse re-tuned, recomputed in the ledger):", ""]
        for sc in SCALINGS:
            q = headline_no_site(head[sc])
            d = head[sc]
            L.append(f"- {sc}: without site loads Q_eng {q[0]:.2f} nominal, {fmt(q[1], '{:.2f}')} adverse same n, T, "
                     f"{fmt(q[2], '{:.2f}')} adverse re-tuned; with them {d['nom']['Q_eng']:.2f}, "
                     f"{fmt(d['adv'] and d['adv']['Q_eng'], '{:.2f}')} and "
                     f"{fmt(d['adv_retuned'] and d['adv_retuned']['Q_eng'], '{:.2f}')}.")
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
                    N_GRID=N_GRID, T_GRID=T_GRID, SCALINGS=SCALINGS, ASM_CASES=ASM_CASES)
    with gzip.open(RESULTS / f"{tag}.json.gz", "wt") as f:      # ~15 MB as plain JSON
        json.dump(dict(settings=settings, results=res), f, default=_json, allow_nan=True)
    (RESULTS / f"{tag}_tables.md").write_text(tables(res))
    print(f"wrote results/{tag}.json.gz and results/{tag}_tables.md")


if __name__ == "__main__":
    main()
