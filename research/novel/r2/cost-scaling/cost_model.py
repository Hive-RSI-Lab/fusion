#!/usr/bin/env python3
"""Component-level capital cost and minimum-unit model for the round-1 survivors (r2 cost-scaling).

Run with ./run.sh (uses the costingfe venv). Writes results/*.json and results/*.csv.

Building blocks
  * reactor/plant.py (imported, never edited): tokamak energy ledger and fusion-island costs,
    the ARC radial build and Table 11 masses, material prices, the site-load scaling.
  * 1costingfe (pinned commit, see README): buildings CAS21, balance of plant CAS23-26,
    CAS10 and CAS30-50 rules, CAS22 plant-level rules (heat transfer, cryoplant, radwaste,
    fuel handling, I&C, remote handling, installation share).
  * This file [N]: per-concept cores (drivers, coils, chambers), a common load model, the
    minimum-unit solver and the sensitivity scans.

Units: MW, MJ, m, M$ (2024-25 US$; plant.py prices are 2024$, costingfe 2025$, mixed at <3 %).
Q_eng = P_gross / P_recirc (cycle average), as in plant.py.
"""
from __future__ import annotations

import csv
import dataclasses
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
RES = HERE / "results"
sys.path.insert(0, str(REPO / "reactor"))

import plant  # noqa: E402
from costingfe import ConfinementConcept, CostModel  # noqa: E402
from costingfe.defaults import load_costing_constants  # noqa: E402
from costingfe.layers import costs as C  # noqa: E402
from costingfe.types import CoilMaterial, Fuel  # noqa: E402

CC = load_costing_constants()

# ----------------------------------------------------------------------------- sources
# key: (what, url, date of the source, tag of the numbers taken from it)
SOURCES = {
    "SUPCON25": ("Compact-fusion REBCO demand and price study, Superconductivity (2025) doi 10.1016/j.supcon.2025.100188, "
                 "as reported: street $15-30/m, target $50/kA.m short term, $10-20/kA.m longer term [X]; the conversion of the "
                 "street $/m to $35-70/kA.m at 20 K / 20 T is this track's own [N]", "https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html",
                 "2025-10-09", "X (price quotes), N (kA.m conversion)"),
    "COSTINGFE": ("1costingfe open costing framework, commit 44434d9 (constants, CAS rules, docs/account_justification)",
                  "https://github.com/1cfe/1costingfe", "2025-26", "X"),
    "ARC1": ("Sorbom et al., ARC: a compact high-field fusion nuclear plant, FED 100 (2015)",
             "https://arxiv.org/abs/1409.3540", "2015 (2014$)", "X"),
    "PLANT": ("reactor/plant.py (repo), ARC reference cases and lean material prices", "reactor/plant.py", "2026", "X"),
    "CFS_VA": ("Virginia Business: CFS ARC at Chesterfield, ~400 MW; Garrett Hart, Chesterfield County economic development "
               "director: 'nearly $3 billion', 'in excess of $2.5 billion'", "https://virginiabusiness.com/nations-commercial-fusion-power-plant-planned-for-chesterfield/",
               "2024-12-17", "X"),
    "WOODRUFF26": ("S. Woodruff (single author), 1costingfe paper, Section 8 generic worked example (not ARC-class): P_f 1290 MW, "
                   "P_E,net 636.75 MW, total capital cost $2,173M; no cost year stated",
                   "https://arxiv.org/abs/2601.21724", "2026-01", "X"),
    "ARPAE17": ("ARPA-E/Bechtel 2017 costing of 150 MWe fusion designs: they 'might scale to $2-6 per Watt at a 1 GWe scale' "
                "(a conditional extrapolation, exponent ~0.55)",
                "https://aries.pppl.gov/FPA/ARC17/fpn17-28.shtml", "2017", "X"),
    "AMPS25": ("Pacific Fusion AMPS, arXiv 2504.10680: 80 MJ stored, slightly over $6/J (~$500M); 1-D yield 380 MJ (Al liner); "
               "capacitor life ~1e5 shots, ~1e9 if voltage cut 3x; +-100 kV bricks",
               "https://arxiv.org/html/2504.10680", "2025-04", "X"),
    "CAPTIER": ("Capacitor $/J tiers lab 20-50, FOAK 5-15, NOAK 1.5-4 (1costingfe CAS220107 justification)",
                "https://github.com/1cfe/1costingfe", "2025-26", "X"),
    "DPSSL": ("Diode-pumped solid-state laser $210-700/J (Haefner 2022 via 1costingfe laser justification)",
              "https://github.com/1cfe/1costingfe", "2022", "X"),
    "KRF": ("Xcimer 'targets laser costs under $100 per joule' for its e-beam pumped gas (excimer) laser; the article does "
            "not say KrF explicitly (ANS Nuclear News); 1costingfe KrF ~$40/J",
            "https://www.ans.org/news/article-8111/", "2026-06-10", "X"),
    "HVDC": ("HVDC converter stations $167-178/kW (MISO MTEP24 via 1costingfe)", "https://github.com/1cfe/1costingfe",
             "2024", "X"),
    "DCLINE": ("largest operating DC line +-1100 kV (Changji-Guquan), as cited with URL in the r1 small-scale critique",
               "research/novel/r1/small-scale.critique.md", "2026", "M"),
    "RECENT": ("r2 recent-results track, Stellaris-scale 0-D rows (results/astra_b.json stellaris_scale): P_fus 2385 MW, "
               "P_heat 618 MW at f_ren 0.8; 2338 / 194.3 MW at f_ren 1.0; gross 0.42 (P_f + P_h), eta_h 0.6",
               "research/novel/r2/recent-results/README.md", "2026", "N"),
    "HOTION": ("r2 hot-ion-dhe3 track (results/dhe3_summary.json by_H_max): electron-cooled case killed (<=0.57); "
               "strict Te = Ti: P_fus 614.9 MW, P_CD 103.4 MW at H 2.0 (Q_eng 1.20), 620.9 / 164.0 + 13.0 MW at H 1.8 "
               "(0.79); f_ch<=0.35 at H 2.0: 670.3 / 64.65 MW (1.90); gross 0.45 (P_f + P_in), eta 0.4, 12 MW fixed", "research/novel/r2/hot-ion-dhe3/README.md", "2026", "N"),
    "PPCRIT": ("r1 pulsed-power critique: SFS held-radius drive 7.38 MJ per 0.75 m, recovery 0.8, derated capacitors $2.7-9/J",
               "research/novel/r1/pulsed-power.critique.md", "2026", "N"),
    "SSCRIT": ("r1 small-scale critique: centrifugal mirror 3.4-7 MW/m, 1 MW/m input, ~4.96 MV",
               "research/novel/r1/small-scale.critique.md", "2026", "N"),
    "R2CM": ("r2 centrifugal-mirror track: MCTrans++ 0-D scan, bh_O variant, 20 m column, valid points, nominal ledger, "
             "eta_dc 0.6, qlim exhaust; Pareto front of fusion MW/m vs Q_p at V <= 3 MV and <= 5 MV; that track kills "
             "the concept on its own rule Q_p < 4 at V <= 3 MV (Q_eng max 1.46, Q_p max 2.90, nominal; files of 19:20 local)",
             "research/novel/r2/centrifugal-mirror/results/ledger_points_bh_O.csv.gz (snapshot in inputs/)", "2026-12-14", "X"),
    "INCRIT": ("r1 inertial critique: LiquidLine, MagFuse, UV-FI power chains", "research/novel/r1/inertial.critique.md",
               "2026", "N"),
    "MFCRIT": ("r1 materials-frontier critique: SteadyMag magnet 3.4e6 kA.m, eta_L 0.05-0.15, G 12-36 for Q=1",
               "research/novel/r1/materials-frontier.critique.md", "2026", "N"),
}

# ----------------------------------------------------------------------------- inputs
# name: (central, low, high, tag, source key, note). Tornado scans low..high.
COMMON = {
    "rebco": (100.0, 35.0, 300.0, "X", "SUPCON25,COSTINGFE,ARC1",
              "REBCO $/kA.m: street $15-30/m ~ $35-70/kA.m at 20 K/20 T, market $150-300/kA.m, target $50"),
    "f_pump": (0.01, 0.005, 0.03, "X", "PLANT", "coolant pumping per MW thermal"),
    "P_site_floor": (5.0, 3.0, 10.0, "N", "PLANT", "floor on buildings/site/control load, MWe; ARC scale is 9.6"),
    "P_fuel_floor": (2.0, 1.0, 4.0, "N", "PLANT", "floor on tritium plant + vacuum load, MWe"),
    "fh_floor": (60.0, 30.0, 186.0, "N", "COSTINGFE,PLANT", "floor on fuel-handling capex, M$ (costingfe DD base 60; plant.py 186)"),
    "ic_floor": (20.0, 10.0, 85.0, "N", "COSTINGFE", "floor on I&C capex, M$"),
    "c_charge": (0.167, 0.10, 0.30, "X", "HVDC", "charging / DC supplies, M$ per MWe drawn"),
    "k_coil": (4.5, 2.0, 6.0, "X", "PLANT", "REBCO coil cost over tape cost: plant.py 3 (manufacturing) x 1.5 (structure)"),
    "T_build": (6.0, 4.0, 8.0, "N", "COSTINGFE", "construction time, yr, same for every concept (feeds CAS30 indirects)"),
}

