"""Decisive numbers and the track's rule checks from results/scan_points.csv, scan.json, costs.json -> results/verdict.json.
Rules (task text): kill if the plug needs > 2x MINIMARS plug heating per unit fusion power (kill_ratio > 2);
promote if nominal Q_eng >= 1.5 at L_tot < 100 m with house loads held (and adverse Q_eng > 1);
lab reactor gate: nominal Q_eng >= 3 and adverse Q_eng > 1."""
import os, csv, json
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
KILL, PROM_Q, PROM_L, LAB_Q = 2.0, 1.5, 100.0, 3.0
RB_DESIGN, RB_MEAS = 6.32, (5.0, 5.5, 6.0)          # MINIMARS phi_b/Te vs GAMMA-10 measured 5-6
F_EC_DESIGN, F_EC_MEAS = 0.95, (0.37, 0.54)         # MINIMARS ECRH absorption vs TMX-U hot-electron storage + losses
                                                    # (UCRL-89286 Table III; a lower bound). Was (0.15, 0.22) before review.


def num(r, k):
    try:
        return float(r[k])
    except (KeyError, ValueError, TypeError):
        return None


rows = list(csv.DictReader(open(os.path.join(RES, "scan_points.csv"))))
for r in rows:
    for k in list(r):
        v = num(r, k)
        if v is not None:
            r[k] = v
    r["valid"] = r["valid"] in ("True", True)
    r["group"] = f"{r['B_ch']:.0f} T" + ("" if abs(r["R_mb0"] - 10.0) < 1e-3 else " (barrier 2.4 T)")
S = json.load(open(os.path.join(RES, "scan.json")))
C = json.load(open(os.path.join(RES, "costs.json"))) if os.path.exists(os.path.join(RES, "costs.json")) else {"points": {}}


def is_nom(r):
    return (r["RB"], r["F"], r["k_perp"]) == (RB_DESIGN, 1.0, 0.0)


def pick(r, keys):
    return {k: (round(r[k], 4) if isinstance(r.get(k), float) else r.get(k)) for k in keys if k in r}


KEYS = ["group", "B_ch", "B_c", "R_mb0", "B_b", "L_c", "L_tot", "P_fus", "Te", "phi_c", "phi_b", "beta_p", "Q_p", "P_plug",
        "kill_ratio", "nom_Q_eng", "nom_P_net", "adv_Q_eng", "adv_P_net", "adv_plant_Q_eng", "adv_plant_P_net",
        "nom_dc05_Q_eng", "nom_dc07_Q_eng", "nom_nodrift_Q_eng", "nom_fec054_Q_eng", "nom_fec037_Q_eng", "nom_fec037_P_net",
        "nom_fec020_Q_eng", "nom_fec020_P_net", "nom_nodecheat_Q_eng", "wall_MW_m2",
        "nom_eta035_Q_eng", "nom_eta035_P_net"]
out = dict(rules=dict(kill_ratio_max=KILL, promote_Q=PROM_Q, promote_L_tot=PROM_L, lab_gate_Q=LAB_Q,
                      RB_design=RB_DESIGN, RB_measured=RB_MEAS, f_ec_design=F_EC_DESIGN, f_ec_measured=F_EC_MEAS))
groups = sorted({r["group"] for r in rows})
best = {}
for g in groups:
    c = [r for r in rows if r["group"] == g and is_nom(r) and r["valid"] and r["L_tot"] < PROM_L and "nom_Q_eng" in r]
    if not c:
        continue
    b = max(c, key=lambda r: r["nom_Q_eng"])
    best[g] = b
out["best_under_100m_by_choke"] = {g: pick(b, KEYS) for g, b in best.items()}
# barrier-depth and loss sensitivities at each group's best point
sens = {}
for g, b in best.items():
    same = [r for r in rows if r["group"] == g and r["L_c"] == b["L_c"] and r["B_c"] == b["B_c"]]
    sens[g] = [dict(RB=r["RB"], F=r["F"], k_perp=r["k_perp"], valid=r["valid"], kill_ratio=round(r["kill_ratio"], 3) if "kill_ratio" in r else None,
                    Q_eng_nom_ledger=round(r["Q_eng_nom"], 3) if "Q_eng_nom" in r else None,
                    P_net_MWe=round(r["P_net_nom"], 1) if "P_net_nom" in r else None)
               for r in sorted(same, key=lambda r: (r["RB"], r["F"], r["k_perp"]))]
