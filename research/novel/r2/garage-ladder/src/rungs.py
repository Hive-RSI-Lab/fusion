"""Rung registry: neutron source terms and campaign plans, read from the physics results.

Every source term is a [lo, nominal, hi] triple. 'steady' rungs give n/s, 'pulsed' rungs give n/shot.
Campaign sizes are assumptions [A] with the scanned range given next to them.
"""
import numpy as np
from common import rjson

S_CAP_STEADY = 1.0e6   # n/s operating rule for every steady D2 rung (fusor/safety.md design case) [A]


def gmean(a, b):
    return float(np.sqrt(a * b))


def registry():
    dd = rjson("ddphys.json")
    pn = rjson("pinch.json")
    r1 = dd["r1_at_40kV_10mA"]
    p10, p90 = r1["p10_p90_n_per_s"]
    r3a = pn["r3a"]["Y_range_at_30kV"]
    r3b = pn["r3b"]["Y_range"]
    r4lo = pn["r4"]["Y_100kA_range"][0]
    r4hi = pn["r4"]["Y_150kA_range"][1]
    r4nom = pn["r4"]["Y_100kA_n4.9"]
    R = {
        "R0": {"name": "existing fusor as calibration source", "mode": "steady", "gas": "D2",
               "S": [1e4, 1e5, 1e6], "S_src": "fusor/safety.md planning range [M/X]",
               "campaign": {"hours": [10, 20, 50]}, "P_in_W": [400, 600, 800]},
        "R1": {"name": "Ti/Pd target diode on the fusor HV", "mode": "steady", "gas": "D2",
               "S": [p10, min(r1["nominal_n_per_s"], S_CAP_STEADY), min(p90, S_CAP_STEADY)],
               "S_uncapped": [p10, r1["nominal_n_per_s"], p90], "S_src": "ddphys.json p10/median/p90 at 40 kV 10 mA, capped at 1e6 n/s",
               "campaign": {"hours": [5, 10, 30]}, "P_in_W": [400, 400, 400]},
        "R2": {"name": "ring-back bank on a dummy inductor", "mode": "none", "gas": "none"},
        "R3a": {"name": "PF-400J replica DPF", "mode": "pulsed", "gas": "D2",
                "S": [r3a[0], gmean(*r3a), r3a[1]], "S_src": "pinch.json r3a",
                "campaign": {"shots": [100, 300, 1000]}, "E_shot_J": pn["r3a"]["E_J_at_30kV"]},
        "R3b": {"name": "long-anode DPF on the shared 195 uF bank", "mode": "pulsed", "gas": "D2",
                "S": [r3b[0], gmean(*r3b), r3b[1]], "S_src": "pinch.json r3b",
                "campaign": {"shots": [100, 300, 1000]}, "E_shot_J": 3510.0},
        "R4": {"name": "SFS micro-pinch 100-150 kA (He, H2, then D2)", "mode": "pulsed", "gas": "D2",
               "S": [r4lo, r4nom, r4hi], "S_src": "pinch.json r4 (100 kA low end, n=4.9 nominal, 150 kA high end)",
               "campaign": {"shots": [200, 500, 1000]}, "E_shot_J": 1000 * float(np.mean(pn["r4"]["E_kJ_range"]))},
        "R5": {"name": "NdFeB ring mirror on the demos chamber", "mode": "none", "gas": "H2/He/Ar"},
        "Orbitron": {"name": "orbitron IEC", "mode": "steady", "gas": "D2", "S": [1e4, 1e5, 1e6],
                     "S_src": "assumed same envelope as the fusor [A]", "campaign": {"hours": [10, 20, 50]},
                     "P_in_W": [400, 600, 800]},
    }
    return R