CONCEPT_INPUTS = {
    "tokamak": {
        "Qsci": (13.6, 10.0, 20.0, "X", "ARC1", "plasma gain held at ARC's 525/38.6"),
        "d_in": (0.85, 0.7, 1.0, "X", "PLANT", "inboard plasma-to-winding build, m"),
        "B_coil": (23.0, 20.0, 26.0, "X", "ARC1", "peak field on the TF winding, T"),
        "H_cap": (99.0, 1.0, 1.3, "N", "", "cap on confinement relative to ARC (99 = off)"),
    },
    "sfs": {
        "E_drv": (9.8, 7.0, 14.0, "N", "PPCRIT", "driver field energy per m, MJ/m (7.38 MJ per 0.75 m)"),
        "Y": (12.5, 8.0, 27.5, "N", "PPCRIT", "fusion yield per m per pulse, MJ/m (27.5 = full burn)"),
        "r": (0.8, 0.5, 0.9, "N", "PPCRIT", "field-energy recovery fraction"),
        "eta_ch": (0.85, 0.8, 0.9, "N", "PPCRIT", "charge/discharge efficiency each way"),
        "M": (1.16, 1.1, 1.25, "X", "ARC1", "thermal per fusion MW (0.8 n x 1.2 + 0.2)"),
        "eta_th": (0.40, 0.35, 0.45, "X", "ARC1", "thermal-to-electric"),
        "c_bank": (12.0, 4.5, 24.0, "X", "CAPTIER,PPCRIT,AMPS25", "bank incl. SiC switches with ring-back, $/J stored"),
        "c_gun": (1.5, 0.5, 3.0, "N", "", "gas puff / injector, $/J stored"),
        "f_max": (10.0, 5.0, 10.0, "N", "", "max rep rate, Hz"),
        "L_min": (3.0, 2.0, 5.0, "N", "PPCRIT", "shortest column, m"),
    },
    "mirror": {
        "p_f": (5.0, 3.4, 7.0, "N", "SSCRIT", "fusion MW per m"),
        "P_in": (1.0, 0.7, 1.5, "N", "SSCRIT", "absorbed input MW per m"),
        "eta_in": (0.9, 0.8, 0.95, "N", "SSCRIT", "wall plug to plasma for the DC rotation drive"),
        "M": (1.08, 1.05, 1.2, "N", "SSCRIT", "thermal multiplication on fusion power (critic's)"),
        "eta_th": (0.40, 0.35, 0.45, "X", "ARC1", "thermal-to-electric"),
        "k_cryo": (1.0, 0.5, 2.0, "N", "ARC1,PLANT", "multiplier on the area-scaled cryoplant load (plant.py ARC heat loads "
                   "per m^2 of cold surface + ARC neutron share)"),
        "q_max": (10.0, 5.0, 20.0, "X", "R2CM", "end heat-flux limit, MW/m^2 (sets the longest module; r2 runs only)"),
        "L_mod": (20.0, 12.0, 50.0, "N", "R2CM", "longest module, m (r1-input mirror only; r2 runs use the q_max limit)"),
        "k_hv": (3.0, 1.0, 5.0, "N", "HVDC,DCLINE", "5 MV supply cost over a +-1.1 MV HVDC converter per kW"),
        "c_insul": (20.0, 5.0, 50.0, "N", "", "5 MV insulator stack and bushings, M$ per module"),
        "k_throat": (2.5, 1.0, 4.0, "N", "", "high-field throat-coil structure factor"),
        "L_max": (120.0, 120.0, 120.0, "N", "", "longest plant searched, m (r2 runs: n modules x longest module)"),
    },
    "liquidline": {
        "E_s": (80.0, 60.0, 100.0, "X", "AMPS25,INCRIT", "stored driver energy, MJ"),
        "Y1D": (380.0, 300.0, 450.0, "X", "AMPS25", "1-D yield, MJ"),
        "f2D": (0.8, 0.6, 1.0, "N", "INCRIT", "2-D yield degradation"),
        "aux": (1.5, 1.0, 7.0, "N", "INCRIT", "per-shot aux (preheat 0.4 + field coils 1 MJ; 7 if the critic's 3 % pumps/cryo are counted here too), MJ"),
        "M": (1.1, 1.05, 1.2, "X", "INCRIT", "thermal multiplication"),
        "eta_th": (0.45, 0.40, 0.45, "X", "INCRIT", "thermal-to-electric"),
        "eta_ch": (0.9, 0.85, 0.95, "X", "INCRIT", "driver charge efficiency"),
        "f_dh": (0.0, 0.0, 0.9, "N", "INCRIT", "share of delivered driver energy recovered as coolant heat (critic: 0)"),
        "c_drv": (6.0, 3.0, 15.0, "X", "AMPS25,CAPTIER", "driver $/J stored"),
        "f_max": (0.5, 0.2, 1.0, "N", "INCRIT", "rep rate cap from chamber clearing, Hz"),
        "tf_fixed": (130.0, 60.0, 290.0, "X", "COSTINGFE", "target/RTL factory fixed M$"),
    },
    "magfuse": {
        "L_cm": (1.0, 1.0, 1.0, "N", "INCRIT", "column length, cm (best honest case)"),
        "G": (37.0, 22.0, 45.0, "N", "INCRIT", "yield over liner energy (22 = dwell-limited)"),
        "aux": (1.5, 1.0, 7.0, "N", "INCRIT", "per-shot aux MJ"),
        "M": (1.1, 1.05, 1.2, "X", "INCRIT", ""),
        "eta_th": (0.45, 0.40, 0.45, "X", "INCRIT", ""),
        "eta_ch": (0.9, 0.85, 0.95, "X", "INCRIT", ""),
        "f_dh": (0.0, 0.0, 0.9, "N", "INCRIT", "driver energy recovered as heat (critic: 0)"),
        "c_drv": (6.0, 3.0, 15.0, "X", "AMPS25,CAPTIER", "driver $/J stored"),
        "f_max": (0.5, 0.2, 1.0, "N", "INCRIT", "rep rate cap, Hz"),
        "tf_fixed": (130.0, 60.0, 290.0, "X", "COSTINGFE", ""),
    },
    "uvfi": {
        "Y": (45.3, 30.0, 60.0, "N", "INCRIT", "yield per shot, MJ"),
        "E_L": (1.13, 0.52, 2.68, "N", "INCRIT", "laser energy per shot (compression + ignitor), MJ"),
        "eta_d": (0.07, 0.05, 0.10, "X", "INCRIT,KRF", "KrF wall-plug"),
        "M": (1.1, 1.05, 1.2, "X", "INCRIT", ""),
        "eta_th": (0.45, 0.40, 0.45, "X", "INCRIT", ""),
        "c_las": (100.0, 40.0, 200.0, "X", "KRF", "excimer laser $/J"),
        "f_max": (10.0, 5.0, 15.0, "N", "", "rep rate cap, Hz"),
        "tf_fixed": (130.0, 50.0, 290.0, "X", "COSTINGFE", "droplet target plant fixed M$"),
    },
    "steadymag": {
        "G": (30.0, 12.0, 60.0, "N", "MFCRIT", "target gain"),
        "E_L": (1.0, 1.0, 1.0, "N", "MFCRIT", "laser MJ"),
        "eta_L": (0.08, 0.05, 0.15, "N", "MFCRIT", "laser wall-plug"),
        "M": (1.15, 1.1, 1.2, "N", "MFCRIT", ""),
        "eta_th": (0.45, 0.40, 0.45, "X", "MFCRIT", ""),
        "c_las": (300.0, 150.0, 700.0, "X", "DPSSL", "DPSSL $/J"),
        "k_mag": (1.0, 0.5, 2.0, "N", "MFCRIT", "magnet cost factor on 3.4e6 kA.m x 3 x 1.5"),
        "P_cryo": (3.0, 1.5, 6.0, "N", "ARC1", "cryoplant MWe"),
        "f_max": (10.0, 5.0, 15.0, "N", "", "rep rate cap, Hz"),
        "tf_fixed": (290.0, 130.0, 290.0, "X", "COSTINGFE", "magnetised-target plant fixed M$"),
    },
    # Floors (zero-cost island): heating per fusion MW, efficiencies and the largest unit are the source's own
    # reactor-scale point; smaller units are assumed to keep the same h (optimistic, hence a floor).
    "qi_stellarator": {
        "h": (618.0 / 2385.0, 194.3 / 2338.0, 618.0 / 2385.0, "X", "RECENT",
              "heating per fusion MW: f_ren 0.8 (central, W7-X measured range) / f_ren 1.0 (design value)"),
        "eta_h": (0.6, 0.4, 0.6, "X", "RECENT", "heating wall-plug (source 0.6; 0.4 adverse [N])"),
        "eta_th": (0.42, 0.38, 0.45, "X", "RECENT", "thermal-to-electric on P_f + P_h (source 0.42)"),
        "M": (1.0, 1.0, 1.2, "X", "RECENT", "thermal per fusion MW (source 1.0; 1.2 blanket gain [N])"),
        "P_cryo": (3.0, 1.5, 6.0, "N", "ARC1", "cryoplant MWe"),
        "P_max": (2385.0, 2385.0, 2385.0, "X", "RECENT", "largest unit searched = the source machine, MW fusion"),
    },
    "dhe3_st": {
        "h": (103.39 / 614.9, 64.65 / 670.3, (163.99 + 13.01) / 620.9, "X", "HOTION",
              "drive per fusion MW: H 2.0 strict Te = Ti (central) / H 2.0 f_ch<=0.35 (f_ch 0.11) / H 1.8 Te = Ti"),
        "eta_h": (0.4, 0.3, 0.5, "X", "HOTION", "current-drive wall-plug (source 0.4)"),
        "eta_th": (0.45, 0.40, 0.50, "X", "HOTION", "thermal-to-electric on P_f + P_in (source 0.45)"),
        "M": (1.0, 1.0, 1.0, "X", "HOTION", "no blanket gain (aneutronic-leaning)"),
        "P_cryo": (3.0, 1.5, 6.0, "N", "ARC1", "cryoplant MWe"),
        "P_max": (615.0, 615.0, 615.0, "X", "HOTION", "largest unit searched = the source machine, MW fusion"),
    },
}


