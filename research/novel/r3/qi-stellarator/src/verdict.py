"""Decisive numbers for the README verdict, read from results/ledger.json and results/ledger_size.csv.
Writes results/verdict.json. Kill line: f_ren_net < 0.9 at <beta> 2.76 %. Promote: f_ren_net >= 1.0 and the lab gate
(nominal Q_eng >= 3, adverse Q_eng > 1 with house loads at design size).
Usage: verdict.py (from src/)"""
import csv, json, os
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
L = json.load(open(os.path.join(RES, "ledger.json")))
S = [r for r in csv.DictReader(open(os.path.join(RES, "ledger_size.csv")))]
fl = lambda v: float(v) if v not in (None, "", "None", "nan") else None
SELF = ("flat", "stellaris", "pellet c_pinch 0.0", "pellet c_pinch 1.0")   # density shapes the model makes itself
GAS = ("gas-cal", "gas-cal f_red 8", "gas-cal h_edge 5", "gas-cal no switch")
out = {}

# concept 1: W7-X steady turbulence calibration, self-consistent density
c1 = [r for r in L["fren_at_beta"] if r["model"] in GAS and r["density"] in SELF]
reach = [r for r in c1 if r.get("f_ren_net_at_beta") is not None]
out["c1_gas_cal_self_consistent_density"] = dict(
    f_ren_net_at_beta_range=[min(r["f_ren_net_at_beta"] for r in reach), max(r["f_ren_net_at_beta"] for r in reach)],
    f_ren_net_max_any_heating_if_beta_not_reached=max(r["f_ren_net_at_beta_max"] for r in c1),
    Q_eng_nominal_at_beta_range=[min(r["Q_eng_nominal_at_beta"] for r in reach), max(r["Q_eng_nominal_at_beta"] for r in reach)],
    P_net_at_beta_range=[min(r["P_net_at_beta"] for r in reach), max(r["P_net_at_beta"] for r in reach)],
    P_aux_at_beta_range=[min(r["P_aux_at_beta"] for r in reach), max(r["P_aux_at_beta"] for r in reach)],
    tau_vs_P_exponent_range=[min(r["tau_E_net_vs_P_net_exponent"] for r in c1 if r.get("tau_E_net_vs_P_net_exponent")),
                             max(r["tau_E_net_vs_P_net_exponent"] for r in c1 if r.get("tau_E_net_vs_P_net_exponent"))],
    rows=[{k: r.get(k) for k in ("model", "density", "f_ren_net_at_beta", "P_aux_at_beta", "Q_eng_nominal_at_beta", "P_net_at_beta")} for r in c1])
size_gas_self = [r for r in S if r["model"] == "gas-cal" and r["dens"] == "stellaris"]
out["c1_size_scan_any_pass"] = any(r["passes"] == "True" for r in size_gas_self)
out["c1_size_scan_best"] = L.get("best_Q_eng_size_scans", {}).get("gas-cal / stellaris")

# concept 2: gas-cal with the W7-X post-pellet peaked density held steady
pk = [r for r in L["peaked_density_at_beta"] if r["model"] == "gas-cal"]
out["c2_peaked_stellaris_machine"] = [{k: r.get(k) for k in ("C_scale", "n_avg", "f_ren_net_at_beta", "P_aux_at_beta", "P_fus_at_beta",
                                                            "Q_eng_nominal_at_beta", "P_net_at_beta", "Q_eng_adv_at_beta", "P_net_adv_at_beta")} for r in pk]
def sz(model):
    rows = [r for r in S if r["model"] == model and r["dens"] == "peaked" and r["beta_on_target"] == "True"]
    ok = [r for r in rows if r["passes"] == "True"]
    okk = [r for r in ok if fl(r["f_ren_net"]) >= 0.9]
    ok1 = [r for r in ok if fl(r["f_ren_net"]) >= 1.0]
    keep = ("R0", "B", "P_aux", "beta", "f_ren_net", "P_fus", "Q_eng", "P_net", "Q_eng_adv", "P_net_adv", "P_fus_adv",
            "overnight_M", "COE", "sudo_ok", "Gamma_n_MWm2")
    pick = lambda rs, key: {k: rs and min(rs, key=key)[k] for k in keep} if rs else None
    return dict(f_ren_net_range_on_target=[min(fl(r["f_ren_net"]) for r in rows), max(fl(r["f_ren_net"]) for r in rows)],
                n_on_target=len(rows), n_pass=len(ok), n_pass_and_fren_ge_0p9=len(okk), n_pass_and_fren_ge_1p0=len(ok1),
                smallest_pass=pick(ok, lambda r: (fl(r["R0"]), fl(r["overnight_M"]))),
                cheapest_pass=pick(ok, lambda r: fl(r["overnight_M"])),
                smallest_pass_fren_ge_0p9=pick(okk, lambda r: (fl(r["R0"]), fl(r["overnight_M"]))),
                cheapest_pass_fren_ge_0p9=pick(okk, lambda r: fl(r["overnight_M"])),
                smallest_pass_fren_ge_1p0=pick(ok1, lambda r: (fl(r["R0"]), fl(r["overnight_M"]))),
                cheapest_pass_fren_ge_1p0=pick(ok1, lambda r: fl(r["overnight_M"])),
                stellaris_machine=[{k: r[k] for k in keep} for r in rows if fl(r["R0"]) == 12.74 and fl(r["B"]) == 9.0])