out["sensitivity_at_best_point"] = sens
# smallest kill ratio of any valid design under 100 m, per barrier depth (with F 1, k_perp 0)
kmin = {}
for RB in sorted({r["RB"] for r in rows}):
    c = [r for r in rows if r["RB"] == RB and r["F"] == 1.0 and r["k_perp"] == 0.0 and r["valid"] and r.get("L_tot", 1e9) < PROM_L
         and "kill_ratio" in r]
    if c:
        m = min(c, key=lambda r: r["kill_ratio"])
        kmin[str(RB)] = dict(min_kill_ratio=round(m["kill_ratio"], 3), at=pick(m, ["group", "L_c", "B_c", "L_tot"]),
                             Q_eng=round(m["Q_eng_nom"], 3))
    else:
        kmin[str(RB)] = dict(min_kill_ratio=None, note="no valid design under 100 m")
out["min_kill_ratio_scan_grid_by_RB_superseded"] = kmin     # scan.py grid only (RB != 6.32 at one point): see window
# full search of the < 100 m window (window.py): per barrier depth, best design and smallest kill ratio
WJ = json.load(open(os.path.join(RES, "window.json")))
W33 = WJ["by_wall"]["wall_3.3"]; W50 = WJ["by_wall"]["wall_5.0"]
def wsum(Wx):
    return dict(RB_kill_threshold_viable=Wx["RB_kill_threshold_q1"], RB_kill_threshold_any=Wx["RB_kill_threshold_any"],
                RB_promote_threshold=Wx["RB_promote_threshold"], RB_Q1_threshold=Wx["RB_Q1_threshold"],
                max_Q_eng_under_100m=Wx["max_Q_eng_under_100m"],
                by_RB={rb: dict(best=d["best"], kmin_viable=d["kmin_q1"], kmin_any=d["kmin_any"], promote=d["promote"],
                                kill=d["kill"], kill_any=d["kill_any"], f_ec_for_Q1=d["f_ec_for_Q1"],
                                f_ec_for_Q15=d["f_ec_for_Q15"], Q_eng_at_f_ec_meas=d["Q_eng_at_f_ec_meas"],
                                P_net_at_f_ec_meas=d["P_net_at_f_ec_meas"])
                       for rb, d in Wx["by_RB"].items() if "best" in d})
out["window_wall_3.3"] = wsum(W33); out["window_wall_5.0"] = wsum(W50)
CS = json.load(open(os.path.join(RES, "calsens.json"))) if os.path.exists(os.path.join(RES, "calsens.json")) else None
if CS:
    out["calibration_sensitivity"] = dict(ranges=CS["ranges"], kill_crossed_rel_RB6p0=CS["kill_crossed_rel_RB6p0"],
                                          kill_crossed_rel_RB6p32=CS["kill_crossed_rel_RB6p32"])
nomall = [r for r in rows if is_nom(r) and r["valid"] and "nom_Q_eng" in r]
mx = max(nomall, key=lambda r: r["nom_Q_eng"])
out["max_nominal_Q_eng_anywhere"] = pick(mx, KEYS)
ecr = [F_EC_DESIGN / f for f in F_EC_MEAS]
out["injected_ECRH_factor_at_measured_coupling"] = [round(x, 2) for x in sorted(ecr)]
# shortest machines with cost
sq = {}
for tag in ("shortest_Q1", "shortest_Q15"):
    for k, s in S[tag].items():
        if not s.get("ok"):
            sq[f"{tag}_{k}"] = dict(ok=False, why=s.get("why"))
            continue
        ph, L = s["phys"], s["led"]
        cc = C["points"].get(f"{tag}_Bch{k}", {})
        sq[f"{tag}_{k}"] = dict(B_ch=ph["B_ch"], B_c=ph["B_c"], L_c=round(ph["L_c"], 1), L_tot=round(L["nom"]["L_tot"], 1),
                                P_fus=round(ph["P_fus"]), Q_p=round(ph["Q_p"], 1), kill_ratio=round(ph["kill_ratio"], 2),
                                Q_eng_nom=round(L["nom"]["Q_eng"], 3), P_net_nom=round(L["nom"]["P_net"], 1),
                                Q_eng_adv=round(L["adv"]["Q_eng"], 3) if "adv" in L else None,
                                P_net_adv=round(L["adv"]["P_net"], 1) if "adv" in L else None,
                                overnight_MUSD_central=round(cc["central"]["overnight"]) if cc else None,
                                overnight_MUSD_anchored=round(cc["anchored"]["overnight"]) if cc else None)