def central(d):
    return {k: v[0] for k, v in d.items()}


# ----------------------------------------------------------------------------- geometry and materials (plant.py basis)
_G_ARC = (plant.ARC_REF["R0"], plant.ARC_REF["a"], plant.ARC_REF["kappa"])
A_ARC0 = plant._surface(*_G_ARC, 0.0)
AREAL_VV = plant.ARC_REF["m_vv_t"] * 1e3 / A_ARC0                        # kg/m^2
AREAL_TANK = plant.ARC_REF["m_tank_t"] * 1e3 / plant._surface(*_G_ARC, 1.0)
RHO_SHIELD = plant.ARC_REF["m_shield_t"] * 1e3 / plant._shell_volume(*_G_ARC, 1.0, 1.4)   # kg/m^3 of shield shell
CA0 = plant.CostAssumptions()
C_METAL = CA0.c_inconel_kg * CA0.m_inconel                                # M$/kg
SITE_ARC = plant.Assumptions().P_site_ref * (3.3 / plant.Assumptions().R0_site_ref) ** 2   # 9.6 MWe at ARC


def cylinder(L, r, d_bl, d_sh):
    return dict(A_wall=2 * math.pi * r * L, A_tank=2 * math.pi * (r + d_bl) * L,
                V_bl=math.pi * ((r + d_bl) ** 2 - r ** 2) * L,
                V_sh=math.pi * ((r + d_bl + d_sh) ** 2 - (r + d_bl) ** 2) * L)


def sphere(r, d_bl, d_sh):
    v = lambda x: 4 / 3 * math.pi * x ** 3  # noqa: E731
    return dict(A_wall=4 * math.pi * r ** 2, A_tank=4 * math.pi * (r + d_bl) ** 2,
                V_bl=v(r + d_bl) - v(r), V_sh=v(r + d_bl + d_sh) - v(r + d_bl))


def chamber_costs(g):
    """Vessel, blanket tank, shield and cryostat/vacuum at plant.py lean prices, ARC areal masses."""
    return {
        "vacuum vessel / first wall": AREAL_VV * g["A_wall"] * C_METAL,
        "blanket tank": AREAL_TANK * g["A_tank"] * C_METAL,
        "shield (TiH2)": RHO_SHIELD * g["V_sh"] * CA0.c_tih2_kg,
        "cryostat / vacuum pumping": CA0.c_cryostat_vac * g["A_wall"] / A_ARC0,
    }


def coil_cost(kAm, p):
    """REBCO coil, plant.py rule: tape x manufacturing 3 x (1 + structure 0.5)."""
    return kAm * p["rebco"] * 1e-6 * p["k_coil"]


# ----------------------------------------------------------------------------- loads and plant accounts
def ledger(p, P_fus, P_th_core, P_drive_e, eta_th, P_cryo=0.0, P_mag=0.0):
    """Common electric ledger [N], same load categories and coefficients as plant.power_ledger."""
    P_pump = p["f_pump"] * P_th_core
    P_th = P_th_core + 0.9 * P_pump
    P_gross = eta_th * P_th
    loads = {
        "driver / heating": P_drive_e,
        "cryoplant": P_cryo,
        "coolant pumps": P_pump,
        "tritium, fuelling, vacuum": max(p["P_fuel_floor"], 0.0076 * P_fus),
        "magnet supplies": P_mag,
        "buildings, site, control": max(p["P_site_floor"], SITE_ARC * (P_th / 708.0) ** (2 / 3)),
        "cooling water, air, BOP": 0.0435 * P_th,
    }
    P_recirc = sum(loads.values())
    return dict(P_fus=P_fus, P_th=P_th, P_gross=P_gross, P_et=P_gross, P_recirc=P_recirc,
                P_net=P_gross - P_recirc, Q_eng=P_gross / P_recirc, loads=loads)


def plant_accounts(p, led, island, *, fuel=Fuel.DT, sc=False, P_cryo=0.0, toroidal=False, T_build=None,
                   V_blanket=0.0, flibe_cost=None):
    """Whole-plant overnight cost, M$. Island accounts are passed in; the rest follow costingfe rules
    with every power-scaled account sized on gross electric (P_net ~ 0 at the Q_eng = 1 crossing) [N]."""
    P_fus, P_th, P_et = led["P_fus"], led["P_th"], led["P_et"]
    if T_build is None:
        T_build = p["T_build"]          # one construction time for every concept (review issue 5)
    acc = {f"22.01 {k}": v for k, v in island.items()}
    isl = sum(island.values())
    rh = {Fuel.DT: CC.remote_handling_dt_base, Fuel.DHE3: CC.remote_handling_dhe3_base}[fuel]
    rh *= (1.0 if toroidal else 0.55) * (P_et / CC.ref_gross_power_mwe) ** 0.5
    acc["22.01.10 remote handling"] = rh
    acc["22.01.11 installation"] = CC.installation_frac * (isl + rh)
    acc["22.02 main heat transfer"] = 166.0 * P_th / CC.ref_thermal_power_mwt + 40.6 * (P_th / 3500.0) ** 0.55
    acc["22.03 aux cooling + cryoplant"] = 1.1e-3 * P_th + (200.0 * (P_cryo / 30.0) ** 0.7 if (sc and P_cryo > 0) else 0.0)
    acc["22.04 radwaste"] = 1.96 * P_th / 1000.0
    fh = {Fuel.DT: CC.fuel_handling_dt_base, Fuel.DHE3: CC.fuel_handling_dhe3_base}[fuel]
    acc["22.05 fuel handling"] = max(fh * (P_fus / 2300.0) ** 0.7, p["fh_floor"] * fh / CC.fuel_handling_dt_base)
    acc["22.06 other reactor plant"] = 11.5 * (P_et / 1000.0) ** 0.8
    acc["22.07 instrumentation and control"] = max(85.0 * (P_th / 3500.0) ** 0.65, p["ic_floor"])
    coil = CoilMaterial.REBCO_HTS if sc else CoilMaterial.COPPER
    acc["21 buildings"] = float(C.cas21_buildings(CC, P_et, P_et, P_th, P_fus, 1, fuel, coil))
    acc["23 turbine plant"] = float(C.cas23_turbine(CC, P_et, 1))
    acc["24 electrical plant"] = float(C.cas24_electrical(CC, P_et, 1))
    acc["25 miscellaneous plant"] = float(C.cas25_misc(CC, P_et, 1))
    acc["26 heat rejection"] = float(C.cas26_heat_rejection(CC, P_th, 1))
    if fuel == Fuel.DT:
        acc["27 FLiBe inventory"] = flibe_cost if flibe_cost is not None else \
            (V_blanket + plant.ARC_REF["V_flibe_hx"] * P_th / plant.ARC_REF["P_th"]) * CA0.rho_flibe * CA0.c_flibe_kg
    else:
        acc["27 FLiBe inventory"] = 0.0
    acc["28 digital twin"] = float(C.cas28_digital_twin(CC))
    cas2x = sum(acc.values())
    acc["29 contingency"] = float(C.cas29_contingency(CC, cas2x, False))
    c20 = cas2x + acc["29 contingency"]
    c23_28 = sum(acc[k] for k in acc if k[:2] in ("23", "24", "25", "26", "27", "28"))
    acc["10 pre-construction"] = float(C.cas10_preconstruction(CC, P_et, 1, fuel, False))
    acc["30 indirect services"] = float(C.cas30_indirect(CC, c20, T_build))
    acc["40 owner's costs"] = float(C.cas40_owner(CC, fuel, P_et, 1))
    acc["50 supplementary"] = float(C.cas50_supplementary(CC, fuel, c20, c23_28, acc["30 indirect services"],
                                                          P_et, 1, False))
    overnight = sum(acc.values())
    groups = dict(core=isl + rh + acc["22.01.11 installation"],
                  plant_22=sum(v for k, v in acc.items() if k[:5] in ("22.02", "22.03", "22.04", "22.05", "22.06", "22.07")),
                  buildings=acc["21 buildings"],
                  bop=sum(acc[k] for k in acc if k[:2] in ("23", "24", "25", "26")),
                  other=sum(acc[k] for k in acc if k[:2] in ("10", "27", "28", "29", "30", "40", "50")))
    return dict(accounts=acc, overnight=overnight, groups=groups)


# ----------------------------------------------------------------------------- concepts
def tok_point(op, phys, p):
    s = (op.R0 / plant.Assumptions().R0_site_ref) ** 2
    kw = dict(phys)
    kw.update(f_pump=p["f_pump"],
              P_site_ref=max(p["P_site_floor"], plant.Assumptions().P_site_ref * s) / s,
              p_fuel_cycle=max(p["P_fuel_floor"], plant.Assumptions().p_fuel_cycle * op.P_fus) / op.P_fus)
    asm = plant.Assumptions(**kw)
    L = plant.power_ledger(op, asm)
    ca = dataclasses.replace(plant.CostAssumptions(), c_hts_kAm=p["rebco"] * 1e-6,
                             mfr_coil=p["k_coil"] / (1 + CA0.f_coil_struct))
    pc = plant.cost(op, L, ca)
    keep = ("22.01.01", "22.01.02", "22.01.03", "22.01.04", "22.01.06", "22.01.08")
    island = {k[9:]: v for k, v in pc["accounts"].items() if k.startswith(keep)}
    island["power supplies"] = 80.0 * (L["P_gross_burn"] / 1100.0) ** 0.7 + CA0.c_coil_ps_MW * (
        L["breakdown"]["magnet supplies"] + L["P_cs_charge"])
    P_th = L["P_th_burn"] + asm.f_pump_heat * L["P_pump"]
    led = dict(P_fus=op.P_fus, P_th=P_th, P_gross=L["P_gross"], P_et=L["P_gross_burn"], P_recirc=L["P_recirc"],
               P_net=L["P_net"], Q_eng=L["Q_eng"], loads=L["breakdown"])
    cst = plant_accounts(p, led, island, sc=True, P_cryo=L["P_cryo"], toroidal=True,
                         flibe_cost=pc["accounts"]["27 FLiBe inventory"])
    return dict(led, cost=cst, overnight=cst["overnight"], plant_py_overnight=pc["overnight"],
                kAm=pc["tf"]["kAm"], B0=op.B0, R0=op.R0)


