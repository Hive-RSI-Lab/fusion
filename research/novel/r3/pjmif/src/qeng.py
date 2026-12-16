"""PJMIF whole-plant ledger with the round-3 measured liner quality folded in.

Reads (any may be missing; missing inputs are reported as pending, never filled by hand):
  results/gain_thickness.json  own LH17 1-D model: gain vs liner thickness at 18.19 g Xe (lh17_runs.py)
  results/gain_profiles.json   gain on the liner profiles jet3d delivers at r = 4.5 cm (lh17_runs.py)
  results/target.json          jet3d sector runs: ideal 1 cm liner + measured jet-scale pattern -> yield, rms at stagnation
  results/conv.json, merge.json  jet3d merging: arriving ram/impulse asymmetry vs resolution, jet count, Mach
Writes results/qeng.json.

Ledger (per shot, f_rep = 1 Hz so MJ/shot = MW), house loads at reactor/plant.py conventions:
  E_fus  = G E_L                    E_L = 27.7 MJ liner kinetic energy (LH17 case 2a, Table II) [X]
  P_th   = M_n f_n E_fus + (1-f_n) E_fus + E_L + E_tgt (all liner/target energy ends as wall heat) + f_pump_heat P_pump
  P_gross= eta_th P_th
  P_recirc = E_L/eta_wp + E_tgt/eta_tgt + P_pump + P_fuel + P_site_fixed + P_site_var + P_xe
  Q_eng  = P_gross / P_recirc;  net = P_gross - P_recirc
House loads (pump, fuel, site, Xe plant) are sized at the design point (G = 22) and held there for degraded cases.
"""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results")
def load(n):
    f = os.path.join(RES, n)
    return json.load(open(f)) if os.path.exists(f) else None

# ---------------- inputs (tags: [M] measured, [X] source model/extrapolation, [A] assumption with scan range, [N] own)
P = dict(
    E_L=27.7,          # MJ liner KE, LH17 Table II case 2a [X]
    G_ref=22.0,        # LH17 Table II case 2a gain [X]
    G_adv_ratio=2.4 / 22.0,  # LH17 case 2d (raised end losses) / case 2a [X]
    f_rep=1.0,         # Hz, LH17 eq. 49 chamber sizing [X]
    f_n=0.8,           # D-T neutron energy share
    M_n=1.2, M_n_adv=1.1,     # blanket multiplication, plant.py default 1.2 [E]; adverse 1.1 [A]
    eta_th=0.40,       # lab gate
    eta_wp=0.5,        # wall-plug -> liner KE, lab gate nominal (LH17 cites >50 % guns [X])
    eta_wp_adv=0.9 * 0.5 * 1e-6 * 55e3 ** 2 / 6e3,   # charger 0.9 x PLX 1 mg at 55 km/s from 6 kJ/gun = 0.227 [M-derived]
    E_tgt=0.133,       # MJ target plasma energy: 3/2 n k (Te+Ti) V + B^2/2mu0 V at RT 3.5 cm, 100 eV, 10.8 T, n from 6e-5 g/cc DT [N]
    eta_tgt=0.10,      # target formation wall-plug efficiency [A, scan 0.03-0.3]
    f_pump=0.01, f_pump_heat=0.9,   # plant.py [A/KUANG]
    p_fuel=15.2 / 2000,             # plant.py tritium plant + vacuum per MW fusion [E]
    P_site_ref=70.6, R_site_ref=8.94,  # plant.py site load scaled by size^2 [E]
    R_plant=6.0,       # m: PJMIF chamber 5 m (LH17 Rw) + 1 m blanket, used in place of R0 [A, scan 4-9]
    f_site=0.0435,     # plant.py thermal-power-scaled auxiliaries [E]
    P_xe=1.0,          # MWe Xe recovery, purification, recompression + gun gas feed [A, scan 0.1-5]; hand estimate of
                       # Xe compression alone ~0.1 MW at 18 g/s
    m_xe_g=18.19,      # g Xe per shot (LH17 2a) [X]
    xe_world_t_yr=70.0,  # world Xe production 12 million L in 2024 and 2025 (USGS MCS 2026, helium and rare gases sheet) [M] x 5.894 g/L [N]
    sig_v_meas=0.058,  # HyperJet shot-to-shot velocity variance 5.8 % (OSTI 1808879) [M]
    sig_m_meas=0.12,   # HyperJet mass variance 12 % [M]
    Rw_cm=500.0, v_cm_us=5.5, LL0_cm=1.0,
    N_guns=150,        # nominal jet count used in the merging runs [A]; LH17 discusses ~ hundreds
    gun_life_shots=20e6,  # guns + first wall replaced "after approximately every 20 million shots (~7 months)" (Hsu, Open Access Government) [X]
)

