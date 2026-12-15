"""SIDE STUDY post-processing (light, no transport): what the hybrid numbers
mean for a plant. Reads results/hybrid_fixed.csv. For each fuel:
  - heavy-metal and fissile inventory of the 15 cm fission zone on the pinch
    column (geometry constants from hybrid.py);
  - thermal power per MW of D-T fusion, (0.8 M + 0.2);
  - fusion power needed for a 1 GW_th plant;
  - a LOWER bound on the time to breed from eps = 0 up to the eps where
    k_eff = 0.90 / 0.95, at the eps = 0 fissile breeding rate (ignores the
    burn-up of the bred fissile, which only lengthens it), for D-T fusion
    power P_fus in a scanned range [A 10-300 MW];
  - fissile bred per year per 100 MW of fusion at eps = 0, in kg and in IAEA
    significant quantities (8 kg Pu or U-233);
  - SFS pinch Q_eng (r = 0, eta_th 0.4, eta_tr 0.9) at Q_d 3.5 and 1.27, and
    the Q_d needed for Q_eng = 1 (closed form of plant.sfs).
Writes results/hybrid_meaning.csv and results/hybrid_meaning.json."""
import csv
import math

import blanket as b
import hybrid as h

RES = b.TRACK / "results"
NA = 6.02214076e23
A_HM = {"DU": 238.0, "Th": 232.0}
F = lambda M: 0.8 * M + 0.2
N_PER_MJ = 1.0 / (b.E_DT * 1.602176634e-13)  # D-T reactions (= neutrons) per J


def zone_volume_cm3():
    r0 = h.GEOM["r_in"] + 0.2 + 2.0
    r1 = r0 + 15.0
    return math.pi * (r1 ** 2 - r0 ** 2) * 2 * h.GEOM["half_len"]


def sfs_qeng(M, Qd, eta_tr=0.9, eta_th=0.4):
    return eta_th * (Qd * F(M) + 1) * eta_tr


def sfs_qd_req(M, eta_tr=0.9, eta_th=0.4):
    return (1 / (eta_th * eta_tr) - 1) / F(M)


rows_in = list(csv.DictReader(open(RES / "hybrid_fixed.csv")))
V = zone_volume_cm3()
out = []
for r in rows_in:
    kind = r["fuel"]
    eps = float(r["eps_fissile"])
    M = float(r["M_bb_plus_EGD"])
    hm_g = V * 0.5 * h.FUEL[kind]["rho"]
    n_hm = hm_g / A_HM[kind] * NA
    row = {"fuel": kind, "eps_fissile": eps, "keff": float(r["keff_interp"]), "M_bb_plus_EGD": M,
           "fission_zone_m3": round(V / 1e6, 3), "heavy_metal_t": round(hm_g / 1e6, 2),
           "fissile_inventory_kg": round(hm_g * eps / 1e3, 0),
           "Pth_per_Pfus": round(F(M), 2),
           "Pfus_MW_for_1GWth": round(1000.0 / F(M), 2),
           "SFS_Qeng_Qd3.5": round(sfs_qeng(M, 3.5), 2),
           "SFS_Qeng_Qd1.27": round(sfs_qeng(M, 1.27), 2),
           "SFS_Qd_req": round(sfs_qd_req(M), 4)}
    out.append(row)
# breeding time at the eps = 0 rate
bred0 = {r["fuel"]: float(r["fissile_bred_per_n"]) for r in rows_in if float(r["eps_fissile"]) == 0.0}
for row in out:
    kind = row["fuel"]
    hm_g = row["heavy_metal_t"] * 1e6
    n_fis = hm_g / A_HM[kind] * NA * row["eps_fissile"]
    A_f = 239.0 if kind == "DU" else 233.0
    row["fissile_bred_kg_per_yr_per_100MWfus_at_eps0"] = round(
        100e6 * N_PER_MJ * bred0[kind] / NA * A_f * 3.156e7 / 1e3, 1)
    row["IAEA_SQ_per_yr_per_100MWfus_at_eps0"] = round(row["fissile_bred_kg_per_yr_per_100MWfus_at_eps0"] / 8.0, 1)
    for P in (10.0, 30.0, 100.0, 300.0):
        rate = P * 1e6 * N_PER_MJ * bred0[kind]
        row[f"t_breed_years_at_{int(P)}MW_lower_bound"] = round(n_fis / rate / 3.156e7, 2) if rate > 0 else ""
keys = []
for r in out:
    for k in r:
        if k not in keys:
            keys.append(k)
with open(RES / "hybrid_meaning.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys)
    w.writeheader()
    w.writerows(out)
b.save({"rows": out, "zone_volume_cm3": V}, "hybrid_meaning.json")
for r in out:
    print(r)