ARC_PHYS = dict(M_n=(708 - (1 - plant.F_NEUTRON) * 525 - 38.6) / (plant.F_NEUTRON * 525), eta_th=0.40,
                eta_wp={"LHCD": 25 / 69.6, "ICRF": 13.6 / 19.0})


def tokamak(R, p):
    a = R / 2.92
    B0 = p["B_coil"] * (R - a - p["d_in"]) / R
    if B0 <= 0.5:
        return None
    P_fus = 525.0 * (R / 3.3) ** 3 * (B0 / 9.2) ** 4
    op = plant.OperatingPoint(P_fus=P_fus, P_heat=P_fus / p["Qsci"], R0=R, a=a, kappa=1.84, B0=B0,
                              heating={"LHCD": 25.0, "ICRF": 13.6}, name=f"tok R={R:.2f}")
    r = tok_point(op, ARC_PHYS, p)
    # IPB98 at fixed q95, epsilon, kappa, beta and T (P ~ B^4 R^3, n ~ B^2): H_req ~ B^-1.14 R^-0.83 [N]
    r["H_rel"] = (B0 / 9.2) ** -1.14 * (R / 3.3) ** -0.83
    r["fG_rel"] = (B0 / 9.2) * (R / 3.3)
    r["feasible"] = r["H_rel"] <= p["H_cap"]
    r["size_note"] = f"R0 {R:.2f} m, B0 {B0:.2f} T"
    return r


def sfs(fL, p):
    L = max(p["L_min"], fL / p["f_max"])
    f = fL / L
    E_th = p["Y"] * p["M"] + (1 - p["r"]) * p["E_drv"]
    E_rec = p["E_drv"] / p["eta_ch"] - p["r"] * p["E_drv"] * p["eta_ch"]
    led = ledger(p, p["Y"] * fL, E_th * fL, E_rec * fL, p["eta_th"])
    bank = p["E_drv"] * L / p["eta_ch"]                                     # MJ stored
    g = cylinder(L, 0.8, 1.0, 0.4)
    isl = {"pulsed driver (bank + SiC ring-back switches)": bank * p["c_bank"],
           "plasma gun / injector": bank * p["c_gun"],
           "charging supplies": led["loads"]["driver / heating"] * p["c_charge"],
           "electrodes / end dumps": 60.0 * (led["P_th"] / 1000.0) ** 0.5}
    isl.update(chamber_costs(g))
    cst = plant_accounts(p, led, isl, V_blanket=g["V_bl"])
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=True, L=L, f=f, bank_MJ=bank,
                size_note=f"L {L:.1f} m at {f:.2f} Hz, bank {bank:.0f} MJ")


A_COLD_ARC = plant._surface(*_G_ARC, 1.4)          # ARC surface just outside the 1.4 m blanket + shield build
R_COLD_MIRROR = 0.9 + 1.0 + 0.3                       # mirror solenoid bore: plasma 0.9 + blanket 1.0 + shield 0.3 m
A_THROAT = 11.3                                        # cold surface of the two throat coils of one module, m^2 [N]


def mirror_cryo(P_f, L, n, p):
    """Cryoplant MWe from plant.py's ARC heat loads (Table 4) scaled by cold surface area instead of R0^2 [N]:
    20 K nuclear heat = ARC's share of neutron power, static 20 K and 80 K shield heat per m^2 of cold surface."""
    a = plant.Assumptions()
    ww = (a.T_amb - a.T_cold) / a.T_cold / a.f_carnot
    ww_sh = (a.T_amb - a.T_shield) / a.T_shield / a.f_carnot_shield
    s = (2 * math.pi * R_COLD_MIRROR * L + n * A_THROAT) / A_COLD_ARC
    q20 = a.f_coil_nuc * plant.F_NEUTRON * P_f + a.q_static_kW * 1e-3 * s
    return p["k_cryo"] * (q20 * ww + a.q_shield_kW * 1e-3 * s * ww_sh)


def load_mirror_curves(path=None):
    """Per-metre fusion, drive and per-column CIV+insulator power vs column length from the MCTrans++ length scan
    (mirror_length.py -> inputs/r2_mirror_length.csv). Key (Vmax_MV, p_f at 20 m) -> {q_max: [(l, p_f, P_in, civ)]},
    kept only up to the first length that fails the end heat-flux limit."""
    path = path or (HERE / "inputs" / "r2_mirror_length.csv")
    cur = {}
    for r in csv.DictReader(open(path)):
        key = (round(float(r["Vmax_MV"]), 3), round(float(r["p_f_20m"]), 4))
        d = cur.setdefault(key, {})
        for q in (5, 10, 20):
            rows = d.setdefault(q, [])
            ok = r["ok"] == "True" and r[f"qlim_ok_q{q}"] == "True" and r[f"P_in_q{q}"] not in ("", "nan")
            if rows and rows[-1] is None:
                continue
            rows.append((float(r["L_m"]), float(r["p_f"]), float(r[f"P_in_q{q}"]), float(r[f"P_civ_ins_MW_q{q}"]))
                        if ok else None)
    for d in cur.values():
        for q in d:
            d[q] = sorted(x for x in d[q] if x is not None)
    return cur


def _interp(rows, l):
    if l <= rows[0][0]:
        l0, pf, pin, civ = rows[0]
        return pf, pin, civ * l / l0            # below 2 m: per-metre values flat, CIV+insulator loss linear in l
    for a, b in zip(rows, rows[1:]):
        if l <= b[0] + 1e-9:
            t = (l - a[0]) / (b[0] - a[0])
            return tuple(a[i] + t * (b[i] - a[i]) for i in (1, 2, 3))
    raise ValueError("module longer than the heat-flux limit")


def mirror_options(L, p):
    """Ways to make a total plasma length L from n equal modules. Without the r2 curve (r1 inputs) per-metre values
    are flat and n = ceil(L / L_mod). With it, n runs from the fewest modules the heat-flux limit allows, +2."""
    cur = p.get("curve")
    if cur is None:
        n = max(1, math.ceil(L / p["L_mod"] - 1e-9))
        return [dict(n=n, l=L / n, P_f=p["p_f"] * L, P_in=p["P_in"] * L, civ=0.0)]
    rows = cur[int(round(p["q_max"]))]
    n0 = max(1, math.ceil(L / rows[-1][0] - 1e-9))
    ns = [p["n_fix"]] if p.get("n_fix") else range(n0, n0 + 3)
    out = []
    for n in ns:
        pf, pin, civ = _interp(rows, L / n)
        out.append(dict(n=n, l=L / n, P_f=pf * L, P_in=pin * L + n * civ, civ=n * civ))
    return out


def mirror(L, p):
    P_mag = plant.Assumptions().P_magnet_ps
    best = None
    for o in mirror_options(L, p):
        P_cryo = p["P_cryo"] if p.get("P_cryo") is not None else mirror_cryo(o["P_f"], L, o["n"], p)
        led = ledger(p, o["P_f"], p["M"] * o["P_f"] + o["P_in"], o["P_in"] / p["eta_in"], p["eta_th"],
                     P_cryo=P_cryo, P_mag=P_mag)
        if best is None or led["P_net"] > best[1]["P_net"]:
            best = (o, led, P_cryo)
    o, led, P_cryo = best
    n = o["n"]
    g = cylinder(L, 0.9, 1.0, 0.3)
    isl = {"central solenoid coils": coil_cost(3.3e4 * L, p),
           "throat (mirror) coils": 2 * n * coil_cost(4.5e4, p) * p["k_throat"],
           "5 MV rotation-drive supply": led["loads"]["driver / heating"] * 1e3 * 167e-6 * p["k_hv"] + n * p["c_insul"],
           "coil supplies": CA0.c_coil_ps_MW * P_mag,
           "end plasma dumps": n * 60.0 * (led["P_th"] / n / 1000.0) ** 0.5}
    isl.update(chamber_costs(g))
    cst = plant_accounts(p, led, isl, sc=True, P_cryo=P_cryo, V_blanket=g["V_bl"])
    q = f", q_max {p['q_max']:.0f} MW/m2" if p.get("curve") is not None else ""
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=True, n_mod=n, l_mod=o["l"], P_civ_ins=o["civ"],
                P_cryo=P_cryo,
                size_note=f"L {L:.1f} m = {n} x {o['l']:.1f} m{q}, CIV+ins {o['civ']:.2f} MW, cryo {P_cryo:.2f} MWe")