def ledger(G, eta_wp, M_n, design=None, p=P):
    E_L = p["E_L"]; E_f = G * E_L
    if design is None:
        design = dict(G=p["G_ref"], M_n=p["M_n"])
    # house loads at design size
    Ef_d = design["G"] * E_L
    Pth_d0 = design["M_n"] * p["f_n"] * Ef_d + (1 - p["f_n"]) * Ef_d + E_L + p["E_tgt"]
    P_pump = p["f_pump"] * Pth_d0
    Pth_d = Pth_d0 + p["f_pump_heat"] * P_pump
    P_fuel = p["p_fuel"] * Ef_d * p["f_rep"]
    P_sitef = p["P_site_ref"] * (p["R_plant"] / p["R_site_ref"]) ** 2
    P_sitev = p["f_site"] * Pth_d
    P_house = P_pump + P_fuel + P_sitef + P_sitev + p["P_xe"]
    # actual operation
    P_th = (M_n * p["f_n"] * E_f + (1 - p["f_n"]) * E_f + E_L + p["E_tgt"]) * p["f_rep"] + p["f_pump_heat"] * P_pump
    P_gross = p["eta_th"] * P_th
    P_drive = (E_L / eta_wp + p["E_tgt"] / p["eta_tgt"]) * p["f_rep"]
    P_rec = P_drive + P_house
    return dict(G=G, P_fus_MW=E_f * p["f_rep"], P_th_MW=P_th, P_gross_MWe=P_gross, P_drive_MWe=P_drive,
                P_house_MWe=P_house, house=dict(pump=P_pump, tritium_vacuum=P_fuel, site_fixed=P_sitef, site_thermal=P_sitev, xenon=p["P_xe"]),
                Q_eng=P_gross / P_rec, net_MWe=P_gross - P_rec)

def G_for(Q, eta_wp, M_n):
    lo, hi = 0.0, 1e4
    for _ in range(200):
        m = 0.5 * (lo + hi)
        if ledger(m, eta_wp, M_n)["Q_eng"] < Q: lo = m
        else: hi = m
    return hi

def r2_qeng(G, eta_gun):
    """round-2 ledger (focus-jets-ct common.q_eng, no house loads) reproduced as a check"""
    eta_th, M, eta_ch, f_aux, f_n = 0.40, 1.15, 0.90, 0.05, 0.8
    E_heat = M * f_n * G + (1 - f_n) * G + 1.0
    return eta_th * E_heat / (1.0 / eta_gun / eta_ch + f_aux * eta_th * E_heat)

def gain_of_thickness(tab):
    """log-linear interpolation of the own-model gain vs thickness (18.19 g, 55 km/s)"""
    L = np.array([r["LL_cm"] for r in tab]); g = np.array([max(r["gain"] or 1e-12, 1e-12) for r in tab])
    def f(LL):
        LL = min(max(LL, L[0]), L[-1]); return float(np.exp(np.interp(LL, L, np.log(g))))
    return f, dict(zip(L.tolist(), g.tolist()))

