"""R5: NdFeB-ring centrifugal mirror add-on (demos #3 hardware on the demos #2 chamber). [N] unless tagged.

Magnets: NR023 N42 ring, OD 76.2 mm, ID 44.45 mm, t 25.4 mm [M, magnet4less product page]; Br 1.32 T is the
upper end of the N42 grade (1.28-1.32 T) [A, scanned 1.28-1.32].
On-axis field of an axially magnetised ring occupying 0<z'<t (surface-current model):
    B(z) = Br/2 * ([z/sqrt(z^2+Ro^2) - (z-t)/sqrt((z-t)^2+Ro^2)] - [same with Ri])
Inside the hole the field is reversed relative to the magnetisation, so a two-stack mirror must keep the gap
small enough that the axial field never changes sign between the throats (no on-axis null).
"""
import numpy as np
from common import wjson, wcsv

E = 1.602176634e-19
AMU = 1.66053907e-27
RO, RI, TH = 38.1e-3, 22.225e-3, 25.4e-3


def g(z, R):
    return z / np.sqrt(z * z + R * R)


def ring_Bz(z, z0, Br):
    zz = z - z0
    return Br / 2 * ((g(zz, RO) - g(zz - TH, RO)) - (g(zz, RI) - g(zz - TH, RI)))


def stack_Bz(z, n, z_start, Br):
    return sum(ring_Bz(z, z_start + k * TH, Br) for k in range(n))


def mirror_profile(n, gap, Br=1.32, npts=4001):
    """Two stacks of n rings, same magnetisation, faces separated by gap; returns z, Bz."""
    L = n * TH
    z1 = -gap / 2 - L
    z2 = gap / 2
    z = np.linspace(z1 - 0.05, z2 + L + 0.05, npts)
    B = stack_Bz(z, n, z1, Br) + stack_Bz(z, n, z2, Br)
    return z, B


GAS = {"H": (13.598, 1.008), "D": (13.603, 2.014), "He": (24.587, 4.003), "Ar": (15.760, 39.948)}


def v_civ(gas):
    phi, A = GAS[gas]
    return np.sqrt(2 * E * phi / (A * AMU))


