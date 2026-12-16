"""Deep simulation (W6 r1), part C: re-run the W6 plant ledger with the 3-D OpenMC and 2-D TH numbers.

Inputs: results/torus3d_{hot,cold,ref}.json (torus3d.py), results/intercept.json (intercept.py),
th2d.py (run here on the hot result), ../model.py plant() and ../refute.py (refuter's corrected basis).

Mapping of the 3-D torus into model.plant() (no new physics, only new inputs):
  * the whole 3-D machine is one "case" with f_cov = 1: M_case = M_bb(3-D variant), M_ref = M_bb(3-D ref,
    ARC 1 cm Be), so the plant M_n = 1.2 M_bb,hot / M_bb,ref (same 1.2 anchor as the ledger);
  * bed heat that goes to the hot helium cycle = 3-D heating in cells bed0..bed5 (MeV per source neutron),
    exactly the ledger's "mult" channel; FW, plenums, pressure wall, slot walls, ICRF plugs, inboard,
    divertor and tank heat go to the cold FLiBe cycle (eta 0.40), as in the ledger;
  * leak = bed heat lost through module side walls, divertor edges, ICRF frames and the pressure wall to the
    FLiBe side, from th2d.py (replaces the invented 5 %); leaked heat is recovered at eta 0.40 (as plant());
  * TBR = 3-D TBR directly (no 0.92 factor: ports, divertor and inboard are in the model);
  * cold comparison: the same torus with 20 cm FLiBe-cooled Be in the same slotted module space, hot=False.
Li-6 burnup: 3-D Li-6(n,t) in the bed, integrated with the refuter's 1-D x-dependence (refute.interp_case),
  scaled to the 3-D rate [extrapolated].
Run (repo root): .envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/deep/ledger3d.py
"""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W6 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

_spec = importlib.util.spec_from_file_location("w6_refute", os.path.join(W6, "refute.py"))
rf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rf)
m, lg = rf.m, rf.lg
import geom3d   # noqa: E402
import th2d     # noqa: E402

RES = os.environ.get("W6_RES", os.path.join(HERE, "results"))
E_N = 14.06
NOMINAL = dict(T_out=1250.0, dp=0.04, extra=3.0)        # refuter's corrected nominal (dp, purge, T_out)
ENG = json.load(open(os.path.join(W6, "refute_neutronics.json")))
GROUPS = {
    "bed (hot He)": lambda n: n.startswith("bed"),
    "outboard FW+armour+inlet plenum": lambda n: n in ("armour", "fw", "plen_in"),
    "pressure wall+outlet plenum": lambda n: n in ("pwall", "plen_out"),
    "slot walls+ICRF plugs": lambda n: n in ("slot_walls", "icrf_port"),
    "outboard FLiBe tank": lambda n: n == "bz",
    "outboard back+shield": lambda n: n in ("back", "shield"),
    "inboard (FW, 1 cm Be, FLiBe, back)": lambda n: n.startswith("in_") and n != "in_shield",
    "divertor/top (body, FLiBe, back)": lambda n: n.startswith("dv_") and n != "dv_shield",
    "inboard+divertor shields": lambda n: n in ("in_shield", "dv_shield"),
}