def steady_unit(P, p, fuel):
    """Floor for the QI stellarator and the D-He3 ST [N]: the source's heating per fusion MW (h), efficiencies and
    thermal multiplication held at every size, this track's ledger for every other load, zero-cost fusion island.
    No size scaling of confinement is validated here, so this is a lower bound on cost, not an estimate."""
    P_h = p["h"] * P
    led = ledger(p, P, p["M"] * P + P_h, P_h / p["eta_h"], p["eta_th"], P_cryo=p["P_cryo"],
                 P_mag=plant.Assumptions().P_magnet_ps)
    c = plant_accounts(p, led, {}, fuel=fuel, sc=True, P_cryo=p["P_cryo"], toroidal=True,
                       V_blanket=0.0 if fuel == Fuel.DHE3 else 0.34 * led["P_th"])
    return dict(led, cost=c, overnight=c["overnight"], feasible=True,
                size_note=f"P_fus {P:.0f} MW, island cost 0 (floor)")


def qi_floor(P, p):
    return steady_unit(P, p, Fuel.DT)


def dhe3_floor(P, p):
    return steady_unit(P, p, Fuel.DHE3)


def _zchamber(p, f, Y, E_s, led, vapour):
    g = sphere(3.0, 1.0, 0.4)
    isl = {"pulsed driver": E_s * p["c_drv"],
           "charging supplies": led["loads"]["driver / heating"] * p["c_charge"],
           "RTL / target factory": p["tf_fixed"] + 15.0 * f + 5.0 * led["P_fus"] / 1000.0}
    if vapour:
        isl["chamber vapour / clearing system"] = 30.0 + 30.0 * f
    isl.update(chamber_costs(g))
    return plant_accounts(p, led, isl, V_blanket=g["V_bl"])


def liquidline(f, p):
    Y = p["Y1D"] * p["f2D"]
    E_th = p["M"] * Y + p["f_dh"] * p["eta_ch"] * p["E_s"]
    E_rec = p["E_s"] / p["eta_ch"] + p["aux"]
    led = ledger(p, Y * f, E_th * f, E_rec * f, p["eta_th"])
    cst = _zchamber(p, f, Y, p["E_s"], led, True)
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=f <= p["f_max"] + 1e-12,
                size_note=f"{f:.3f} Hz x {Y:.0f} MJ")


def magfuse(f, p):
    E_liner = 10.8 * p["L_cm"]
    E_s = E_liner / 0.1
    Y = p["G"] * E_liner
    E_th = p["M"] * Y + p["f_dh"] * p["eta_ch"] * E_s
    E_rec = E_s / p["eta_ch"] + p["aux"]
    led = ledger(p, Y * f, E_th * f, E_rec * f, p["eta_th"])
    cst = _zchamber(p, f, Y, E_s, led, False)
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=f <= p["f_max"] + 1e-12,
                size_note=f"{f:.3f} Hz x {Y:.0f} MJ, {E_s:.0f} MJ stored")


def uvfi(f, p):
    led = ledger(p, p["Y"] * f, p["M"] * p["Y"] * f, p["E_L"] / p["eta_d"] * f, p["eta_th"])
    g = sphere(4.0, 1.0, 0.5)
    isl = {"KrF laser": p["E_L"] * p["c_las"],
           "droplet target plant": p["tf_fixed"] + 33.0 * f + 36.0 * led["P_fus"] / 1000.0}
    isl.update(chamber_costs(g))
    cst = plant_accounts(p, led, isl, V_blanket=g["V_bl"])
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=f <= p["f_max"] + 1e-12,
                size_note=f"{f:.2f} Hz x {p['Y']:.1f} MJ")


def steadymag(f, p):
    Y = p["G"] * p["E_L"]
    led = ledger(p, Y * f, p["M"] * Y * f, p["E_L"] / p["eta_L"] * f, p["eta_th"], P_cryo=p["P_cryo"],
                 P_mag=plant.Assumptions().P_magnet_ps)
    g = cylinder(10.6, 2.19, 0.7, 0.3)
    isl = {"DPSSL laser": p["E_L"] * p["c_las"],
           "20 T steady solenoid (3.4e6 kA.m)": coil_cost(3.4e6, p) * p["k_mag"],
           "coil supplies": CA0.c_coil_ps_MW * plant.Assumptions().P_magnet_ps,
           "magnetised target plant": p["tf_fixed"] + 33.0 * f + 36.0 * led["P_fus"] / 1000.0}
    isl.update(chamber_costs(g))
    cst = plant_accounts(p, led, isl, sc=True, P_cryo=p["P_cryo"], V_blanket=g["V_bl"])
    return dict(led, cost=cst, overnight=cst["overnight"], feasible=f <= p["f_max"] + 1e-12,
                size_note=f"{f:.2f} Hz x {Y:.0f} MJ")


# size axis: (function, grid lo, grid hi, label, max-size key or None)
CONCEPTS = {
    "tokamak": (tokamak, 1.8, 6.0, "R0 (m)", None),
    "sfs": (sfs, 1.0, 400.0, "f*L (m Hz)", None),
    "mirror": (mirror, 1.0, None, "L (m)", "L_max"),
    "liquidline": (liquidline, 0.002, None, "rep rate (Hz)", "f_max"),
    "magfuse": (magfuse, 0.002, None, "rep rate (Hz)", "f_max"),
    "uvfi": (uvfi, 0.05, None, "rep rate (Hz)", "f_max"),
    "steadymag": (steadymag, 0.05, None, "rep rate (Hz)", "f_max"),
    "qi_stellarator": (qi_floor, 5.0, None, "P_fus (MW)", "P_max"),
    "dhe3_st": (dhe3_floor, 5.0, None, "P_fus (MW)", "P_max"),
}
FLOORS = ("qi_stellarator", "dhe3_st")
LABEL = {"tokamak": "ARC-class tokamak, scaled at fixed inboard build (baseline)",
         "sfs": "Long-column SFS Z-pinch with field recovery",
         "mirror": "Centrifugal mirror (DEC excluded)",
         "liquidline": "LiquidLine (AMPS-class, liquid MITLs)",
         "magfuse": "MagFuse (L = 1 cm)",
         "uvfi": "UV-FI (KrF + Brillouin ignitor)",
         "steadymag": "SteadyMag IFE (steady 20 T solenoid)",
         "qi_stellarator": "QI stellarator floor (source h at every size, zero-cost island)",
         "dhe3_st": "D-He3 ST floor, strict Te = Ti at H 2.0 (electron-cooled case killed in r2 hot-ion-dhe3)"}


def params(key, over=None):
    p = central(COMMON)
    p.update(central(CONCEPT_INPUTS[key]))
    if over:
        p.update(over)
    return p


def grid(lo, hi, n=160):
    return [lo * (hi / lo) ** (i / (n - 1)) for i in range(n)]


def first_crossing(fn, p, lo, hi, key="Q_eng", target=1.0, n=160):
    """Smallest size in [lo, hi] with fn(size)[key] >= target and feasible; grid then bisection."""
    xs = grid(lo, hi, n)
    prev = None
    for x in xs:
        r = fn(x, p)
        ok = r is not None and r[key] >= target
        if ok and r.get("feasible", True):
            if prev is None:
                return x, r
            a, b = prev, x
            for _ in range(50):
                m = 0.5 * (a + b)
                rm = fn(m, p)
                if rm is not None and rm[key] >= target and rm.get("feasible", True):
                    b = m
                else:
                    a = m
            return b, fn(b, p)
        prev = x
    return None, None


def concept_hi(key, p):
    fn, lo, hi, label, maxk = CONCEPTS[key]
    return hi if maxk is None else p[maxk]


def summarise(key, p):
    fn, lo, _, label, _ = CONCEPTS[key]
    hi = concept_hi(key, p)
    top = fn(hi, p)
    x1, r1 = first_crossing(fn, p, lo, hi)
    x50, r50 = first_crossing(fn, p, lo, hi, key="P_net", target=50.0)
    peak = max((r for r in (fn(x, p) for x in grid(lo, hi)) if r is not None), key=lambda r: r["Q_eng"])
    out = dict(concept=key, label=LABEL[key], size_axis=label, size_max=hi,
               Q_eng_at_max=top["Q_eng"], Q_eng_peak=peak["Q_eng"], Q_eng_peak_note=peak["size_note"], P_fus_at_max=top["P_fus"], P_net_at_max=top["P_net"],
               overnight_at_max=top["overnight"],
               per_kWe_at_max=top["overnight"] * 1e3 / top["P_net"] if top["P_net"] > 0 else None)
    if x1 is not None:
        out.update(Q1_size=x1, Q1_P_fus=r1["P_fus"], Q1_P_gross=r1["P_gross"], Q1_Q_eng=r1["Q_eng"],
                   Q1_P_net=r1["P_net"], Q1_overnight=r1["overnight"],
                   Q1_note=r1["size_note"], Q1_groups=r1["cost"]["groups"], Q1_H_rel=r1.get("H_rel"))
    if x50 is not None:
        out.update(N50_size=x50, N50_P_fus=r50["P_fus"], N50_Q_eng=r50["Q_eng"], N50_P_net=r50["P_net"],
                   N50_overnight=r50["overnight"], N50_per_kWe=r50["overnight"] * 1e3 / r50["P_net"],
                   N50_note=r50["size_note"], N50_groups=r50["cost"]["groups"])
    return out


def fixed_floor():
    """Plant accounts with zero island at P_fus -> 1 MW: the cost no small unit can avoid."""
    p = params("tokamak")
    rows = {}
    for name, fuel, sc in (("DT, superconducting", Fuel.DT, True), ("DT, no magnets", Fuel.DT, False),
                           ("D-He3, superconducting", Fuel.DHE3, True)):
        led = dict(P_fus=1.0, P_th=1.3, P_gross=0.5, P_et=0.5)
        c = plant_accounts(p, led, {}, fuel=fuel, sc=sc, P_cryo=1.0 if sc else 0.0)
        rows[name] = dict(overnight=c["overnight"], accounts=c["accounts"])
    return rows


