"""Shared constants, source registry and result writers for the garage-ladder track.

Tags: [M] measured (quoted from source), [X] extrapolated/modelled by a source,
[N] new (computed here), [A] assumption (range scanned in code).
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
RES = os.path.join(TRACK, "results")
DATA = os.path.join(TRACK, "data")
BOM = os.path.join(TRACK, "bom")

E_CHG = 1.602176634e-19        # C
N_A = 6.02214076e23
MEV = 1.602176634e-13          # J
# D-D: two branches of ~equal probability; mean energy per reaction = (4.03 + 3.27)/2 MeV.
# One neutron per two reactions -> 7.3 MeV per neutron produced (both branches counted).
E_PER_NEUTRON_J = 7.30 * MEV   # J of fusion energy per D-D neutron [N, from Q-values]

# Fluence-to-ambient-dose-equivalent for 2.5 MeV neutrons, h*(10) = 416 pSv cm^2
# (as used in fusor/safety.md, interpolated from ICRP-74 via SAND2009-1144). [X]
HSTAR10_SV_CM2 = 416e-12

# Exchange rates, Bank of Canada 2026-12-14, as carried in fusor/BOM.csv (lab file, same day). [M via lab]
USD_CAD = 1.4428
GBP_CAD = 1.8554


def ensure():
    os.makedirs(RES, exist_ok=True)


def wjson(name, obj):
    ensure()
    p = os.path.join(RES, name)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=False, default=float)
    return p


def wcsv(name, rows, header=None):
    ensure()
    p = os.path.join(RES, name)
    if not rows:
        open(p, "w").close()
        return p
    header = header or list(rows[0].keys())
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in header})
    return p


def rjson(name):
    with open(os.path.join(RES, name)) as f:
        return json.load(f)