def main():
    out = dict(inputs=P, notes=[])
    # check: round-2 ledger numbers
    out["r2_check"] = {f"G{G}_eta{e}": round(r2_qeng(G, e), 3) for G in (22.0, 23.5) for e in (0.24, 0.5)}
    # ---------- gain model
    gt = load("gain_thickness.json"); gfun, gtab = gain_of_thickness(gt) if gt else (None, None)
    g1 = gfun(P["LL0_cm"]) if gfun else None
    out["gain_vs_thickness"] = gtab
    # ---------- jitter: radial spread of jet arrival from shot-to-shot velocity scatter (low-l, not in the sector model)
    jit = []
    for s in (0.001, 0.002, 0.005, 0.01, 0.0145, 0.02, 0.058):   # 0.0145 = 5.8 % read as a full range (range/4)
        sr = P["Rw_cm"] * s; LLe = math.sqrt(P["LL0_cm"] ** 2 + 12 * sr ** 2)
        G = P["G_ref"] * gfun(LLe) / g1 if gfun else None
        jit.append(dict(sigma_v_over_v=s, sigma_r_cm=sr, arrival_spread_us=sr / P["v_cm_us"], LL_eff_cm=LLe, G_eff=G,
                        Q_eng_nom=ledger(G, P["eta_wp"], P["M_n"])["Q_eng"] if G is not None else None))
    for st in (0.1, 0.3, 1.0):   # firing-time jitter (us)
        sr = P["v_cm_us"] * st; LLe = math.sqrt(P["LL0_cm"] ** 2 + 12 * sr ** 2)
        G = P["G_ref"] * gfun(LLe) / g1 if gfun else None
        jit.append(dict(sigma_t_us=st, sigma_r_cm=sr, LL_eff_cm=LLe, G_eff=G))
    out["jitter"] = jit
    if gfun:   # velocity control needed for the 1 cm liner to keep G_eff = G needed for Q_eng = 1 (nominal ledger)
        need = {}
        for Q in (1.0, 2.0):
            Gq = G_for(Q, P["eta_wp"], P["M_n"]); lo, hi = P["LL0_cm"], 45.0
            for _ in range(100):
                m = 0.5 * (lo + hi)
                if P["G_ref"] * gfun(m) / g1 >= Gq: lo = m
                else: hi = m
            sr = math.sqrt(max(lo ** 2 - P["LL0_cm"] ** 2, 0) / 12)
            need[f"Q{Q:g}"] = dict(G=Gq, LL_eff_max_cm=lo, sigma_r_max_cm=sr, sigma_v_over_v_max=sr / P["Rw_cm"],
                                   sigma_t_max_us=sr / P["v_cm_us"])
        out["jitter_control_needed"] = need
    out["jitter_note"] = ("arrival spread sigma_r = Rw sigma_v/v; folded as an rms-equivalent 1-D thickness LL_eff = sqrt(LL0^2 + 12 sigma_r^2) "
                          "(a top hat of width L has rms L/sqrt(12)). This is a proxy: the real effect is a low-l arrival asymmetry, "
                          "which a 1-D model cannot represent and which is at least as harmful. sigma_v/v for sigma_r = LL0/sqrt(12): "
                          f"{P['LL0_cm'] / math.sqrt(12) / P['Rw_cm']:.2e}")
    # ---------- delivered liner thickness and gain (jet3d -> lh17)
    gp = load("gain_profiles.json") or []
    byc = {r["case"]: r for r in gp}
    pick = [c for c in ("conv_nt10_nr160", "shell_M28.7_cap37_L10_ch0") if c in byc]
    nomprof = byc[pick[0]] if pick else None
    best = max((r for r in gp if r.get("gain") is not None and r["thick_10_90_cm"] > 0.5), key=lambda r: r["gain"], default=None)
    out["delivered_profile"] = dict(nominal=nomprof, best_physical=best,
        note="best_physical excludes the M200 L30 chirp 0.3 shell (10-90 % width 0.13 cm, gain 51): M200 Xe at 55 km/s needs "
             "T ~ 0.06 eV (not a plasma) and a 30 % designed velocity chirp per jet; it is reported separately")
    out["chirp_M200_outlier"] = byc.get("shell_M200_cap200_L30_ch0.3")
    # ---------- asymmetry measured by jet3d
    conv = load("conv.json") or {}; mq = load("mergeq.json") or {}; mf = load("merge.json") or {}
    # fine-grid scan (nt10 nr160) where it exists, else the coarse-grid one (nt6 nr80); source recorded per entry
    merge = {k: dict(v, grid=f"nt{v['args']['nt']}_nr{v['args']['nr']}") for k, v in list(mq.items()) + list((load("mergeq2.json") or {}).items()) if "error" not in v}
    merge.update({k: dict(v, grid="nt10_nr160") for k, v in mf.items() if "error" not in v})
    tgt = dict(load("target.json") or {}); tgt.update(load("targetlo.json") or {}); t1 = load("target1d.json") or {}
    out["conv"] = {k: {a: v.get(a) for a in ("rms_q", "rms_cell", "f_far", "t_rms_us", "KE_frac", "thick_fwhm_cm", "error")} for k, v in conv.items()}
    out["merge"] = {k: {a: v.get(a) for a in ("N", "rms_q", "rms_cell", "f_far", "t_rms_us", "KE_frac", "thick_fwhm_cm", "error", "grid")} | {"args": v.get("args")} for k, v in merge.items()}
    # jet count for rms_q < 0.1: best (lowest) rms_q over jet width fr at each N on the base grid nt6 nr80
    jc = dict(by_N={}, note="rms_q = 2x2-quadrant rms of the arriving impulse per cell (saturates at sqrt(3)=1.73); best over fr 0.3/0.6/1.0")
    for k, v in merge.items():
        if not k.startswith("N") or v.get("rms_q") is None or v["grid"] not in ("nt6_nr80", "nt10_nr160"): continue
        N = int(v["args"]["N"]); b = jc["by_N"].get(N)
        if b is None or v["rms_q"] < b["rms_q"]: jc["by_N"][N] = dict(rms_q=v["rms_q"], fr=v["args"]["fr"], f_far=v.get("f_far"), thick_fwhm_cm=v.get("thick_fwhm_cm"))
    jc["by_N"] = dict(sorted(jc["by_N"].items()))
    below = [N for N, b in jc["by_N"].items() if b["rms_q"] < 0.1]
    jc["N_first_below_0p1"] = min(below) if below else None
    jc["N_max_scanned"] = max(jc["by_N"]) if jc["by_N"] else None
    pts = [(N, b["rms_q"]) for N, b in jc["by_N"].items()]
    if len(pts) >= 2 and not below:   # extrapolate on the last two points only, a lower bound on N if the fall continues
        (n1, r1), (n2, r2) = pts[-2], pts[-1]
        if r2 < r1: jc["N_for_0p1_extrapolated_last2"] = float(n2 * math.exp(math.log(0.1 / r2) / (math.log(r2 / r1) / math.log(n2 / n1))))
    jc["resolution_check"] = {k: dict(rms_q=v.get("rms_q"), grid=v["grid"]) for k, v in merge.items() if k.endswith("_nt10")}
    out["jet_count"] = jc
    # target: yield vs imposed jet-scale rms
    yo = {}
    if "uniform" in tgt and tgt["uniform"].get("Yn"):
        Y0 = tgt["uniform"]["Yn"]
        for k, v in tgt.items():
            if v.get("Yn") is not None:
                yo[k] = dict(Yn=v["Yn"], YOC=v["Yn"] / Y0, CR=v.get("CR"), rms_stag=v.get("rms_stag"), Tstag_eV=v.get("Tstag_eV"),
                             Pmean_max=v.get("Pmean_max"))
    for k, v in yo.items():   # the yield degradation as a plant: G = G_ref x YOC (same burn physics as the uniform run)
        v["Q_eng_nom"] = ledger(P["G_ref"] * v["YOC"], P["eta_wp"], P["M_n"])["Q_eng"]
        v["net_MWe_nom"] = ledger(P["G_ref"] * v["YOC"], P["eta_wp"], P["M_n"])["net_MWe"]
    out["target"] = yo; out["target1d"] = t1
    # arriving pattern rms (same jet-scale shape) that keeps the fuel rms at stagnation <= 10 %
    sc = sorted((float(k[3:]), v["rms_stag"]) for k, v in tgt.items() if k.startswith("rms") and v.get("rms_stag") is not None and float(k[3:]) <= 0.5)
    thr = None
    for (a0, s0), (a1, s1) in zip(sc, sc[1:]):
        if s0 <= 0.1 < s1: thr = float(math.exp(math.log(a0) + (math.log(0.1) - math.log(s0)) / (math.log(s1) - math.log(s0)) * (math.log(a1) - math.log(a0))))
    out["stagnation_threshold"] = dict(points=sc, arriving_rms_for_stag_0p1=thr,
        below_all=bool(sc and sc[0][1] > 0.1), note="if below_all, every imposed pattern already gives > 10 % at stagnation")
    rms_meas = None; yoc_meas = None
    ms = [k for k in yo if k.startswith("rms") and k not in ("rms0.050", "rms0.100", "rms0.200", "rms0.500")]
    if ms:
        rms_meas = float(ms[0][3:]); yoc_meas = yo[ms[0]]["YOC"]; out["target_measured_case"] = ms[0]
    # ---------- asymmetry verdict input
    rq = [v.get("rms_q") for k, v in conv.items() if v.get("rms_q") is not None]
    out["asymmetry"] = dict(
        arriving_impulse_rms_q=dict(values=rq, min=min(rq) if rq else None),
        merge_scan_rms_q=dict(min=min([v["rms_q"] for v in merge.values() if v.get("rms_q") is not None], default=None),
                              argmin=min(((v["rms_q"], k) for k, v in merge.items() if v.get("rms_q") is not None), default=(None, None))[1],
                              n_below_0p1=sum(1 for v in merge.values() if (v.get("rms_q") or 9) < 0.1), n_cases=len(merge)),
        pattern_rms_at_target=rms_meas, YOC_measured_pattern=yoc_meas,
        rms_at_stagnation=yo.get(ms[0], {}).get("rms_stag") if ms else None,
        kill_threshold=0.10)
    # ---------- ledger cases
    cases = {}
    def row(name, G, cond):
        n = ledger(G, P["eta_wp"], P["M_n"]); a = ledger(G * P["G_adv_ratio"], P["eta_wp_adv"], P["M_n_adv"])
        cases[name] = dict(G_nominal=G, conditions=cond, Q_eng_nom=n["Q_eng"], net_MWe_nom=n["net_MWe"], P_fus_MW=n["P_fus_MW"],
                           Q_eng_adv=a["Q_eng"], net_MWe_adv=a["net_MWe"], ledger_nom=n, ledger_adv=a)
    row("C_reference_ideal_1cm", P["G_ref"], "LH17 ideal 1 cm uniform liner, G 22; round-2 inputs with lab house loads")
    if yoc_meas is not None:
        row("B_ideal_1cm_with_measured_jet_pattern", P["G_ref"] * yoc_meas, f"1 cm liner carrying the jet3d pattern (rms {rms_meas}) -> YOC {yoc_meas:.3g}")
    if nomprof is not None and g1:
        fth = (nomprof["gain"] or 0.0) / g1
        row("A_as_delivered_thickness", P["G_ref"] * fth, f"jet3d delivered profile {nomprof['case']} (10-90 % {nomprof['thick_10_90_cm']:.1f} cm) through lh17; ratio to 1 cm {fth:.3g}")
        if yoc_meas is not None:
            row("A_as_delivered_thickness_and_pattern", P["G_ref"] * fth * yoc_meas, "A x YOC of the measured pattern")
    if gfun:
        j = [x for x in jit if x.get("sigma_v_over_v") == P["sig_v_meas"]][0]
        row("J_ideal_1cm_with_measured_velocity_jitter", j["G_eff"], f"HyperJet 5.8 % velocity scatter -> sigma_r {j['sigma_r_cm']:.0f} cm -> LL_eff {j['LL_eff_cm']:.0f} cm")
    out["cases"] = cases
    # ---------- verdict rule of the track: kill if liner asymmetry > 10 % at stagnation; promote if nominal Q_eng >= 2 with it folded in
    a = out["asymmetry"]; st = out["stagnation_threshold"]
    stag_meas = [v["rms_stag"] for k, v in tgt.items() if k.startswith("rms") and v.get("rms_stag") is not None]
    kill_reasons = []
    # joint test per merging case: uniformity (rms_q) and delivered thickness (FWHM -> own-model gain -> Q_eng)
    joint = {}
    for k, v in merge.items():
        if v.get("rms_q") is None or not v.get("thick_fwhm_cm") or not gfun: continue   # FWHM 0 = diagnostic failed
        G = P["G_ref"] * gfun(v["thick_fwhm_cm"]) / g1
        joint[k] = dict(rms_q=v["rms_q"], thick_fwhm_cm=v["thick_fwhm_cm"], G_from_thickness=G,
                        Q_eng_nom_thickness_only=ledger(G, P["eta_wp"], P["M_n"])["Q_eng"], grid=v["grid"])
    unif = {k: j for k, j in joint.items() if j["rms_q"] < 0.1}
    out["merge_joint"] = dict(cases=joint, uniform_cases=sorted(unif), thick_min_cm=min((j["thick_fwhm_cm"] for j in joint.values()), default=None),
        note="G_from_thickness = G 22 x gain(FWHM)/gain(1 cm), own LH17 model, before any asymmetry penalty")
    ok_both = [k for k, j in unif.items() if j["Q_eng_nom_thickness_only"] >= 1]
    if a["merge_scan_rms_q"]["min"] is not None and a["merge_scan_rms_q"]["min"] > 0.1:
        kill_reasons.append(f"arriving jet-scale impulse rms >= {a['merge_scan_rms_q']['min']:.2f} in every merging case (N <= {jc.get('N_max_scanned')})")
    elif joint and not ok_both:
        kill_reasons.append("the only merging cases with arriving rms < 0.10 (" + ", ".join(f"{k}: rms {unif[k]['rms_q']:.3f}, FWHM {unif[k]['thick_fwhm_cm']:.0f} cm"
                            for k in sorted(unif)) + f") deliver a liner too thick for Q_eng >= 1; all cases have FWHM >= {out['merge_joint']['thick_min_cm']:.0f} cm vs 1 cm needed")
    if unif and st.get("arriving_rms_for_stag_0p1") is not None and min(j["rms_q"] for j in unif.values()) > st["arriving_rms_for_stag_0p1"]:
        kill_reasons.append(f"arriving rms {min(j['rms_q'] for j in unif.values()):.3f} exceeds the {st['arriving_rms_for_stag_0p1']:.3f} that keeps stagnation rms <= 0.10")
    if st["points"] and st["below_all"]:
        kill_reasons.append(f"fuel rms at stagnation {min(stag_meas):.2f}-{max(stag_meas):.2f} even for an arriving pattern of {st['points'][0][0]:.3g} rms")
    best_nom = max((c["Q_eng_nom"] for k, c in cases.items() if not k.startswith("C_")), default=None)
    out["verdict"] = dict(kill=bool(kill_reasons), kill_reasons=kill_reasons,
                          promote=bool(best_nom is not None and best_nom >= 2 and not kill_reasons),
                          best_nominal_Q_eng_with_measured_inputs=best_nom,
                          reference_ideal_Q_eng=cases["C_reference_ideal_1cm"]["Q_eng_nom"])
    # adverse corner pieces, one at a time (reference G 22 otherwise)
    out["adverse_components"] = dict(
        gun_only=ledger(P["G_ref"], P["eta_wp_adv"], P["M_n"])["Q_eng"],
        end_loss_only=ledger(P["G_ref"] * P["G_adv_ratio"], P["eta_wp"], P["M_n"])["Q_eng"],
        blanket_only=ledger(P["G_ref"], P["eta_wp"], P["M_n_adv"])["Q_eng"])
    out["G_needed"] = dict(nominal_Q1=G_for(1, P["eta_wp"], P["M_n"]), nominal_Q3=G_for(3, P["eta_wp"], P["M_n"]),
                           adverse_Q1=G_for(1, P["eta_wp_adv"], P["M_n_adv"]),
                           note="G at which Q_eng = 1 or 3, house loads held at the G 22 design size")
    # sensitivity of the reference case to the scanned assumptions
    sens = {}
    for key, vals in (("R_plant", (4.0, 9.0)), ("eta_tgt", (0.03, 0.3)), ("P_xe", (0.1, 5.0))):
        for v in vals:
            q = dict(P); q[key] = v; sens[f"{key}={v}"] = ledger(P["G_ref"], P["eta_wp"], P["M_n"], p=q)["Q_eng"]
    out["sensitivity_reference"] = sens
    # ---------- rep rate, gun life, xenon
    yr = 3.156e7 * 0.8   # 80 % availability [A]
    shots_yr = P["f_rep"] * yr
    out["operations"] = dict(f_rep_Hz=P["f_rep"], shots_per_year_at_80pct=shots_yr,
        gun_life_shots=P["gun_life_shots"], gun_life_years=P["gun_life_shots"] / shots_yr,
        gun_replacements_per_year=P["N_guns"] * shots_yr / P["gun_life_shots"],
        guns_N=P["N_guns"], xe_circulated_t_per_yr=P["m_xe_g"] * shots_yr / 1e6,
        xe_world_production_t_per_yr=P["xe_world_t_yr"],
        xe_inventory_note="Xe must be recovered at > 99.9 %: the plant circulates ~6-8x world production per year",
        chamber_heat_flux_MW_m2=(P["G_ref"] + 1) * P["E_L"] * P["f_rep"] / (4 * math.pi * (P["Rw_cm"] / 100) ** 2))
    json.dump(out, open(os.path.join(RES, "qeng.json"), "w"), indent=1, default=float)
    # print
    print("round-2 check:", out["r2_check"])
    for k, c in cases.items():
        print(f"{k:45s} G {c['G_nominal']:.3g}  Q_eng nom {c['Q_eng_nom']:.3f} ({c['net_MWe_nom']:+.0f} MWe)  adv {c['Q_eng_adv']:.3f} ({c['net_MWe_adv']:+.0f} MWe)")
    print("G needed:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in out["G_needed"].items()})
    print("jitter:", [(x.get("sigma_v_over_v", x.get("sigma_t_us")), round(x["LL_eff_cm"], 1), x["G_eff"]) for x in jit])
    print("jitter control needed:", out.get("jitter_control_needed")); print("adverse pieces:", out["adverse_components"]); print("jet count:", jc); print("asymmetry:", out["asymmetry"]); print("stagnation:", out["stagnation_threshold"]); print("verdict:", out["verdict"]); print("ops:", out["operations"]); print("sens:", sens)

if __name__ == "__main__":
    main()