# ----------------------------------------------------------------------------- benchmark
def costingfe_arc(rebco, net=270.0):
    inputs = dict(R0=3.3, elon=1.84, B=9.2, p_input=25.0, eta_th=0.40, net_electric_mw=net, availability=0.85,
                  lifetime_yr=30, n_mod=1, construction_time_yr=6.0, interest_rate=0.07, inflation_rate=0.0245,
                  noak=False, blanket_form="molten_salt", blanket_fill="flibe", plasma_t=1.13, blanket_t=0.5,
                  ht_shield_t=0.2, structure_t=0.2, vessel_t=0.2, mn=1.1, eta_p=0.5, eta_couple=0.8333,
                  eta_de=0.85, f_sub=0.03, f_dec=0.0, p_coils=1.0, p_cool=13.7, p_pump=1.0, p_trit=10.0,
                  p_house=4.0, p_cryo=0.5)
    cc = dataclasses.replace(CC, conductor_cost_rebco=rebco)
    m = CostModel(concept=ConfinementConcept.TOKAMAK, fuel=Fuel.DT, costing_constants=cc)
    r = m.forward(**inputs)
    c = r.costs
    tot, idc = float(c.total_capital), float(c.cas60)
    return dict(overnight=tot - idc, total_capital=tot, P_fus=float(r.power_table.p_fus),
                P_net=float(r.power_table.p_net), cas22=float(c.cas22))


def benchmark():
    rows = []
    for rebco in (50.0, 100.0, 200.0):
        p = params("tokamak", {"rebco": rebco})
        for mk in (plant._arc2015, plant._arc2026):
            ref = mk()
            r = tok_point(ref["op"], ref["phys"], p)
            rows.append(dict(case=f"this model, {ref['op'].name}", rebco=rebco, P_fus=ref["op"].P_fus,
                             P_net=r["P_net"], Q_eng=r["Q_eng"], overnight=r["overnight"],
                             per_kWe=r["overnight"] * 1e3 / r["P_net"], plant_py_overnight=r["plant_py_overnight"],
                             groups=r["cost"]["groups"]))
        cf = costingfe_arc(rebco)
        rows.append(dict(case="1costingfe forward, ARC inputs (270 MWe)", rebco=rebco, P_fus=cf["P_fus"],
                         P_net=cf["P_net"], overnight=cf["overnight"], per_kWe=cf["overnight"] * 1e3 / cf["P_net"],
                         total_capital=cf["total_capital"], cas22=cf["cas22"]))
    # like-for-like for the Woodruff row: the same 1costingfe forward model at that row's net power
    for rebco in (50.0, 100.0):
        cf = costingfe_arc(rebco, net=636.75)
        rows.append(dict(case="1costingfe forward, ARC inputs at 636.75 MWe", rebco=rebco, P_fus=cf["P_fus"],
                         P_net=cf["P_net"], overnight=cf["overnight"], per_kWe=cf["overnight"] * 1e3 / cf["P_net"],
                         total_capital=cf["total_capital"], cas22=cf["cas22"]))
    ref = plant._arc2015()
    L = plant.power_ledger(ref["op"], plant.Assumptions(**ref["phys"]))
    fab = plant.cost(ref["op"], L, plant.CostAssumptions(basis="fabricated"))
    core_fab = sum(v for k, v in fab["accounts"].items() if k.startswith("22.01"))
    fabricated = dict(case="plant.py ARC 2015, 'fabricated' basis (ARC Table 11 unit prices), REBCO 50",
                      overnight=fab["overnight"], core_22_01=core_fab, P_net=L["P_net"])
    grid_rows = []
    for rebco in (35.0, 50.0, 100.0):
        for k in (2.0, 3.0, 4.5):
            ref = plant._arc2026()
            r = tok_point(ref["op"], ref["phys"], params("tokamak", {"rebco": rebco, "k_coil": k}))
            grid_rows.append(dict(rebco=rebco, k_coil=k, overnight=r["overnight"], P_net=r["P_net"],
                                  coils=r["cost"]["accounts"]["22.01 TF coils"] + r["cost"]["accounts"]["22.01 CS and PF coils"]))
    pub = [
        dict(case="CFS ARC Virginia, county official [X]", P_net=400.0, overnight_lo=2500.0, overnight_hi=3000.0,
             source="CFS_VA"),
        dict(case="Woodruff 2026, 1costingfe Section 8 generic worked example, 1290 MW fusion [X]", P_net=636.75,
             overnight_lo=2173.0, overnight_hi=2173.0, source="WOODRUFF26",
             note="total capital cost; not ARC-class; compare with the 1costingfe forward run at 636.75 MWe"),
        dict(case="Sorbom 2015 Table 11, fabricated core only, 2014$ x CPI [X]", P_net=190.0,
             overnight_lo=5560.0 * plant.CPI_2014_2024, overnight_hi=5560.0 * plant.CPI_2014_2024, source="ARC1",
             note="fusion core only"),
        dict(case="ARPA-E/Bechtel 2017: $2-6/W at 1 GWe, 0.55 scaling to 150 MWe [X]", P_net=150.0,
             overnight_lo=2.0 * 1000 * (150 / 1000) ** 0.55, overnight_hi=6.0 * 1000 * (150 / 1000) ** 0.55,
             source="ARPAE17"),
    ]
    return dict(model=rows, published=pub, arc2026_coil_grid=grid_rows, plant_py_fabricated=fabricated)


# ----------------------------------------------------------------------------- tornado
def tornado(key):
    base = summarise(key, params(key))
    rows = []
    for name, (c0, lo, hi, tag, src, note) in {**COMMON, **CONCEPT_INPUTS[key]}.items():
        if lo == hi:
            continue
        rec = dict(input=name, central=c0, low=lo, high=hi, tag=tag)
        for side, v in (("low", lo), ("high", hi)):
            s = summarise(key, params(key, {name: v}))
            rec[f"{side}_Q_at_max"] = s["Q_eng_at_max"]
            rec[f"{side}_Q1_P_fus"] = s.get("Q1_P_fus")
            rec[f"{side}_Q1_overnight"] = s.get("Q1_overnight")
            rec[f"{side}_N50_overnight"] = s.get("N50_overnight")
        a, b = rec["low_Q1_overnight"], rec["high_Q1_overnight"]
        ref = base.get("Q1_overnight")
        if a is None or b is None or ref is None:
            rec["swing"] = math.inf
        else:
            rec["swing"] = abs(a - b)
        rows.append(rec)
    rows.sort(key=lambda r: -r["swing"])
    return rows


THRESH = {"sfs": ("r", "Y", "E_drv"), "mirror": ("p_f", "P_in"), "liquidline": ("f2D", "E_s"), "magfuse": ("G",),
          "uvfi": ("E_L", "eta_d", "Y"), "steadymag": ("G", "eta_L"), "qi_stellarator": ("h",), "dhe3_st": ("h",)}


def thresholds(key):
    """Value of one input (others central) at which the best unit in range just reaches Q_eng = 1."""
    out = {}
    for name in THRESH.get(key, ()):
        c0, lo, hi = CONCEPT_INPUTS[key][name][:3]
        f = lambda v: summarise(key, params(key, {name: v}))["Q_eng_at_max"] - 1.0  # noqa: E731
        a, b = lo * 0.5, (min(1.0, hi * 2.0) if name in ("r", "f2D", "eta_d", "eta_L") else hi * 2.0)
        if f(a) * f(b) > 0:
            out[name] = None
            continue
        for _ in range(40):
            m = 0.5 * (a + b)
            if f(a) * f(m) <= 0:
                b = m
            else:
                a = m
        out[name] = 0.5 * (a + b)
    return out


# ----------------------------------------------------------------------------- main
def scan_rows(key, n=60):
    fn, lo, _, label, _ = CONCEPTS[key]
    p = params(key)
    hi = concept_hi(key, p)
    rows = []
    for x in grid(lo, hi, n):
        r = fn(x, p)
        if r is None:
            continue
        g = r["cost"]["groups"]
        rows.append(dict(concept=key, size=round(x, 5), P_fus=round(r["P_fus"], 3), P_gross=round(r["P_gross"], 3),
                         P_recirc=round(r["P_recirc"], 3), P_net=round(r["P_net"], 3), Q_eng=round(r["Q_eng"], 4),
                         overnight=round(r["overnight"], 1), core=round(g["core"], 1), plant_22=round(g["plant_22"], 1),
                         buildings=round(g["buildings"], 1), bop=round(g["bop"], 1), other=round(g["other"], 1),
                         H_rel=round(r.get("H_rel", float("nan")), 3), note=r["size_note"]))
    return rows


def pulse_q(key, p):
    """Pulse-only gain (no fixed loads) and the large-size limit with fixed loads."""
    fn, lo, _, _, _ = CONCEPTS[key]
    hi = concept_hi(key, p)
    big = fn(hi if key in ("liquidline", "magfuse", "uvfi", "steadymag") + FLOORS else hi * 50, p)
    return big["Q_eng"]


R2M_SNAP = HERE / "inputs" / "r2_mirror_pareto.csv"
R2M_SRC = REPO / "research/novel/r2/centrifugal-mirror/results/ledger_points_bh_O.csv.gz"


