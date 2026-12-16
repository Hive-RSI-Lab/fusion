"""Independent verifier checks for the r3 tandem-mirror track.

Part 1 (no track code): MINIMARS kill reference, a closed-form Cohen-relation estimate of how the plug
density (and so plug power) rises when the barrier depth R_B = phi_b/T_e drops from 6.32 to 6.0,
a geometric rescale of the track's kappa from 95.4 m to 99.96 m overall, the TMX-U ECRH coupling from
UCRL-89286 Table III, and a re-add of the track's 25 T / 60 m power flow with the lab ledger formula.

Part 2 (--model): the track's own design.physics / ledger, read-only, evaluated at the edge of the
<100 m window (L_c = 64.6 m at 25 T) over central-cell fields B_c the track's RB sensitivity skipped.

Run:  python review/check_kappa.py            (part 1, seconds)
      heavy --quick python review/check_kappa.py --model   (parts 1+2, about 2 min)
Writes review/check_kappa.json.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
out = {}

# ---- 1a. MINIMARS kill reference (UCID-20559 Table 3-1, both ends) [M of the design = X]
P_ecrh_b, P_ecrh_a, P_nb_abs, P_fus_mm = 13.1, 2.10, 1.35, 1237.
kill_ref = (P_ecrh_b + P_ecrh_a + P_nb_abs) / P_fus_mm
out["kill_ref_per_MWfus"] = kill_ref

# ---- 1b. Cohen strong-ECRH relation (TMX-U UCRL-89286 eq. 3 form):
#   phi_c/T_e = y^(2/3) - ln(n_c/n_b),  y = (3 sqrt(pi)/4) (R_pb-1)/R_pb (n_p/n_b) exp(phi_b/(T_e (R_mb-1)))
# with n_b = n_c exp(-R_B) (Boltzmann barrier).  Hold phi_c/T_e and the mirror ratios fixed and ask how
# n_p/n_c (sloshing-ion density, which sets NB trapping and the hot-electron ECRH load) moves with R_B.
def np_over_nc(RB, phic_Te, R_pb=2.0, R_mb=10.0):
    y = (phic_Te + RB) ** 1.5
    C = 3 * math.sqrt(math.pi) / 4 * (R_pb - 1) / R_pb
    np_nb = y / (C * math.exp(RB / (R_mb - 1)))
    return np_nb * math.exp(-RB)

phic_Te = 114.07 / 20.73          # track nominal 25 T point (phi_c, T_e)
r = {RB: np_over_nc(RB, phic_Te) / np_over_nc(6.32, phic_Te) for RB in (5.5, 5.8, 6.0, 6.32, 7.0)}
out["cohen_np_ratio_vs_RB6.32"] = r
kappa_632_track = 1.459           # track scan, 25 T, B_c 3.16, L_c 60
out["kappa_RB6.0_from_cohen_scaling"] = kappa_632_track * r[6.0]
out["kappa_RB6.0_track_reported"] = 2.063

# ---- 1c. geometric rescale: central-cell fusion ~ L_c, plug power fixed at fixed plug physics.
# Track L_tot = L_c + 35.36 m at 25 T, so <100 m allows L_c = 64.64 m, but the scan grid jumps 60 -> 75.
Lc_edge = 100.0 - 35.36 - 0.04
out["Lc_edge_m"] = Lc_edge
out["kappa_RB6.0_rescaled_to_edge"] = 2.063 * 60.0 / Lc_edge
out["kappa_RB6.0_rescaled_to_edge_Pfus_ratio"] = 2.063 * 802.8 / 863.8   # track model P_fus at 60 / 64.6 m

# ---- 1e. TMX-U UCRL-89286 Table III (west plug, 90 kW ECRH incident)
inc = 90.0
store = (15., 22.)     # kW, rate of rise of hot-electron energy (diamagnetic 13-20 J/ms)
hot_loss = (18., 27.)  # kW, hot-electron loss power
out["tmxu_storage_fraction"] = [s / inc for s in store]
out["tmxu_into_hot_electrons_fraction"] = [(store[0] + hot_loss[0]) / inc, (store[1] + hot_loss[1]) / inc]
out["track_f_ec_assumed_measured"] = 0.20

# ---- 1f. ledger re-add, 25 T / 60 m nominal point (track physics outputs; lab generic ledger constants)
ph = dict(P_fus=807.61, P_hot_coll=9.923, P_hot_sync=2.639, P_warm=1.939, P_mantle=20.729, P_nb=1.266,
          P_dp=27.708, P_end=67.765, P_br=5.782, P_alpha_wall=101.105)
f_ec, f_nb, eta_h, eta_dc, eta_th = 0.95, 0.193, 0.5, 0.6, 0.40
ec_abs = ph["P_hot_coll"] + ph["P_hot_sync"] + ph["P_warm"] + ph["P_mantle"]
ec_inj, nb_inj = ec_abs / f_ec, ph["P_nb"] / f_nb
P_hcd = (ec_inj + nb_inj + ph["P_dp"]) / eta_h
P_th_x = (ph["P_br"] + ph["P_alpha_wall"] + ph["P_hot_sync"] + ph["P_mantle"] + ph["P_dp"]
          + (ec_inj - ec_abs) + (nb_inj - ph["P_nb"]))
P_th = 1.2 * 0.8 * ph["P_fus"] + P_th_x
P_pump = 0.01 * P_th
P_gross = eta_th * (P_th + 0.9 * P_pump) + eta_dc * ph["P_end"]
P_recirc = P_hcd + 7.6 + P_pump + 15.2 / 2000 * ph["P_fus"] + 2.0 + 69.5 + 0.0435 * P_th
out["ledger_recheck_25T_60m"] = dict(P_th=P_th, P_gross=P_gross, P_hcd_el=P_hcd, P_recirc=P_recirc,
                                     P_net=P_gross - P_recirc, Q_eng=P_gross / P_recirc,
                                     track=dict(P_th=940, P_gross=420, P_hcd_el=142.7, P_recirc=278, P_net=142, Q_eng=1.51))
# note: (1-eta_dc) P_end is not returned to the thermal cycle in the track ledger (conservative).
out["dc_reject_heat_not_recovered_MW"] = (1 - eta_dc) * ph["P_end"]

# ---- 2. track model at the window edge (read-only import)
if "--model" in sys.argv:
    sys.path.insert(0, os.path.join(TRACK, "src")); os.chdir(os.path.join(TRACK, "src"))
    import design as D
    ADV_LED = dict(eta_heat=0.40, cryo_x=2.0, eta_dc=0.5)
    rows = []
    for RB in (5.8, 6.0, 6.32):
        for B_c in (2.2, 2.4, 2.5, 3.16, 3.5):
            kw = dict(B_ch=25., L_c=64.6, B_c=B_c, RB=RB)
            p = D.physics(**kw)
            row = dict(kw, valid=bool(p["ok"] and p.get("beta_ok", True) and p.get("conv", 1) < 0.05))
            if p["ok"]:
                led = D.ledger(p)
                row.update(kappa=float(p["kill_ratio"]), P_fus=float(p["P_fus"]), Q_eng=led["Q_eng"],
                           P_net=led["P_net"], L_tot=led["L_tot"], wall=float(p["wall_MW_m2"]),
                           Q_eng_fec020=D.ledger(p, f_ec=0.20)["Q_eng"], Q_eng_fec042=D.ledger(p, f_ec=0.42)["Q_eng"])
                pa = D.physics(**dict(kw, F=2.0, k_perp=0.5))
                if pa["ok"]:
                    la = D.ledger(pa, house=led["house"], **ADV_LED)
                    row.update(adv_Q=la["Q_eng"], adv_net=la["P_net"])
            rows.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})
            print(rows[-1], flush=True)
    out["model_edge_Lc64.6_25T"] = rows
    v = [x for x in rows if x["valid"]]
    out["model_min_kappa_under_100m"] = {str(RB): min((x["kappa"] for x in v if x["RB"] == RB), default=None)
                                         for RB in (5.8, 6.0, 6.32)}

json.dump(out, open(os.path.join(HERE, "check_kappa.json"), "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if k != "model_edge_Lc64.6_25T"}, indent=1, default=float))