def run():
    out = {}
    rows = []
    for Br in (1.28, 1.32):
        for n in (1, 2, 3):
            for gap_mm in list(range(4, 30, 1)) + list(range(30, 131, 5)):
                z, B = mirror_profile(n, gap_mm * 1e-3, Br)
                L = n * TH
                # throat = field magnitude at the centre of each stack's hole; midplane = z=0
                zc = gap_mm * 1e-3 / 2 + L / 2
                Bt = abs(stack_Bz(np.array([zc]), n, gap_mm * 1e-3 / 2, Br)[0]
                         + stack_Bz(np.array([zc]), n, -gap_mm * 1e-3 / 2 - L, Br)[0])
                Bm = np.interp(0.0, z, B)
                sel = (z > -zc) & (z < zc)
                sign_change = bool(np.any(np.sign(B[sel]) != np.sign(B[sel][0])))
                Bmin = float(np.min(np.abs(B[sel])))
                rows.append({"Br_T": Br, "rings_per_stack": n, "gap_mm": gap_mm, "B_throat_T": Bt,
                             "B_mid_T": abs(Bm), "mirror_ratio": Bt / max(abs(Bm), 1e-9),
                             "axial_null_between_throats": sign_change, "B_min_between_throats_T": Bmin})
    wcsv("r5_mirror_scan.csv", rows)
    ok = [r for r in rows if not r["axial_null_between_throats"] and r["Br_T"] == 1.32]
    good = [r for r in ok if 2 <= r["mirror_ratio"] <= 6]
    out["designs_no_null_M2to6"] = good
    out["n_designs_ok"] = len(good)
    out["no_null_window"] = {f"{n}_ring": [min((r["gap_mm"] for r in ok if r["rings_per_stack"] == n), default=None),
                                           max((r["gap_mm"] for r in ok if r["rings_per_stack"] == n), default=None)]
                             for n in (1, 2, 3)}
    out["B_mid_max_no_null_T"] = max(r["B_mid_T"] for r in ok)
    # pick: largest gap with 2 <= M <= 4 and no null
    cand = [r for r in good if r["mirror_ratio"] <= 4] or good
    pick = max(cand, key=lambda r: (r["gap_mm"], r["B_mid_T"]))
    out["pick"] = pick
    # electrode geometry: glass tube ID ~ 40 mm inside the 44.45 mm ring bore; central rod 6 mm [A]
    b, a = 0.020, 0.003
    civ = []
    for gas in ("H", "D", "He", "Ar"):
        v = v_civ(gas)
        A = GAS[gas][1]
        for Bm in (pick["B_mid_T"], out["B_mid_max_no_null_T"]):
            rho = A * AMU * v / (E * Bm)
            for Te in (3.0, 5.0, 10.0):
                cs = np.sqrt(Te * E / (A * AMU))     # isothermal sound speed, cold ions [A]
                M = v / cs
                for Rm in (2.0, pick["mirror_ratio"], 4.0):
                    enh = np.exp(0.5 * M * M * (1 - 1 / Rm))
                    civ.append({"gas": gas, "v_CIV_m_s": v, "B_mid_T": Bm, "rho_i_at_vCIV_mm": rho * 1e3,
                                "gap_over_rho_i": (b - a) / rho, "Te_eV": Te, "Mach_at_CIV": M, "R_m": Rm,
                                "V_clamp_V": v * Bm * (b - a), "centrifugal_tau_enhancement_if_magnetised": enh})
    wcsv("r5_civ_clamp.csv", civ)
    Ms = [c["Mach_at_CIV"] for c in civ]
    out["civ_v_m_s"] = {g_: float(v_civ(g_)) for g_ in GAS}
    out["Mach_at_CIV_range"] = [min(Ms), max(Ms)]
    out["V_clamp_range_V"] = [min(c["V_clamp_V"] for c in civ), max(c["V_clamp_V"] for c in civ)]
    out["gap_over_rho_i_range"] = [min(c["gap_over_rho_i"] for c in civ), max(c["gap_over_rho_i"] for c in civ)]
    out["magnetisation_requirement_gap_over_rho_i"] = [3, 10]
    # best case over every no-null design with mirror ratio >= 2, lightest gas (H)
    best = []
    for r in [r for r in ok if r["mirror_ratio"] >= 2]:
        for gas in GAS:
            rho = GAS[gas][1] * AMU * v_civ(gas) / (E * r["B_mid_T"])
            best.append({"gas": gas, "gap_mm": r["gap_mm"], "rings": r["rings_per_stack"],
                         "M": r["mirror_ratio"], "B_mid_T": r["B_mid_T"], "gap_over_rho_i": (b - a) / rho})
    bh = max(best, key=lambda x: x["gap_over_rho_i"])
    out["best_gap_over_rho_i_any_mirror_design"] = bh
    out["best_gap_over_rho_i_D"] = max((x for x in best if x["gas"] == "D"), key=lambda x: x["gap_over_rho_i"])
    out["ions_magnetised_best_case"] = bool(bh["gap_over_rho_i"] >= 3)
    out["plasma_length_between_throats_mm"] = pick["gap_mm"] + TH * 1e3
    out["geometry_assumed"] = {"tube_inner_radius_m": b, "rod_radius_m": a}
    out["note"] = ("Bare axially magnetised rings: a long magnetised tube has zero bore field, so the bore field "
                   "comes from the ends and reverses sign outside each ring. The no-null window is a narrow gap. "
                   "Centrifugal confinement needs ions magnetised (gap/rho_i >= 3-10 [A]); see "
                   "ions_magnetised_best_case.")
    wjson("mirror.json", out)
    return out


if __name__ == "__main__":
    import pprint
    o = run()
    o.pop("designs_no_null_M2to6")
    pprint.pprint(o)