def load(variant, tag=""):
    p = os.path.join(RES, f"torus3d_{variant}{tag}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def bed_heat(d):
    return sum(v["heating"][0] for n, v in d["cells"].items() if n.startswith("bed"))


def bed_heat_sd(d):
    return sum(v["heating"][1] ** 2 for n, v in d["cells"].items() if n.startswith("bed")) ** 0.5


def split(d):
    tot = sum(v["heating"][0] for v in d["cells"].values())
    out = {g: sum(v["heating"][0] for n, v in d["cells"].items() if f(n)) for g, f in GROUPS.items()}
    out = {g: dict(MeV=x, frac=x / tot) for g, x in out.items()}
    out["total MeV per source n"] = tot
    return out


def tbr_split(d):
    t = lambda f: sum(v["H3-production"][0] for n, v in d["cells"].items() if f(n))   # noqa: E731
    return {"bed": t(lambda n: n.startswith("bed")), "outboard tank": t(lambda n: n == "bz"),
            "inboard": t(lambda n: n.startswith("in_")), "divertor/top": t(lambda n: n.startswith("dv_")),
            "other": t(lambda n: not (n.startswith(("bed", "in_", "dv_")) or n == "bz"))}


def plant3d(hot, ref, variant_hot=True, leak=0.0, extra=3.0, T_out=1250.0, dp=0.04):
    nb = {"c": {"M_bb": [hot["M_bb"]], "TBR": [hot["TBR"]],
                "heat_MeV_by_cell": {"mult": bed_heat(hot)}}}
    sc = {"r": {"M_bb": [ref["M_bb"]], "TBR": [ref["TBR"]]}}
    r, info = m.plant(nb, sc, "c", f_cov=1.0, T_out=T_out, dp=dp, leak=leak, extra=extra,
                      hot=variant_hot, ref_key="r")
    return float(r["Q_eng"]), info, r


def edge_geometry(info):
    """Cold edges of the bed modules [m] and pressure-wall area [m2] (geometry of torus3d.py)."""
    stk = [l[0] for l in info["stacks"]["OUT"]]
    k_mid = stk.index("bed3")                       # curve at 15 cm bed depth
    R, Z = (np.asarray(a) for a in info["curves"]["OUT"][k_mid])
    sel = (R > info["R_CUT"]) & (np.abs(Z) < info["Z_CUT"])
    # outboard arc of the curve, ordered by Z (dense polygon, 192 points)
    Rs, Zs = R[sel], Z[sel]
    o = np.argsort(Zs)
    Rs, Zs = Rs[o], Zs[o]
    L_pol = float(np.sum(np.hypot(np.diff(Rs), np.diff(Zs)))) / 100.0
    # add the two end pieces to |Z| = Z_CUT
    R_end = float(np.interp(info["Z_CUT"], Zs, Rs, right=Rs[-1]))
    ic = info["ICRF"]
    n_ic = len(ic["phi"])
    # slot side walls: 2 per slot over the poloidal length; one slot per ICRF port lies inside the port
    # opening over its height (geom3d._phi_frac), those 2 edges are replaced by the ICRF frame
    slot_edges = 2 * info["N_SLOT"] * L_pol - 2 * n_ic * (2 * ic["half_h"] / 100.0)
    icrf_frame = n_ic * 2 * (ic["w"] + 2 * ic["half_h"]) / 100.0
    slot_frac = info["N_SLOT"] * info["W_SLOT"] / (2 * np.pi * R_end)
    div_edges = 2 * 2 * np.pi * R_end / 100.0 * (1 - slot_frac)
    k_pw = stk.index("pwall")
    A_back = geom3d.area_on_curve(info, k_pw) / 1e4
    return dict(L_pol_m=L_pol, R_end_cm=R_end, slot_edges_m=slot_edges, icrf_frame_m=icrf_frame,
                divertor_edges_m=div_edges, cold_edge_m=slot_edges + icrf_frame + div_edges, A_back_m2=A_back)


def li6_burn(hot, ref_scale):
    """Li-6 burn rate of the bed [1/FPY], mean and local peak, and the 4-FPY trajectory."""
    info = hot["info"]
    names = [f"bed{k}" for k in range(6)]
    vol = geom3d.cell_volumes(info, names)                                 # cm3
    V = {n: vol[n] * 1e-6 for n in names}
    n_li6 = lambda v: v * th2d.VF["li4sio4"] * 2.40e6 / rf.M_LI4SIO4 * 3.6 * rf.N_A   # noqa: E731
    P_n = lg.evaluate(lg.arc_reference())["P_n"]
    S_n = P_n * 1e6 / (E_N * 1.602e-13)        # same source rate as refute.burnup
    nt = {n: hot["bed_li6_nt"][n][0] for n in names}
    N0 = sum(n_li6(V[n]) for n in names)
    rate_mean = sum(nt.values()) * S_n * rf.SEC_FPY / N0
    rate_layer = {n: nt[n] * S_n * rf.SEC_FPY / n_li6(V[n]) for n in names}
    # poloidal peaking of the Li-6 (n,t) density, per z row of the map
    zrows = np.array(info["mesh"]["z"])
    stk = [l[0] for l in info["stacks"]["OUT"]]
    vz = sum(geom3d.layer_volume(info, "OUT", stk.index(n), True, zrows=zrows) for n in names)
    ntz = np.array(hot["map_nt"]["Li6"]).sum(axis=1)
    pol = ntz / vz / (ntz.sum() / vz.sum())
    peak_local = max(rate_layer.values()) * float(pol.max())
    # trajectory: the 3-D rate follows the refuter's 1-D x-dependence of the bed's Li-6 (n,t) [extrapolated]
    nt_be = rf.NB[rf.KEYS[0]]["cells"]["mult"]["H3-production"][0]
    c0 = rf.interp_case(0.05)
    k3 = sum(nt.values()) / max(c0["nt"] - nt_be, 1e-12)            # 3-D / 1-D Li-6 (n,t) ratio
    x, t, dt, traj = 0.05, 0.0, 0.01, []
    N = N0
    while t <= 4.0 + 1e-9:
        c = rf.interp_case(x)
        dtbr = k3 * (c["TBR"][0] - c0["TBR"][0])
        traj.append((round(t, 2), x, hot["TBR"] + dtbr))
        N -= k3 * max(c["nt"] - nt_be, 0.0) * S_n * dt * rf.SEC_FPY
        N = max(N, 0.0)
        x = 0.05 * N / N0
        t += dt
    at = {p[0]: p for p in traj}
    hz = np.array(hot["map_heating_MeV"]).sum(axis=1)
    zc = 0.5 * (zrows[1:] + zrows[:-1])
    prof = [dict(z_cm=float(z), nt_per_n=float(a), nt_density_rel=float(b), heat_MeV=float(h),
                 heat_density_rel=float(h / v / (hz.sum() / vz.sum())))
            for z, a, b, h, v in zip(zc, ntz, pol, hz, vz)]
    return dict(poloidal_profile=prof, Li6_kg=N0 * 6.0151 / rf.N_A / 1e3, rate_mean_per_FPY=rate_mean,
                rate_by_layer=rate_layer, poloidal_peak=float(pol.max()), rate_local_peak=peak_local,
                k3_vs_1D=k3, x_1FPY=at[1.0][1], x_2FPY=at[2.0][1], x_4FPY=at[4.0][1],
                TBR3d_0=traj[0][2], TBR3d_2FPY=at[2.0][2], TBR3d_4FPY=at[4.0][2])


def th_leak(path, scale, T_out, geo):
    res = th2d.run_bed(path, scale, T_out)
    out = {}
    for case in ("bare_cold_wall", "insulated_1cm"):
        lk = th2d.leak_total(res, geo["cold_edge_m"], geo["A_back_m2"], case=case, ins="ins_3cm")
        out[case] = lk
    return res, out


def peak_row_uniform(path, scale, T_out):
    """Peak poloidal row (heat x peak) with the SAME mass flow per row as the mean row (no orifices):
    its outlet runs at T_in + peak*(T_out - T_in); bare cold side wall.  Returns (Li4SiO4 T_peak, row T_out)."""
    inp = th2d.bed_inputs(path, scale)
    lay, pk = inp["layers"], inp["peak"]
    T_in = th2d.t_inlet(T_out)
    bed = th2d.Bed(T_in=T_in)
    qx = np.array([lay[min(int(x / 0.05), 5)]["q_bed"] for x in (np.arange(bed.nx) + 0.5) * bed.L / bed.nx])
    r0 = th2d.solve(bed, qx, T_out_target=T_out, iters=80)          # mean row sets the common flow
    bed = th2d.Bed(T_in=T_in)
    r = th2d.solve(bed, qx * pk, m_target=r0["mflow"], iters=80)     # peak row, same flow
    return th2d.pebble_peaks(r, bed, lay, pk)["li4sio4"]["T_peak"], r["Tmix"]


def li_limited_Tout(path, scale, which, T_lim=1190.0):
    """Mixed outlet temperature at which the hottest Li4SiO4 pebble reaches T_lim (bare walls).
    which='orificed': every poloidal row orificed to the same outlet (peak row solved at T_out);
    which='uniform': same flow in every row, the peak row runs hotter."""
    lo, hi = 1000.0, 1300.0
    cases = {"bare_cold_wall": dict()}
    for _ in range(10):
        mid = 0.5 * (lo + hi)
        if which == "orificed":
            r = th2d.run_bed(path, scale, mid, cases=cases)
            Tp = r["cases"]["bare_cold_wall/peak"]["pebbles"]["li4sio4"]["T_peak"]
        else:
            Tp = peak_row_uniform(path, scale, mid)[0]
        lo, hi = (mid, hi) if Tp < T_lim else (lo, mid)
    return 0.5 * (lo + hi)


def main():
    hot, cold, ref = load("hot"), load("cold"), load("ref")
    out = dict(particles={k: (d or {}).get("particles") for k, d in (("hot", hot), ("cold", cold), ("ref", ref))})
    icp = json.load(open(os.path.join(RES, "intercept.json")))
    Zc = f"{hot['info']['Z_CUT']:.1f}"
    out["uncollided_interception"] = icp[Zc]["neutron"]
    print(f"uncollided source-neutron interception at Z_CUT {Zc} cm: {icp[Zc]['neutron']}")

    # ---- neutronics summary
    nt = {}
    for k, d in (("hot", hot), ("cold", cold), ("ref", ref)):
        nt[k] = dict(M_bb=d["M_bb"], M_all=d["M_all"], TBR=d["TBR"], TBR_sd=d["TBR_sd"], bed_MeV=bed_heat(d),
                     bed_MeV_sd=bed_heat_sd(d), leakage=d["leakage"], heat_split=split(d), tbr_split=tbr_split(d))
        print(f"{k:4s}: M_bb {d['M_bb']:.4f}  M_all {d['M_all']:.4f}  TBR {d['TBR']:.4f}+-{d['TBR_sd']:.4f}  "
              f"bed heat {bed_heat(d):.3f}+-{bed_heat_sd(d):.3f} MeV/n  leakage {d['leakage']:.4f}")
    out["neutronics"] = nt
    for g, v in nt["hot"]["heat_split"].items():
        if isinstance(v, dict):
            print(f"   hot heat: {g:36s} {v['MeV']:6.3f} MeV/n  {100 * v['frac']:5.1f} %")
    M_ref1d = rf.SC[rf.REF_BE1]["M_bb"][0]
    e5 = ENG["eng_br05"]
    f_eq_M = (hot["M_bb"] / ref["M_bb"] - 1) / (e5["M_bb"][0] / M_ref1d - 1)
    f_eq_heat = bed_heat(hot) / e5["heat_MeV_by_cell"]["mult"]
    f_eq_cold = (cold["M_bb"] / ref["M_bb"] - 1) / (rf.SC["flibe90_bz100_Be20"]["M_bb"][0] / M_ref1d - 1)
    out["f_equivalent"] = dict(f_eq_M_hot=f_eq_M, f_eq_bed_heat=f_eq_heat, f_eq_M_cold=f_eq_cold,
                               bar_f_cov_critique=0.438)
    print(f"equivalent 1-D coverage: by multiplication {f_eq_M:.3f}, by bed heat {f_eq_heat:.3f}; "
          f"cold Be20 by multiplication {f_eq_cold:.3f} (critique bar f_cov 0.438)")

    # ---- TH of one bed module, leak, Li4SiO4 window
    scale = 1.2 / ref["M_bb"]
    hp = os.path.join(RES, "torus3d_hot.json")
    geo = edge_geometry(hot["info"])
    print("edge geometry:", {k: round(v, 2) for k, v in geo.items()})
    T_lim_mean = li_limited_Tout(hp, scale, "orificed")
    T_lim_peak = li_limited_Tout(hp, scale, "uniform")
    Tpk_u, Trow_u = peak_row_uniform(hp, scale, 1250.0)
    out["uniform_flow_at_1250"] = dict(Li4SiO4_T_peak=Tpk_u, peak_row_T_out=Trow_u)
    print(f"uniform flow at mixed T_out 1250: peak row outlet {Trow_u:.0f} K, Li4SiO4 peak {Tpk_u:.0f} K")
    th = {}
    for T in (1250.0, round(T_lim_mean, 1), round(T_lim_peak, 1)):
        res, lk = th_leak(hp, scale, T, geo)
        th[f"{T:.1f}"] = dict(res=res, leak=lk)
        c = res["cases"]
        print(f"TH T_out {T:.1f} (T_in {res['T_in']:.1f}): P_bed {res['inputs']['P_bed_MW']:.1f} MW, poloidal peak "
              f"{res['inputs']['peak']:.3f}; Li4SiO4 peak mean-row {c['bare_cold_wall/mean']['pebbles']['li4sio4']['T_peak']:.1f} "
              f"peak-row {c['bare_cold_wall/peak']['pebbles']['li4sio4']['T_peak']:.1f} K; Be12Ti peak-row "
              f"{c['bare_cold_wall/peak']['pebbles']['be12ti']['T_peak']:.1f} K; dp {c['bare_cold_wall/peak']['dp_Pa']:.0f} Pa; "
              f"leak bare {100 * lk['bare_cold_wall']['frac']:.2f} % / insulated {100 * lk['insulated_1cm']['frac']:.2f} %; "
              f"pressure wall hot face (3 cm ins) {res['back_wall']['ins_3cm']['T_hot_face']:.0f} K")
    out["th2d"] = {k: dict(T_in=v["res"]["T_in"], inputs=v["res"]["inputs"], cases=v["res"]["cases"],
                           back_wall=v["res"]["back_wall"], leak=v["leak"]) for k, v in th.items()}
    out["edge_geometry"] = geo
    out["T_out_Li4SiO4_limited"] = dict(orificed_rows=T_lim_mean, unorificed_peak_row=T_lim_peak)
    print(f"mixed T_out with every Li4SiO4 pebble <= 1190 K: {T_lim_mean:.1f} K (flow orificed per poloidal row), "
          f"{T_lim_peak:.1f} K (uniform flow, peak row sets it)")
    leak_bare = th["1250.0"]["leak"]["bare_cold_wall"]["frac"]
    leak_ins = th["1250.0"]["leak"]["insulated_1cm"]["frac"]

    # ---- Li-6 burnup (3-D)
    bu = li6_burn(hot, scale)
    out["li6_burnup"] = bu
    print(f"Li-6: {bu['Li6_kg']:.0f} kg, burn {100 * bu['rate_mean_per_FPY']:.1f} %/FPY mean, local peak "
          f"{100 * bu['rate_local_peak']:.1f} %/FPY (layer x poloidal {bu['poloidal_peak']:.2f}); 3-D TBR "
          f"{bu['TBR3d_0']:.3f} -> {bu['TBR3d_2FPY']:.3f} (2 FPY) -> {bu['TBR3d_4FPY']:.3f} (4 FPY)")

    # ---- ledger
    led = {}
    q_ref, i_ref, _ = plant3d(ref, ref, variant_hot=False, extra=0.0)
    led["ref (ARC 1 cm Be, sanity)"] = (q_ref, i_ref)
    # 2-FPY burnup shift from the refuter's 1-D trajectory at the 3-D equivalent coverage, as refute.py
    tr, _, _ = rf.burnup(0.05, max(min(f_eq_M, 1.0), 0.05))
    d5 = rf.avg(tr, 2.0)[0] - tr[0][2]
    out["burnup_Q_shift_2FPY"] = d5
    for lab, T, lk in (("hot, T_out 1250, refuter leak 5 %", 1250.0, 0.05),
                       ("hot, T_out 1250, TH leak bare walls", 1250.0, leak_bare),
                       ("hot, T_out 1250, TH leak insulated", 1250.0, leak_ins),
                       ("hot, Li4SiO4-limited T_out (orificed), TH leak bare",
                        T_lim_mean, th[f"{round(T_lim_mean, 1):.1f}"]["leak"]["bare_cold_wall"]["frac"]),
                       ("hot, Li4SiO4-limited T_out (uniform flow), TH leak bare",
                        T_lim_peak, th[f"{round(T_lim_peak, 1):.1f}"]["leak"]["bare_cold_wall"]["frac"])):
        q, info, _ = plant3d(hot, ref, leak=lk, T_out=T, **{k: v for k, v in NOMINAL.items() if k != "T_out"})
        led[lab] = (q + d5, info)
    q_m, i_m, _ = plant3d(hot, ref, variant_hot=False, extra=0.0)
    led["hot bed, multiplication only (hot=False)"] = (q_m, i_m)
    q_c, i_c, _ = plant3d(cold, ref, variant_hot=False, extra=0.0)
    led["cold Be20 in the same slotted module space"] = (q_c, i_c)
    q1d, _ = rf.Q("eng_br05", nb=ENG, f_cov=0.55, T_out=1250.0, dp=0.04, leak=0.05, extra=3.0, ref_key=rf.REF_BE1)
    tr55, _, _ = rf.burnup(0.05, 0.55)
    led["refuter 1-D nominal (f_cov 0.55), reproduced"] = (q1d + rf.avg(tr55, 2.0)[0] - tr55[0][2], None)
    print("\nledger (Q_eng; hot rows include the 2-FPY burnup shift %+.3f):" % d5)
    out["ledger"] = {}
    for k, (q, info) in led.items():
        s = f"  {k:58s} Q_eng {q:.3f}"
        if info:
            s += f"  M_n {info['M_n']:.3f}  g {info['g']:.3f}  eta {info['eta']:.4f}  TBR(3-D) {info['tbr']:.3f}"
        print(s)
        out["ledger"][k] = dict(Q_eng=q, **(info or {}))
    out["bar"] = lg.BAR_Q_ENG

    # ---- Z_CUT sensitivity (divertor boundary), if run
    h2, r2 = load("hot", "_z185"), load("ref", "_z185")
    if h2 and r2:
        qz, iz, _ = plant3d(h2, r2, leak=leak_bare, **NOMINAL)
        fz = (h2["M_bb"] / r2["M_bb"] - 1) / (e5["M_bb"][0] / M_ref1d - 1)
        out["zcut185"] = dict(M_hot=h2["M_bb"], M_ref=r2["M_bb"], TBR=h2["TBR"], bed_MeV=bed_heat(h2),
                              f_eq_M=fz, Q_eng=qz + d5, uncollided=icp["185.0"]["neutron"])
        print(f"Z_CUT 185 cm: M_bb {h2['M_bb']:.4f}/{r2['M_bb']:.4f}, TBR {h2['TBR']:.3f}, bed {bed_heat(h2):.3f} MeV/n, "
              f"f_eq {fz:.3f}, Q_eng {qz + d5:.3f} (T_out 1250, leak bare)")
    with open(os.path.join(RES, "ledger3d.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print("wrote", os.path.join(os.path.relpath(RES, HERE), "ledger3d.json"))


if __name__ == "__main__":
    main()