out["shortest_machines"] = sq
q1 = [v for k, v in sq.items() if k.startswith("shortest_Q1_") and v.get("L_tot")]
out["shortest_Q1_overall"] = min(q1, key=lambda v: v["L_tot"]) if q1 else None
# rule checks
B = W33["by_RB"]["6.32"]["best"]          # best design under 100 m at the MINIMARS barrier depth (window search, wall <= 3.3)
B6 = W33["by_RB"]["6.0"]["best"]
lowg = [g for g in W33["by_RB"]["6.32"]["by_group"] if not g.startswith("25")]
lowq = [W33["by_RB"]["6.32"]["by_group"][g]["best"]["Q_eng"] for g in lowg]
chk = dict(
    best_point_RB6p32=B, best_point_RB6p0=B6,
    kill_at_design_RB=W33["by_RB"]["6.32"]["kill"],
    kill_at_RB_6p0=W33["by_RB"]["6.0"]["kill"], kill_at_RB_6p0_any_design=W33["by_RB"]["6.0"]["kill_any"],
    kill_at_RB_5p8=W33["by_RB"]["5.8"]["kill"], kill_at_RB_5p5=W33["by_RB"]["5.5"]["kill"],
    min_kill_ratio_viable_RB6p0=W33["by_RB"]["6.0"]["kmin_q1"]["kill_ratio"] if W33["by_RB"]["6.0"]["kmin_q1"] else None,
    min_kill_ratio_any_RB6p0=W33["by_RB"]["6.0"]["kmin_any"]["kill_ratio"],
    min_kill_ratio_viable_RB6p32=W33["by_RB"]["6.32"]["kmin_q1"]["kill_ratio"] if W33["by_RB"]["6.32"]["kmin_q1"] else None,
    min_kill_ratio_any_RB6p32=W33["by_RB"]["6.32"]["kmin_any"]["kill_ratio"],
    RB_kill_threshold=W33["RB_kill_threshold_q1"], RB_promote_threshold=W33["RB_promote_threshold"],
    promote_at_design=W33["by_RB"]["6.32"]["promote"], promote_margin=round(B["Q_eng"] - PROM_Q, 4),
    promote_at_RB_6p0=W33["by_RB"]["6.0"]["promote"],
    promote_at_17_20T=bool(any(q >= PROM_Q for q in lowq)), best_17_20T_Q_eng=round(max(lowq), 3) if lowq else None,
    f_ec_for_Q1_RB6p32=W33["by_RB"]["6.32"]["f_ec_for_Q1"], f_ec_for_Q15_RB6p32=W33["by_RB"]["6.32"]["f_ec_for_Q15"],
    Q_eng_at_TMXU_f_ec_RB6p32=W33["by_RB"]["6.32"]["Q_eng_at_f_ec_meas"],
    Q_eng_at_TMXU_f_ec_RB6p0=W33["by_RB"]["6.0"]["Q_eng_at_f_ec_meas"],
    P_net_at_TMXU_f_ec_RB6p0=W33["by_RB"]["6.0"]["P_net_at_f_ec_meas"],
    lab_gate_anywhere=bool(max(mx["nom_Q_eng"], W50["max_Q_eng_under_100m"]) >= LAB_Q),
    max_Q_eng_scan_any_length=round(mx["nom_Q_eng"], 3),
)
out["checks"] = chk
# power breakdown of the best design (recomputed from the model, nominal ledger)
try:
    import design as D
    ph = D.physics(B_ch=B["B_ch"], L_c=B["L_c"], B_c=B["B_c"], R_mb0=B["R_mb0"], RB=B["RB"])
    L = D.ledger(ph)
    f_ec = 0.95; P_ec_abs = ph["P_hot_coll"] + ph["P_hot_sync"] + ph["P_warm"] + ph["P_mantle"]
    out["best_point_breakdown_MW"] = {k: round(v, 2) for k, v in dict(
        P_fus=ph["P_fus"], P_th=L["P_th"], P_dc_el=L["P_dc"], P_gross=L["P_gross"],
        ECRH_absorbed_plug=ph["P_hot_coll"] + ph["P_hot_sync"] + ph["P_warm"], ECRH_absorbed_mantle=ph["P_mantle"],
        ECRH_injected=P_ec_abs / f_ec, NB_absorbed=ph["P_nb"], NB_injected=ph["P_nb"] / 0.193, drift_pump=ph["P_dp"],
        heating_wallplug=L["P_hcd_el"], cryo=L["P_cryo"], site_fixed=L["P_site"],
        other_house=L["P_recirc"] - L["P_hcd_el"] - L["P_cryo"] - L["P_site"], DEC_reject_heat=0.4 * ph["P_end"],
        P_recirc=L["P_recirc"], P_net=L["P_net"], Q_eng=L["Q_eng"]).items()}
except Exception as ex:                      # keep the verdict file even if the model import fails
    out["best_point_breakdown_MW"] = {"error": repr(ex)}
json.dump(out, open(os.path.join(RES, "verdict.json"), "w"), indent=1)
print(json.dumps(chk, indent=1))
for g, b in best.items():
    print(g, pick(b, ["L_c", "L_tot", "P_fus", "kill_ratio", "nom_Q_eng", "nom_P_net", "adv_Q_eng", "adv_P_net", "nom_fec037_Q_eng"]))