def refresh_r2_mirror():
    """Copy the Pareto front (fusion MW per m vs Q_p) of the r2 centrifugal-mirror scan into inputs/.
    The scan column is 20 m long (that track's scan.py LENGTH), so per-metre values are row / 20 m."""
    import gzip
    rows = list(csv.DictReader(gzip.open(R2M_SRC, "rt")))
    out = []
    for vmax in (3.0e6, 5.0e6):
        pts = []
        for r in rows:
            if float(r["V"]) > vmax + 1 or r["qlim_Q_p"] in ("", "nan"):
                continue
            pts.append(dict(Vmax_MV=vmax / 1e6, V_MV=float(r["V"]) / 1e6, p_f=float(r["qlim_P_fus"]) / 20e6,
                            P_in=float(r["qlim_P_drive"]) / 20e6, P_DEC=float(r["qlim_P_DEC"]) / 20e6,
                            Q_p=float(r["qlim_Q_p"]), Q_eng_r2=float(r["qlim_Q_eng"]), Mach=float(r["Mach"])))
        pts = [p for p in pts if p["Q_p"] > 1.0]
        par = [p for p in pts if not any(q["p_f"] >= p["p_f"] and q["Q_p"] >= p["Q_p"] and q is not p for q in pts)]
        out += sorted(par, key=lambda p: p["p_f"])
    R2M_SNAP.parent.mkdir(exist_ok=True)
    with open(R2M_SNAP, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)


N_MOD_MAX = 12  # module-count search range; adverse combos need up to ~10 short modules to reach 50 MWe


def mirror_r2(over=None, vmaxes=(3.0, 5.0)):
    """Centrifugal mirror with fusion, drive and CIV+insulator power per module from the r2 MCTrans++ length scan
    (DEC still excluded). Each module is limited in length by the end heat flux q_max; longer plants are built
    from several modules, each with its own throat coils, end dumps and 5 MV insulator stack.
    For each Pareto point the cheapest Q_eng = 1 unit is found; the cheapest over points is kept."""
    pts = list(csv.DictReader(open(R2M_SNAP)))
    curves = load_mirror_curves()
    res = {}
    for vmax in vmaxes:
        best1, best50, tried = None, None, []
        for pt in pts:
            if abs(float(pt["Vmax_MV"]) - vmax) > 1e-6:
                continue
            pf, pin = float(pt["p_f"]), float(pt["P_in"])
            cur = curves[(round(vmax, 3), round(pf, 4))]
            q = int(round((over or {}).get("q_max", CONCEPT_INPUTS["mirror"]["q_max"][0])))
            lmax = cur[q][-1][0]
            # the module count is a design choice: search each n separately (each module <= lmax), keep the cheapest
            for n in range(1, N_MOD_MAX + 1):
                s = summarise("mirror", params("mirror", dict(over or {}, p_f=pf, P_in=pin, curve=cur, n_fix=n,
                                                              L_max=n * lmax)))
                rec = dict(V_MV=float(pt["V_MV"]), p_f=pf, P_in=pin, Q_p=float(pt["Q_p"]), n_mod=n, l_mod_max=lmax,
                           Q_eng_at_max=s["Q_eng_at_max"], Q_eng_peak=s["Q_eng_peak"],
                           Q1_size=s.get("Q1_size"), Q1_P_fus=s.get("Q1_P_fus"), Q1_overnight=s.get("Q1_overnight"),
                           N50_size=s.get("N50_size"), N50_overnight=s.get("N50_overnight"))
                tried.append(rec)
                if s.get("Q1_overnight") is not None and (best1 is None or s["Q1_overnight"] < best1[1]["Q1_overnight"]):
                    best1 = (rec, s)
                if s.get("N50_overnight") is not None and (best50 is None or
                                                           s["N50_overnight"] < best50[1]["N50_overnight"]):
                    best50 = (rec, s)
        out = dict(concept=f"mirror_r2_{vmax:.0f}MV",
                   label=f"Centrifugal mirror, r2 MCTrans++ physics, V <= {vmax:.0f} MV (DEC excluded)",
                   points=tried, Q_eng_at_max=max(t["Q_eng_peak"] for t in tried),
                   Q_eng_peak=max(t["Q_eng_peak"] for t in tried))
        if best1:
            r, s = best1
            out.update({k: s[k] for k in s if k.startswith("Q1_")})
            out["Q1_note"] = f"{s['Q1_note']}, {r['V_MV']:.0f} MV, p_f(20 m) {r['p_f']:.2f} MW/m, Q_p {r['Q_p']:.2f}"
        if best50:
            r, s = best50
            out.update({k: s[k] for k in s if k.startswith("N50_")})
            out["N50_note"] = f"{s['N50_note']}, {r['V_MV']:.0f} MV, p_f(20 m) {r['p_f']:.2f} MW/m, Q_p {r['Q_p']:.2f}"
        res[f"mirror_r2_{vmax:.0f}MV"] = out
    return res


ANCHOR = {"rebco": 35.0, "k_coil": 2.0}
N50_SKIP = ("p_f", "P_in", "L_mod")


def mirror_n50_ratio(over):
    """5 MV r2 mirror N50 cost over the H <= 1.3 tokamak N50 cost, both with the same overrides."""
    m = mirror_r2(over, vmaxes=(5.0,))["mirror_r2_5MV"]
    b = summarise("tokamak", params("tokamak", dict(over, H_cap=1.3)))
    n50, b50 = m.get("N50_overnight"), b.get("N50_overnight")
    return dict(N50=n50, base_N50=b50, ratio=None if n50 is None or b50 is None else n50 / b50,
                note=m.get("N50_note"))


def tornado_n50():
    """Tornado on the decisive number (review issue 6): 5 MV mirror N50 / H <= 1.3 tokamak N50, both worlds.
    Inputs in COMMON move the baseline too. Inputs pinned by the world override are not scanned."""
    out = {}
    for world, wo in (("central", {}), ("anchored", ANCHOR)):
        base = mirror_n50_ratio(dict(wo))
        rows, adv_m, adv_all = [], {}, {}
        for name, (c0, lo, hi, tag, src, note) in {**COMMON, **CONCEPT_INPUTS["mirror"]}.items():
            if name in N50_SKIP or name in wo or lo == hi:
                continue
            rec = dict(world=world, input=name, central=c0, low=lo, high=hi, tag=tag, moves_baseline=name in COMMON)
            for side, v in (("low", lo), ("high", hi)):
                r = mirror_n50_ratio(dict(wo, **{name: v}))
                rec[f"{side}_N50"], rec[f"{side}_base_N50"], rec[f"{side}_ratio"] = r["N50"], r["base_N50"], r["ratio"]
            worse = "low" if (rec["low_ratio"] or math.inf) > (rec["high_ratio"] or math.inf) else "high"
            rec["adverse_side"] = worse
            rec["swing"] = abs((rec["low_ratio"] or math.inf) - (rec["high_ratio"] or math.inf))
            rows.append(rec)
            adv_all[name] = rec[worse]
            if name not in COMMON:
                adv_m[name] = rec[worse]
        rows.sort(key=lambda r: -r["swing"])
        out[world] = dict(base=base, rows=rows,
                          all_mirror_adverse=dict(mirror_n50_ratio(dict(wo, **adv_m)), set=adv_m),
                          all_adverse=dict(mirror_n50_ratio(dict(wo, **adv_all)), set=adv_all))
    return out


T_BUILD_OLD = {"sfs": 4.0, "mirror": 5.0, "uvfi": 5.0, "steadymag": 5.0, "qi_stellarator": 8.0}


def t_build_check():
    """Review issue 5: the r2 first pass used a different construction time per concept. This reruns that
    choice against the uniform T_build so the effect on the verdict numbers is on record."""
    rows = {}
    for world, wo in (("central", {}), ("anchored", ANCHOR)):
        b = summarise("tokamak", params("tokamak", dict(wo, H_cap=1.3)))
        for key in CONCEPTS:
            if key == "tokamak":
                continue
            tb = T_BUILD_OLD.get(key, 6.0)
            u = summarise(key, params(key, wo))
            o = summarise(key, params(key, dict(wo, T_build=tb)))
            rows[f"{world}/{key}"] = dict(T_build_old=tb, Q1_uniform=u.get("Q1_overnight"), Q1_old=o.get("Q1_overnight"),
                                          N50_uniform=u.get("N50_overnight"), N50_old=o.get("N50_overnight"),
                                          base_N50=b.get("N50_overnight"))
        for wv in (5.0,):
            u = mirror_r2(wo, vmaxes=(wv,))[f"mirror_r2_{wv:.0f}MV"]
            o = mirror_r2(dict(wo, T_build=5.0), vmaxes=(wv,))[f"mirror_r2_{wv:.0f}MV"]
            rows[f"{world}/mirror_r2_{wv:.0f}MV"] = dict(T_build_old=5.0, Q1_uniform=u.get("Q1_overnight"),
                                                         Q1_old=o.get("Q1_overnight"),
                                                         N50_uniform=u.get("N50_overnight"),
                                                         N50_old=o.get("N50_overnight"), base_N50=b.get("N50_overnight"))
    return rows


def floor_source_check():
    """Recompute the floors' source Q_eng from the sibling tracks' own JSON (when present) as a consistency check
    on the hard-coded h values, and give this track's Q_eng for the same machine."""
    out = {}
    qi = REPO / "research/novel/r2/recent-results/results/astra_b.json"
    if qi.exists():
        rows = json.load(open(qi))["stellaris_scale"]["rows"]
        out["qi_source_rows"] = [{k: r.get(k) for k in r if not isinstance(r.get(k), (list, dict))} for r in rows]
    dh = REPO / "research/novel/r2/hot-ion-dhe3/results/dhe3_summary.json"
    if dh.exists():
        out["dhe3_source_rows"] = json.load(open(dh)).get("by_H_max")
    for key in FLOORS:
        p = params(key)
        r = CONCEPTS[key][0](p["P_max"], p)
        out[f"{key}_this_ledger_at_source_size"] = dict(P_fus=r["P_fus"], Q_eng=r["Q_eng"], P_net=r["P_net"],
                                                        loads=r["loads"])
    return out