out["c2_size_scan_gas_cal_peaked"] = sz("gas-cal")
# concept 3: pellet-cal (W7-X post-pellet transient confinement held steady), upper bracket
out["c3_pellet_cal_fren_at_beta"] = [{k: r.get(k) for k in ("density", "f_ren_net_at_beta", "Q_eng_nominal_at_beta", "P_net_at_beta")}
                                     for r in L["fren_at_beta"] if r["model"] == "pellet-cal"]
out["c3_size_scan_pellet_cal_peaked"] = sz("pellet-cal")
out["c3_best_pellet_cal_stellaris_shape_size_scan"] = L.get("best_Q_eng_size_scans", {}).get("pellet-cal / stellaris")
out["stellaris_paper_point_if_fren_1"] = {k: L["stellaris_paper_point"][k] for k in ("Q_eng", "P_net", "Q_eng_adv", "P_net_adv", "overnight_M", "COE")}
# global power balance of every converged reactor solve (round-3 review: the first version created P_ei of energy)
def _walk(x):
    if isinstance(x, dict):
        if "balance_rel" in x:
            yield x
        for v in x.values():
            if isinstance(v, (dict, list)):
                yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)
bal, bal_clamped = [], []
for f in ("reactor_scan.json", "reactor_size.json", "reactor_peaked.json", "reactor_size_peaked.json"):
    fp = os.path.join(RES, f)
    if os.path.exists(fp):
        for r in _walk(json.load(open(fp))):
            if not (r.get("converged") and r.get("balance_rel") is not None and r["balance_rel"] == r["balance_rel"]):
                continue
            # solves whose Te0 or Ti0 sits on the solver's 80 keV clip are thermal runaways (beta ~ 0.2, far above
            # the 2.76 % operating point); the clip removes energy, so they cannot balance. None of them is used
            # in a verdict (fren_at_beta interpolates between solves bracketing beta = 2.76 %).
            clamped = max(r.get("Te0") or 0, r.get("Ti0") or 0) >= 79.9
            (bal_clamped if clamped else bal).append((abs(r["balance_rel"]), r.get("beta")))
out["power_balance_all_converged_solves"] = dict(
    n=len(bal), max_abs_rel=max(b for b, _ in bal) if bal else None,
    n_above_1pct=sum(b > 0.01 for b, _ in bal),
    n_above_1pct_with_beta_lt_0p06=sum(b > 0.01 for b, be in bal if be is not None and be < 0.06),
    max_abs_rel_beta_lt_0p06=max((b for b, be in bal if be is not None and be < 0.06), default=None),
    n_clamped_at_80keV_excluded=len(bal_clamped),
    clamped_beta_min=min((be for _, be in bal_clamped if be is not None), default=None))
# check: chi_e/chi_i sensitivity with C_an refitted on W7-X (cei_recal.py)
fp = os.path.join(RES, "cei_recal.json")
if os.path.exists(fp):
    cr = json.load(open(fp))
    out["c1_c_ei_recalibrated"] = dict(C_an={k: v["C_an"] for k, v in cr["w7x"].items()},
                                       f_ren_net_at_beta={f'{c["model"]} / {c["density"]}': c["f_ren_net_at_beta"] for c in cr["curves"]},
                                       max_f_ren_net_at_beta=max(c["f_ren_net_at_beta"] for c in cr["curves"] if c["f_ren_net_at_beta"] is not None))
json.dump(out, open(os.path.join(RES, "verdict.json"), "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if not k.endswith("rows")}, indent=1, default=float)[:6000])
