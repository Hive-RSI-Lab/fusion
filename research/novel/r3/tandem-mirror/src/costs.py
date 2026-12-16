"""Round-2 cost model (research/novel/r2/cost-scaling/cost_model.py, needs the costingfe venv) on the decisive points of
results/scan.json, plus a check that design.mirror_cryo equals the r2 function. Writes results/costs.json.
Run from the track folder (costingfe ships a types.py that shadows the stdlib if run from its own directory)."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../../.."))
RES = os.path.join(HERE, "..", "results")
sys.path.insert(0, os.path.join(REPO, "research/novel/r2/cost-scaling"))
import cost_model as cm  # noqa: E402

mu0 = 4e-7 * math.pi
CAP_HEAT = 4.149    # M$ per MW of heating source injected (reactor/plant.py c_hcd_MW, PYFECONS)
CAP_DC = 0.3        # M$ per MWe from direct converters [A, scanned 0.15-0.6]


def mirror_cryo_copy(P_f, L, n=2):   # same formula as design.mirror_cryo (kept in step by the check below)
    p = cm.params("mirror")
    return cm.mirror_cryo(P_f, L, n, p)


def cost(ph, led, world=None, cap_dc=CAP_DC, k_end=1.0):
    p = cm.params("mirror", world)
    r_w = ph["a"] + 0.17
    g = cm.cylinder(ph["L_c"], r_w, 1.0, 0.3)
    r_coil = r_w + 1.45
    Am = lambda B, L, r: B * L / mu0 * 2 * math.pi * r / 1e3      # kA m of conductor in a solenoid of field B, length L, radius r
    isl = {"central solenoid coils": cm.coil_cost(Am(ph["B_c"], ph["L_c"], r_coil), p),
           "choke coils": 2 * cm.coil_cost(Am(ph["B_ch"], 1.0, 0.5), p) * p["k_throat"],
           "end-cell and outer-mirror coils": k_end * 2 * cm.coil_cost(Am(1.5 * ph["B_b"], ph["L_p"], 1.5)
                                                                     + Am(3.74 * ph["B_b"], 1.0, 1.0), p),
           "ECRH + NBI + drift-pump sources": CAP_HEAT * led["P_inj"],
           "coil supplies": cm.CA0.c_coil_ps_MW * 2.0,
           "end dumps / direct converters": 2 * 60.0 * (led["P_th"] / 2 / 1000.0) ** 0.5 + cap_dc * led["P_dc"]}
    isl.update(cm.chamber_costs(g))
    c = cm.plant_accounts(p, dict(P_fus=ph["P_fus"], P_th=led["P_th"], P_et=led["P_gross"]), isl, sc=True,
                          P_cryo=led["P_cryo"], V_blanket=g["V_bl"])
    return dict(overnight=float(c["overnight"]), groups={k: float(v) for k, v in c["groups"].items()},
                island={k: float(v) for k, v in isl.items()},
                per_net_kWe=(float(c["overnight"]) / led["P_net"] * 1e3 if led["P_net"] > 1 else None))


def main():
    S = json.load(open(os.path.join(RES, "scan.json")))
    out = {"note": "M$ overnight, r2 cost model, island accounts per costs.py; per_net_kWe in $/W net", "points": {}}
    # cryo check against the r2 function
    sys.path.insert(0, HERE)
    chk = []
    for P_f, L in [(300, 80), (1237, 106)]:
        a = mirror_cryo_copy(P_f, L)
        ours = [x["ours"] for x in S["cryo_check"] if x["P_f"] == P_f and x["L"] == L][0]
        chk.append(dict(P_f=P_f, L=L, r2=a, ours=ours, ratio=ours / a))
    out["cryo_check_r2"] = chk
    for tag in ("shortest_Q1", "shortest_Q15"):
        for b, s in S[tag].items():
            if not s.get("ok"):
                continue
            ph, led = s["phys"], s["led"]["nom"]
            led = dict(led)
            out["points"][f"{tag}_Bch{b}"] = dict(
                B_ch=float(ph["B_ch"]), R_mb0=ph.get("R_mb0", 10.0), B_b=ph["B_b"], L_c=ph["L_c"], L_tot=led["L_tot"], P_fus=ph["P_fus"], Q_eng=led["Q_eng"], P_net=led["P_net"],
                central=cost(ph, led), anchored=cost(ph, led, cm.ANCHOR),
                dc_cap_high=cost(ph, led, cap_dc=0.6)["overnight"], end_cells_x2=cost(ph, led, k_end=2.0)["overnight"])
    # window-edge designs from window.py (attempt 6): best design under 100 m at RB 6.32 and 6.0
    wf = os.path.join(RES, "window.json")
    if os.path.exists(wf):
        for tag, s in json.load(open(wf)).get("cost_points", {}).items():
            ph, led = s["phys"], s["led"]
            out["points"][tag] = dict(
                B_ch=float(ph["B_ch"]), R_mb0=ph.get("R_mb0", 10.0), B_b=ph["B_b"], L_c=ph["L_c"], L_tot=led["L_tot"],
                P_fus=ph["P_fus"], Q_eng=led["Q_eng"], P_net=led["P_net"],
                central=cost(ph, led), anchored=cost(ph, led, cm.ANCHOR),
                dc_cap_high=cost(ph, led, cap_dc=0.6)["overnight"], end_cells_x2=cost(ph, led, k_end=2.0)["overnight"])
    json.dump(out, open(os.path.join(RES, "costs.json"), "w"), indent=1)
    for k, v in out["points"].items():
        print(k, f"L_tot {v['L_tot']:.0f} m P_fus {v['P_fus']:.0f} MW Q {v['Q_eng']:.2f} net {v['P_net']:.0f} MWe "
                 f"overnight {v['central']['overnight']:.0f} M$ (anchored {v['anchored']['overnight']:.0f})")
    print("cryo check", chk)


if __name__ == "__main__":
    main()