def main():
    if "--refresh-r2-mirror" in sys.argv or not R2M_SNAP.exists():
        refresh_r2_mirror()
    RES.mkdir(exist_ok=True)
    out = dict(sources=SOURCES, inputs=dict(common=COMMON, concepts=CONCEPT_INPUTS))
    out["benchmark"] = benchmark()
    out["fixed_floor"] = fixed_floor()
    summ, torn = {}, {}
    for key in CONCEPTS:
        p = params(key)
        s = summarise(key, p)
        s["Q_eng_large_limit"] = pulse_q(key, p)
        s["Q1_thresholds"] = thresholds(key)
        summ[key] = s
        torn[key] = tornado(key)
    # baseline variant: tokamak with confinement no better than ARC (H_rel <= 1.0 and 1.3)
    for cap in (1.0, 1.3):
        s = summarise("tokamak", params("tokamak", {"H_cap": cap}))
        s["label"] = f"ARC-class tokamak, confinement capped at {cap:.1f} x ARC's H"
        summ[f"tokamak_H{cap:.1f}"] = s
    # SFS driver life at the Q=1 unit
    s = summ["sfs"]
    if "Q1_size" in s:
        r = sfs(s["Q1_size"], params("sfs"))
        shots_per_yr = r["f"] * 0.8 * 3.156e7
        s["shots_per_year"] = shots_per_yr
        s["bank_life_yr"] = {"1e5 shots (AMPS capacitor, 100 kV)": 1e5 / shots_per_yr,
                             "1e8 shots": 1e8 / shots_per_yr, "1e9 shots": 1e9 / shots_per_yr}
    summ.update(mirror_r2())
    out["summary"], out["tornado"] = summ, torn
    # second cost world: coil prices anchored so that ARC 2026 lands nearer the published ~$3B (see benchmark)
    anch = {}
    for key in CONCEPTS:
        anch[key] = summarise(key, params(key, ANCHOR))
    for cap in (1.0, 1.3):
        anch[f"tokamak_H{cap:.1f}"] = summarise("tokamak", params("tokamak", dict(ANCHOR, H_cap=cap)))
    anch.update(mirror_r2(ANCHOR))
    out["summary_anchored"] = dict(overrides=ANCHOR, summary=anch)
    # scale-down comparison against the baseline (tokamak with H <= 1.3 x ARC)
    cmp_ = {}
    for world, S in (("plant.py coil prices", summ), ("anchored coil prices", anch)):
        b = S["tokamak_H1.3"]
        bu = S["tokamak"]      # uncapped tokamak: its Q1 unit really sits at Q_eng = 1 (the H <= 1.3 one does not)
        rows = {}
        for key, s in S.items():
            if key.startswith("tokamak"):
                continue
            q1 = s.get("Q1_overnight")
            n50 = s.get("N50_overnight")
            rows[key] = dict(Q1_overnight=q1, Q1_P_fus=s.get("Q1_P_fus"), base_Q1_overnight=b.get("Q1_overnight"),
                             base_Q1_P_fus=b.get("Q1_P_fus"), base_Q1_Q_eng=b.get("Q1_Q_eng"),
                             Q1_ratio=None if q1 is None else q1 / b["Q1_overnight"],
                             Q1_ratio_vs_uncapped=None if q1 is None else q1 / bu["Q1_overnight"],
                             N50_overnight=n50, base_N50_overnight=b.get("N50_overnight"),
                             N50_ratio=None if n50 is None else n50 / b["N50_overnight"],
                             floor_only=key in FLOORS)
        cmp_[world] = rows
    out["vs_baseline"] = cmp_
    out["tornado_n50_mirror_5MV"] = tn = tornado_n50()
    out["T_build_check"] = tb = t_build_check()
    out["floor_source_check"] = floor_source_check()
    (RES / "cost_scaling.json").write_text(json.dumps(out, indent=1, default=str))
    with open(RES / "tornado_n50.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["world", "input", "central", "low", "high", "moves_baseline", "N50_low", "N50_high",
                    "base_N50_low", "base_N50_high", "ratio_low", "ratio_high", "adverse_side"])
        for world, d in tn.items():
            w.writerow([world, "(central)", "", "", "", "", d["base"]["N50"], "", d["base"]["base_N50"], "",
                        d["base"]["ratio"], "", ""])
            for r in d["rows"]:
                w.writerow([world, r["input"], r["central"], r["low"], r["high"], r["moves_baseline"], r["low_N50"],
                            r["high_N50"], r["low_base_N50"], r["high_base_N50"], r["low_ratio"], r["high_ratio"],
                            r["adverse_side"]])
            for k in ("all_mirror_adverse", "all_adverse"):
                w.writerow([world, k, "", "", "", "", d[k]["N50"], "", d[k]["base_N50"], "", d[k]["ratio"], "", ""])
    with open(RES / "t_build_check.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["world/concept", "T_build_old", "Q1_uniform6", "Q1_old", "N50_uniform6", "N50_old", "base_N50"])
        for k, r in tb.items():
            w.writerow([k, r["T_build_old"], r["Q1_uniform"], r["Q1_old"], r["N50_uniform"], r["N50_old"], r["base_N50"]])
    rows = [r for key in CONCEPTS for r in scan_rows(key)]
    with open(RES / "scans.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(RES / "tornado.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["concept", "input", "central", "low", "high", "Q1_overnight_low", "Q1_overnight_high",
                    "Q1_P_fus_low", "Q1_P_fus_high", "Q_at_max_low", "Q_at_max_high", "N50_overnight_low",
                    "N50_overnight_high"])
        for key in CONCEPTS:
            for r in torn[key]:
                w.writerow([key, r["input"], r["central"], r["low"], r["high"], r["low_Q1_overnight"],
                            r["high_Q1_overnight"], r["low_Q1_P_fus"], r["high_Q1_P_fus"], r["low_Q_at_max"],
                            r["high_Q_at_max"], r["low_N50_overnight"], r["high_N50_overnight"]])
    with open(RES / "summary.csv", "w", newline="") as fh:
        keys = ["concept", "Q_eng_large_limit", "Q_eng_at_max", "P_fus_at_max", "Q1_P_fus", "Q1_Q_eng", "Q1_P_net",
                "Q1_overnight", "Q1_note", "N50_P_fus", "N50_Q_eng", "N50_overnight", "N50_per_kWe", "N50_note"]
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for k, s in summ.items():
            w.writerow({kk: s.get(kk) for kk in keys} | {"concept": k})
    # console digest
    print("== benchmark")
    for r in out["benchmark"]["model"]:
        print(f"  {r['case']:45s} rebco {r['rebco']:5.0f}  P_net {r['P_net']:7.1f}  overnight {r['overnight']:7.0f} M$"
              f"  {r['per_kWe']:7.0f} $/kWe" + (f"  plant.py {r['plant_py_overnight']:.0f}" if 'plant_py_overnight' in r else ""))
    print("== ARC 2026 coil grid")
    for r in out["benchmark"]["arc2026_coil_grid"]:
        print(f"  rebco {r['rebco']:5.0f} k_coil {r['k_coil']:.1f}  overnight {r['overnight']:7.0f}  coils {r['coils']:6.0f}")
    print("== fixed floor")
    for k, v in out["fixed_floor"].items():
        print(f"  {k:28s} {v['overnight']:7.0f} M$")
    def f(x, fmt=".0f"):
        return "-" if x is None else format(x, fmt)

    print("== minimum units  (Q1: smallest unit with Q_eng >= 1; N50: smallest with 50 MWe net)")
    for k, s in summ.items():
        print(f"  {k:16s} Qmax {f(s.get('Q_eng_at_max'), '.3f')}  Q1 {f(s.get('Q1_overnight')):>5} M$ "
              f"(P_fus {f(s.get('Q1_P_fus'), '.0f')} MW, Q {f(s.get('Q1_Q_eng'), '.2f')}, "
              f"net {f(s.get('Q1_P_net'), '.1f')} MWe)  N50 {f(s.get('N50_overnight')):>5} M$  {s.get('Q1_note', '')}")
        if s.get("N50_note"):
            print(f"  {'':16s} N50 unit: {s['N50_note']}")
    print("== vs baseline (H<=1.3)")
    for w, rows in cmp_.items():
        for k, r in rows.items():
            print(f"  {w:22s} {k:15s} Q1 ratio {f(r['Q1_ratio'], '.3f')}  vs uncapped {f(r['Q1_ratio_vs_uncapped'], '.3f')}"
                  f"  N50 ratio {f(r['N50_ratio'], '.3f')}{'  (floor)' if r['floor_only'] else ''}")
    print("== N50 tornado, 5 MV mirror / H<=1.3 tokamak")
    for world, d in tn.items():
        print(f"  {world}: central ratio {d['base']['ratio']:.3f} ({d['base']['note']})")
        for r in d["rows"]:
            print(f"    {r['input']:12s} {r['low']:>8} -> {f(r['low_ratio'], '.3f')}   "
                  f"{r['high']:>8} -> {f(r['high_ratio'], '.3f')}")
        for k in ("all_mirror_adverse", "all_adverse"):
            print(f"    {k:20s} ratio {f(d[k]['ratio'], '.3f')}  ({d[k]['note'] or 'no 50 MWe unit'})")
    print("== T_build check (uniform 6 yr vs old per-concept)")
    for k, r in tb.items():
        print(f"  {k:32s} T_old {r['T_build_old']}  Q1 {f(r['Q1_uniform'])} -> {f(r['Q1_old'])}  "
              f"N50 {f(r['N50_uniform'])} -> {f(r['N50_old'])}")

if __name__ == "__main__":
    main()
