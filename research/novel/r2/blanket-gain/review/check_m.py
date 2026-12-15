"""Independent reviewer check of the decisive number: M_bb and TBR of the
FLiBe (Li-6 90 %) + 20 cm Be sphere (track case flibe90_bz100_Be20,
published M_bb 1.593, TBR 1.236).

Written from the README's model description only (no import of src/).
M is computed two ways:
  (a) KERMA: OpenMC 'heating' score summed over armour, FW, Be, breeder, back plate
  (b) Q-value energy balance, independent of the KERMA data:
        E_bb = 14.06 MeV + sum_cells_bb sum_nuc sum_MT R(MT) * Q(MT)
               - net (n + photon) energy current through the back/shield interface
      Q = ground-state Q-value of each non-elastic channel (level gammas are
      transported, so they return their energy). Li-6 / Li-7 pseudo-level
      breakup (no gamma) gets the three-body breakup Q.
Usage: check_m.py PARTICLES BATCHES  -> review/check_m.json"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import openmc
import openmc.data

PARTS = int(sys.argv[1]) if len(sys.argv) > 1 else 50000
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 6
HERE = Path(__file__).resolve().parent
WD = Path(os.environ["TMPDIR"]) / "a8917-r2-blanket-gain-review" / "check_m"
WD.mkdir(parents=True, exist_ok=True)
E_N = 14.06


def el_mat(name, parts, rho, frac="wo"):
    m = openmc.Material(name=name)
    for el, x, *kw in parts:
        m.add_element(el, x, frac, **(kw[0] if kw else {}))
    m.set_density("g/cm3", rho)
    return m


EUROFER = [("Fe", 88.97), ("Cr", 9.0), ("W", 1.1), ("Mn", 0.4), ("V", 0.2), ("Ta", 0.12),
           ("C", 0.11), ("N", 0.03), ("Si", 0.05), ("O", 0.02)]
w = el_mat("W", [("W", 1.0)], 19.3, "ao")
fw = el_mat("fw", EUROFER, 7.8 * 0.75)
back = el_mat("back", EUROFER, 7.8 * 0.5)
steel = el_mat("steel", EUROFER, 7.8)
water = el_mat("water", [("H", 2.0), ("O", 1.0)], 0.75, "ao")
shield = openmc.Material.mix_materials([steel, water], [0.6, 0.4], "vo", name="shield")
be = el_mat("be", [("Be", 1.0)], 1.85 * 0.9, "ao")
li = {"enrichment": 90.0, "enrichment_target": "Li6", "enrichment_type": "ao"}
flibe = el_mat("flibe", [("Li", 2.0, li), ("Be", 1.0), ("F", 4.0)], 2.413 - 4.884e-4 * 900, "ao")
bz = openmc.Material.mix_materials([flibe, steel], [0.95, 0.05], "vo", name="bz")

layers = [("armour", w, 0.2), ("fw", fw, 2.0), ("be", be, 20.0), ("bz", bz, 100.0),
          ("back", back, 5.0), ("shield", shield, 30.0)]
R = [500.0]
for _, _, t in layers:
    R.append(R[-1] + t)
S = [openmc.Sphere(r=r) for r in R]
S[-1].boundary_type = "vacuum"
cells = [openmc.Cell(name="void", region=-S[0])]
for k, (n, m, _) in enumerate(layers):
    cells.append(openmc.Cell(name=n, fill=m, region=+S[k] & -S[k + 1]))
model = openmc.Model(geometry=openmc.Geometry(openmc.Universe(cells=cells)))
st = openmc.Settings()
st.run_mode = "fixed source"
st.particles, st.batches = PARTS, BATCH
st.photon_transport = True
st.source = openmc.IndependentSource(space=openmc.stats.Point(), angle=openmc.stats.Isotropic(),
                                     energy=openmc.stats.Discrete([E_N * 1e6], [1.0]))
st.temperature = {"method": "nearest", "tolerance": 1000.0, "default": 600.0}
st.output = {"tallies": False, "summary": False}
model.settings = st

mats = [m for _, m, _ in layers]
nucs = sorted({n for m in mats for n in m.get_nuclides()})
MTS = [4, 16, 17, 22, 24, 25, 28, 32, 33, 34, 37, 41, 51, 57, 102, 103, 104, 105, 106, 107, 111]
mcells = cells[1:]
t_heat = openmc.Tally(name="heat")
t_heat.filters = [openmc.CellFilter(mcells)]
t_heat.scores = ["heating", "H3-production"]
t_rx = openmc.Tally(name="rx")
t_rx.filters = [openmc.CellFilter(mcells)]
t_rx.nuclides = nucs
t_rx.scores = [str(m) for m in MTS] + ["H3-production"]
eb = np.logspace(-5, np.log10(2.0e7), 3001)
t_j = openmc.Tally(name="cur")
t_j.filters = [openmc.SurfaceFilter([S[0], S[5], S[6]]), openmc.ParticleFilter(["neutron", "photon"]),
               openmc.EnergyFilter(eb)]
t_j.scores = ["current"]
model.tallies = openmc.Tallies([t_heat, t_rx, t_j])

# ---- Q-values from the library (ground state of each channel) ----
xs = os.environ["OPENMC_CROSS_SECTIONS"]
paths = {l.get("materials"): os.path.join(os.path.dirname(xs), l.get("path"))
         for l in ET.parse(xs).getroot().findall("library")}
PARTIAL0 = {103: 600, 104: 650, 105: 700, 106: 750, 107: 800, 16: 875}
Q = {}
for n in nucs:
    d = openmc.data.IncidentNeutron.from_hdf5(paths[n])
    for mt in MTS:
        if mt in (4, 51, 57):
            continue
        q = 0.0
        if mt in d.reactions and (not d.reactions[mt].redundant or d.reactions[mt].q_value != 0.0):
            q = d.reactions[mt].q_value
        if (q == 0.0 or (mt in d.reactions and d.reactions[mt].redundant)) and PARTIAL0.get(mt) in d.reactions:
            q = d.reactions[PARTIAL0[mt]].q_value
        Q[(n, mt)] = q * 1e-6
# three-body breakup (no gamma): Li-6 -> n + d + a (Q -1.474), Li-7 -> n + t + a (Q -2.467)
Q_BREAK = {"Li6": -1.4743, "Li7": -2.4676}

NAME2MT = {v: str(k) for k, v in openmc.data.reaction.REACTION_NAME.items()}


def norm(sc):
    sc = str(sc)
    if sc in ("(n,Xt)", "H3-production"):
        return "H3-production"
    return NAME2MT.get(sc, sc) if sc.startswith("(") else sc


sp_path = model.run(cwd=str(WD), threads=4, output=False)
out = {"particles": PARTS * BATCH}
with openmc.StatePoint(sp_path) as sp:
    id2n = {c.id: c.name for c in mcells}
    h = sp.get_tally(name="heat").get_pandas_dataframe()
    heat = {id2n[int(r["cell"])]: {} for _, r in h.iterrows()}
    for _, r in h.iterrows():
        heat[id2n[int(r["cell"])]][norm(r["score"])] = (float(r["mean"]), float(r["std. dev."]))
    rx = sp.get_tally(name="rx").get_pandas_dataframe()
    jt = sp.get_tally(name="cur")
    jm = jt.mean.reshape(3, 2, len(eb) - 1)   # surface, particle, energy
    js = jt.std_dev.reshape(3, 2, len(eb) - 1)
emid = np.sqrt(eb[:-1] * eb[1:]) * 1e-6
cur = {}
for i, s in enumerate(("r0_in", "back_shield", "outer")):
    for j, p in enumerate(("n", "g")):
        cur[f"{s}_{p}_MeV"] = float((jm[i, j] * emid).sum())
        cur[f"{s}_{p}_count"] = float(jm[i, j].sum())
out["current"] = cur
BB = ("armour", "fw", "be", "bz", "back")
rate = {}
for _, r in rx.iterrows():
    rate[(id2n[int(r["cell"])], r["nuclide"], norm(r["score"]))] = float(r["mean"])
qsum = {c: 0.0 for c in heat}
contrib = {}
for (c, n, sc), v in rate.items():
    if sc in ("H3-production",):
        continue
    mt = int(sc) if sc.isdigit() else None
    if mt is None:
        continue
    if mt in (4, 51, 57):
        continue
    q = Q.get((n, mt), 0.0)
    qsum[c] += v * q
    contrib[(n, mt)] = contrib.get((n, mt), 0.0) + (v * q if c in BB else 0.0)
# Li breakup pseudo-levels: MT4 - real gamma levels (Li-7 MT51 at 0.478; Li-6 MT57 at 3.56)
for c in heat:
    for n, gam in (("Li6", "57"), ("Li7", "51")):
        b = rate.get((c, n, "4"), 0.0) - rate.get((c, n, gam), 0.0)
        qsum[c] += b * Q_BREAK[n]
        if c in BB:
            contrib[(n, "breakup")] = contrib.get((n, "breakup"), 0.0) + b * Q_BREAK[n]
k_bb = sum(heat[c]["heating"][0] for c in BB) * 1e-6
k_all = sum(heat[c]["heating"][0] for c in heat) * 1e-6
k_bb_sd = np.sqrt(sum(heat[c]["heating"][1] ** 2 for c in BB)) * 1e-6
tbr = sum(heat[c]["H3-production"][0] for c in heat)
# net current through a sphere is positive outward
q_bb = E_N + sum(qsum[c] for c in BB) - cur["back_shield_n_MeV"] - cur["back_shield_g_MeV"]
q_all = E_N + sum(qsum.values()) - cur["outer_n_MeV"] - cur["outer_g_MeV"]
out.update({
    "M_bb_kerma": k_bb / E_N, "M_bb_kerma_sd": k_bb_sd / E_N,
    "M_all_kerma": k_all / E_N,
    "M_bb_Qbalance": q_bb / E_N, "M_all_Qbalance": q_all / E_N,
    "TBR": tbr,
    "T6": sum(v for (c, n, s), v in rate.items() if n == "Li6" and s == "H3-production"),
    "T7": sum(v for (c, n, s), v in rate.items() if n == "Li7" and s == "H3-production"),
    "Be9_n2n": sum(v for (c, n, s), v in rate.items() if n == "Be9" and s == "16"),
    "capture_total": sum(v for (c, n, s), v in rate.items() if s == "102"),
    "heat_MeV_by_cell": {c: heat[c]["heating"][0] * 1e-6 for c in heat},
    "Q_contrib_bb_MeV_top": {f"{k[0]} {k[1]}": round(v, 4) for k, v in
                             sorted(contrib.items(), key=lambda x: -abs(x[1]))[:25]},
    "track_published": {"M_bb": 1.593, "TBR": 1.236, "n2n_Be": 1.193, "capture": 0.806},
})
(HERE / "check_m.json").write_text(json.dumps(out, indent=1))
for k in ("M_bb_kerma", "M_bb_kerma_sd", "M_bb_Qbalance", "M_all_kerma", "M_all_Qbalance",
          "TBR", "T6", "T7", "Be9_n2n", "capture_total"):
    print(k, round(out[k], 4))
print(json.dumps(cur, indent=0))
