"""Whole-plant ledger of the QI stellarator on the lab's reactor/plant.py conventions (read-only import), and the
analysis of the transport scans: f_ren at reactor beta, power degradation, Q_eng nominal and adverse, smallest passing
machine.

Inputs: results/reactor_scan.json, results/reactor_size.json (reactor.py). Output: results/ledger.json,
results/ledger_size.csv, results/fren_at_beta.csv.

Stellarator house loads on plant.py's own formulas, rescaled from the tokamak geometry to the stellarator's [N]:
  - cryoplant: plant.py scales the 20 K static and 80 K shield heat by (R0/3.3)^2 (ARC, aspect ratio 2.9). The cold
    surface of a coil set scales as R0 (a + d_coil); a stellarator coil set has more coils, joints and supports per
    unit surface, so K_CRYO = 1.5 (scanned 1-3) multiplies it. Nuclear heat into the cold mass stays plant.py's
    3.3e-5 of neutron power.
  - magnet supplies: plant.py's 2 MW (ARC) times the same cold-surface factor.
  - buildings and site: plant.py scales EU-DEMO's 70.6 MW by (R0/8.94)^2; that is the hall footprint of a tokamak
    at aspect ratio 3.1. Here it scales with the outer radius squared, (R0 + a + d_coil)^2 over EU-DEMO's.
  - pumping (1 % of thermal), tritium plant (15.2 MW per 2000 MW fusion), BOP (4.35 % of thermal): plant.py as is.
  - heating wall-plug 0.5 nominal (lab gate), 0.40 adverse; eta_th 0.40; M_n 1.2; steady state (no CS).
  - adverse corner = plant.r2_corner: wall-plug 0.40, cryoplant x2 of nominal, house loads held at design size, with
    the adverse-plasma fusion power from reactor.py (chi_an x C_ADV, same machine, density and heating).
Cost: plant.cost with kappa 1 and no CS/PF (f_pf 0); REBCO cost per kA.m x K_COIL = 2 (scanned 1.5-3) for
non-planar coils (longer conductor per ampere-turn, peak field ~2 B0 against B0 R0/R_in of a tokamak TF) [A].
"""
import csv, json, math, os, sys
from dataclasses import replace
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "reactor"))
import plant as P   # noqa: E402

BETA_REACTOR = 0.0276          # Stellaris point A <beta> [X]
D_COIL = 1.75                  # plasma edge to coil winding, m: plant.py d_out (ARC) [X]; Stellaris ~1.5-1.8 m [A]
A_DEMO = 2.88                  # EU-DEMO minor radius, m [X] (R0 8.94 m, plant.py R0_site_ref)
K_CRYO, K_COIL = 1.5, 2.0
GATE_NOM, GATE_ADV = 3.0, 1.0
BETA_MAX = 0.05                # validity cap on <beta>: W7-X/HSX-class QI stability limit ~4-5 % [A, scanned 4-6 %]
# Models kept out of the verdict: 'local gB' has a W7-X power degradation of P^-0.31 (ISS04 -0.61) and runs to beta
# 20 %; the 'powerlaw' fit is a W7-X fit with no size or field dependence (not transferable to R 12.7 m) [N]
NOT_VERDICT = ("gas-cal local gB", "gas-cal powerlaw")


def stell_assumptions(R0, a, k_cryo=K_CRYO, eta_heat=0.5, site="footprint"):
    base = P.Assumptions()
    tok = (R0 / 3.3) ** 2
    st = R0 * (a + D_COIL) / (3.3 * (1.13 + D_COIL)) * k_cryo
    if site == "footprint":
        site_eff = base.P_site_ref * ((R0 + a + D_COIL) / (base.R0_site_ref + A_DEMO + D_COIL)) ** 2
    else:                       # plant.py's own R0^2
        site_eff = base.P_site_ref * (R0 / base.R0_site_ref) ** 2
    return replace(base, eta_heat=eta_heat, q_static_kW=base.q_static_kW * st / tok, q_shield_kW=base.q_shield_kW * st / tok,
                   P_magnet_ps=base.P_magnet_ps * st, P_site_ref=site_eff * (base.R0_site_ref / R0) ** 2), st


def plant_point(R0, a, B, P_fus, P_aux, P_fus_adv=None, k_cryo=K_CRYO, k_coil=K_COIL, site="footprint", with_cost=True):
    asm, st = stell_assumptions(R0, a, k_cryo, site=site)
    op = P.OperatingPoint(P_fus=max(P_fus, 1e-6), P_heat=max(P_aux, 0.0), R0=R0, a=a, kappa=1.0, B0=B,
                          heating={"ECRH": 1.0}, name="QI")
    nom, adv = P.r2_corner(op, asm, P_fus_adverse=max(P_fus_adv if P_fus_adv is not None else P_fus, 1e-6),
                           P_heat_adverse=max(P_aux, 0.0) or None)
    if P_aux == 0.0:        # r2_corner treats 0 as 'not given'; keep it 0
        op2 = replace(op, P_fus=max(P_fus_adv if P_fus_adv is not None else P_fus, 1e-6), P_heat=0.0)
        adv = P.power_ledger(op2, replace(asm, eta_heat=0.40, P_cryo_override=2 * nom["P_cryo"]))
    out = dict(Q_eng=nom["Q_eng"], P_net=nom["P_net"], P_gross=nom["P_gross"], P_recirc=nom["P_recirc"],
               P_cryo=nom["P_cryo"], cold_surface_factor=st, breakdown={k: round(v, 2) for k, v in nom["breakdown"].items()},
               Q_eng_adv=adv["Q_eng"], P_net_adv=adv["P_net"])
    if with_cost:
        ca = replace(P.CostAssumptions(), c_hts_kAm=P.CostAssumptions().c_hts_kAm * k_coil, f_pf=0.0)
        c = P.cost(op, nom, ca)
        out.update(overnight_M=c["overnight"], per_kWe_net=c["per_kWe_net"], COE=c["COE"],
                   coil_M=c["accounts"]["22.01.03 TF coils"])
    out["passes"] = bool(out["Q_eng"] >= GATE_NOM and out["Q_eng_adv"] > GATE_ADV)
    return out


def _key(s):
    """(model, density label + the inputs that differ from reactor.BASE)."""
    from reactor import BASE
    d = s["dens"] + (f" c_pinch {s.get('c_pinch', 0.0)}" if s["dens"] == "pellet" else "")
    skip = ("group", "model", "P_aux", "dens", "c_pinch", "R", "a", "B", "V", "seed_T")
    extra = {k: v for k, v in s.items() if k not in skip and k in BASE and v != BASE[k]}
    return s["model"], d + "".join(f" {k}={v:g}" if isinstance(v, float) else f" {k}={v}" for k, v in sorted(extra.items()))


def fren_at_beta(rows, groups=("beta", "powerlaw")):
    """Per (model, density) curve of the 'beta' group: f_ren_net and P_aux interpolated at beta 2.76 %, power degradation."""
    curves = {}
    for r in rows:
        s = r.get("spec", {})
        if s.get("group") not in groups or not r.get("ok"):
            continue
        curves.setdefault(_key(s), []).append(r)
    out = []
    for (m, d), rs in sorted(curves.items()):
        rs = sorted(rs, key=lambda r: r["beta"])
        b = np.array([r["beta"] for r in rs]); f = np.array([r["f_ren_net"] for r in rs])
        fa = np.array([r["f_ren_abs"] for r in rs]); pa = np.array([r["spec"]["P_aux"] for r in rs])
        pf = np.array([r["P_fus"] for r in rs]); pn = np.array([r["P_net_heat"] for r in rs])
        tau = np.array([r["tau_E_net"] for r in rs])
        reach = b.max() >= BETA_REACTOR and b.min() <= BETA_REACTOR
        row = dict(model=m, density=d, n_ok=len(rs), beta_min=float(b.min()), beta_max=float(b.max()), reaches_beta=bool(reach),
                   f_ren_net_at_beta=float(np.interp(BETA_REACTOR, b, f)) if reach else None,
                   f_ren_abs_at_beta=float(np.interp(BETA_REACTOR, b, fa)) if reach else None,
                   P_aux_at_beta=float(np.interp(BETA_REACTOR, b, pa)) if reach else None,
                   P_fus_at_beta=float(np.interp(BETA_REACTOR, b, pf)) if reach else None,
                   f_ren_net_range=[float(f.min()), float(f.max())],
                   f_ren_net_at_beta_max=float(f[-1]), P_aux_at_beta_max=float(pa[-1]),
                   ignited=bool(any(r.get("ignited") for r in rs)), in_verdict=m not in NOT_VERDICT,
                   max_beta_ok=bool(b.max() <= BETA_MAX))
        if len(rs) >= 3 and np.ptp(np.log(pn)) > 0.3:
            x = np.polyfit(np.log(pn), np.log(tau), 1)[0]
            row["tau_E_net_vs_P_net_exponent"] = float(x)          # ISS04: -0.61; f_ren flat in P if x = -0.61
            row["f_ren_net_vs_P_net_exponent"] = float(x + 0.61 - 0.54 * 0.0)  # density held: f_ren ~ P^(x+0.61)
        if reach:
            pt = plant_point(12.74, 1.3, 9.0, row["P_fus_at_beta"], row["P_aux_at_beta"], with_cost=False)
            row.update(Q_eng_nominal_at_beta=pt["Q_eng"], P_net_at_beta=pt["P_net"])
        out.append(row)
    return out


def peaked_at_beta(rows):
    """Prescribed W7-X post-pellet density shape at several <n_e>: per (model, n_avg), interpolate along P_aux to beta
    2.76 %; plant ledger at the Stellaris machine with the adverse plasma (gas-cal x C_ADV) at the same n and P_aux."""
    from reactor import C_ADV
    cur = {}
    for r in rows:
        s = r.get("spec", {})
        if r.get("ok"):
            cur.setdefault((s["model"], round(s.get("C_scale", 1.0), 4), s["n_avg"]), []).append(r)
    out = []
    for (m, cs, n), rs in sorted(cur.items()):
        rs = sorted(rs, key=lambda r: r["spec"]["P_aux"])
        b = np.array([r["beta"] for r in rs]); pa = np.array([r["spec"]["P_aux"] for r in rs])
        f = np.array([r["f_ren_net"] for r in rs]); pf = np.array([r["P_fus"] for r in rs])
        row = dict(model=m, C_scale=cs, n_avg=n, n_ok=len(rs), beta_min=float(b.min()), beta_max=float(b.max()),
                   f_ren_net_range=[float(f.min()), float(f.max())], Ti0_over_Te0=[round(r["Ti0"] / r["Te0"], 3) for r in rs],
                   ne_peaking=float(np.mean([r.get("ne_peaking", np.nan) for r in rs])), in_verdict=m not in NOT_VERDICT)
        mono = np.all(np.diff(b) > 0)
        reach = b.min() <= BETA_REACTOR <= b.max() and mono
        if b.min() > BETA_REACTOR:                      # already above reactor beta at the lowest heating
            row.update(f_ren_net_at_beta=None, note=f"beta {b.min():.3f} > 2.76 % at P_aux {pa[0]:g}: f_ren there {f[0]:.3f}")
        elif reach:
            P_at = float(np.interp(BETA_REACTOR, b, pa))
            row.update(f_ren_net_at_beta=float(np.interp(BETA_REACTOR, b, f)), P_aux_at_beta=P_at,
                       P_fus_at_beta=float(np.interp(BETA_REACTOR, b, pf)))
            adv = cur.get((m, round(C_ADV, 4), n)) if cs == 1.0 else None
            pf_adv = None
            if adv:
                adv = sorted(adv, key=lambda r: r["spec"]["P_aux"])
                pa2 = np.array([r["spec"]["P_aux"] for r in adv]); pf2 = np.array([r["P_fus"] for r in adv])
                if pa2.min() <= P_at <= pa2.max():
                    pf_adv = float(np.interp(P_at, pa2, pf2))
                else:
                    pf_adv = 0.0                         # adverse plasma collapses (not ok) at that heating
            pt = plant_point(12.74, 1.3, 9.0, row["P_fus_at_beta"], P_at,
                             P_fus_adv=pf_adv if pf_adv is not None else row["P_fus_at_beta"], with_cost=False)
            row.update(Q_eng_nominal_at_beta=pt["Q_eng"], P_net_at_beta=pt["P_net"],
                       Q_eng_adv_at_beta=pt["Q_eng_adv"] if pf_adv is not None else None,
                       P_net_adv_at_beta=pt["P_net_adv"] if pf_adv is not None else None, P_fus_adv=pf_adv)
        else:
            row.update(f_ren_net_at_beta=None, note=f"beta below 2.76 % up to P_aux {pa[-1]:g} (max {b.max():.3f})")
        out.append(row)
    return out


def size_ledger(rows):
    out = []
    for r in rows:
        s = r.get("spec", {})
        adv = r.get("adverse", {}) or {}
        row = dict(model=s.get("model"), dens=s.get("dens"), R0=s.get("R"), a=s.get("a"), B=s.get("B"), P_aux=s.get("P_aux"),
                   n_avg=s.get("n_avg"), ok=bool(r.get("ok")), adv_ok=bool(adv.get("ok")),
                   beta=r.get("beta"), P_fus=r.get("P_fus"), P_rad=r.get("P_rad"), f_ren_net=r.get("f_ren_net"),
                   Te0=r.get("Te0"), Ti0=r.get("Ti0"), P_fus_adv=adv.get("P_fus"), f_ren_net_adv=adv.get("f_ren_net"),
                   ne_line=r.get("ne_line"), n_sudo=(r.get("n_sudo_1e20") or 0) * 1e20 or None,
                   sudo_ok=r.get("sudo_ok"), beta_on_target=r.get("beta_on_target"))
        if s.get("R") and s.get("a") and r.get("P_fus"):
            # neutron wall load, report only [N]: 0.8 P_fus over a torus surface at minor radius a + 0.2 m (SOL gap)
            row["Gamma_n_MWm2"] = 0.8 * r["P_fus"] / (4 * np.pi ** 2 * s["R"] * (s["a"] + 0.2))
        if r.get("ok") and r.get("P_fus"):
            pf_adv = adv.get("P_fus") if adv.get("ok") else 0.0
            pt = plant_point(s["R"], s["a"], s["B"], r["P_fus"], s["P_aux"], P_fus_adv=pf_adv)
            row.update({k: v for k, v in pt.items() if k != "breakdown"})
            row["beta_valid"] = bool(r["beta"] <= BETA_MAX)
            row["passes"] = bool(row["passes"] and row["beta_valid"])
            # stricter: also inside the Sudo line-average density limit (not imposed by the transport model)
            row["passes_sudo"] = bool(row["passes"] and (r.get("sudo_ok") is not False))
        else:
            row.update(Q_eng=None, P_net=None, Q_eng_adv=None, P_net_adv=None, passes=False, passes_sudo=False)
        out.append(row)
    return out


def smallest(sl, flag="passes", by_cost=False):
    best = {}
    key = (lambda r: (r.get("overnight_M", 0), r["R0"])) if by_cost else (lambda r: (r["R0"], r.get("overnight_M", 0)))
    for r in sl:
        if not r.get(flag):
            continue
        m = r["model"] + " / " + str(r.get("dens"))
        if m not in best or key(r) < key(best[m]):
            best[m] = r
    return best


def main():
    out = dict(conventions=dict(BETA_MAX=BETA_MAX, NOT_VERDICT=NOT_VERDICT, K_CRYO=K_CRYO, K_COIL=K_COIL, D_COIL=D_COIL, eta_heat_nominal=0.5, eta_heat_adverse=0.40,
                                eta_th=0.40, M_n=1.2, gate=f"nominal Q_eng >= {GATE_NOM}, adverse > {GATE_ADV}"))
    # Stellaris point A as published (ignited, 2700 MW), our ledger: what the plant gives if the paper's f_ren 1 held
    out["stellaris_paper_point"] = plant_point(12.74, 1.3, 9.0, 2700.0, 0.0)
    out["stellaris_paper_point_site_R0sq"] = plant_point(12.74, 1.3, 9.0, 2700.0, 0.0, site="R0sq", with_cost=False)
    out["stellaris_paper_point_kcryo3"] = plant_point(12.74, 1.3, 9.0, 2700.0, 0.0, k_cryo=3.0, with_cost=False)
    scan_p = os.path.join(RES, "reactor_scan.json")
    if os.path.exists(scan_p):
        scan = json.load(open(scan_p))
        fb = fren_at_beta(scan)
        out["fren_at_beta"] = fb
        with open(os.path.join(RES, "fren_at_beta.csv"), "w", newline="") as f:
            keys = sorted({k for r in fb for k in r})
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(fb)
        # best Q_eng over the scan at the Stellaris machine (any heating, any density model), per anomalous model
        best = {}
        for r in scan:
            s = r.get("spec", {})
            if (not r.get("ok") or s.get("group") not in ("beta", "powerlaw") or s["model"] in NOT_VERDICT
                    or r["beta"] > BETA_MAX):
                continue
            pt = plant_point(12.74, 1.3, 9.0, r["P_fus"], s["P_aux"], with_cost=False)
            if s["model"] not in best or pt["Q_eng"] > best[s["model"]]["Q_eng"]:
                best[s["model"]] = dict(dens=s["dens"], c_pinch=s.get("c_pinch"), P_aux=s["P_aux"], P_fus=r["P_fus"],
                                        beta=r["beta"], f_ren_net=r["f_ren_net"], Q_eng=pt["Q_eng"], P_net=pt["P_net"])
        out["best_Q_eng_stellaris_machine_nominal_plasma"] = best
        # one input at a time around gas-cal (group 'sens') and the density scan: f_ren at reactor beta per variant
        sens = fren_at_beta(scan, groups=("sens", "density"))
        out["sensitivity_at_beta"] = sens
        with open(os.path.join(RES, "sens_at_beta.csv"), "w", newline="") as f:
            keys = sorted({k for r in sens for k in r})
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(sens)
    peak_p = os.path.join(RES, "reactor_peaked.json")
    if os.path.exists(peak_p):
        pk = peaked_at_beta(json.load(open(peak_p)))
        out["peaked_density_at_beta"] = pk
        with open(os.path.join(RES, "peaked_at_beta.csv"), "w", newline="") as f:
            keys = list(dict.fromkeys(k for r in pk for k in r))
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(pk)
    sl = []
    for fn in ("reactor_size.json", "reactor_size_peaked.json"):
        size_p = os.path.join(RES, fn)
        if os.path.exists(size_p):
            sl += size_ledger(json.load(open(size_p)))
    if sl:
        with open(os.path.join(RES, "ledger_size.csv"), "w", newline="") as f:
            keys = list(dict.fromkeys(k for r in sl for k in r))
            w = csv.DictWriter(f, keys); w.writeheader()
            w.writerows([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in sl])
        out["smallest_passing"] = smallest(sl)
        out["smallest_passing_inside_sudo"] = smallest(sl, "passes_sudo")
        out["cheapest_passing"] = smallest(sl, by_cost=True)
        out["cheapest_passing_inside_sudo"] = smallest(sl, "passes_sudo", by_cost=True)
        out["n_size_pass_inside_sudo"] = sum(bool(r.get("passes_sudo")) for r in sl)
        # best Q_eng per (model, dens) over the size scans, whether or not it passes (shows how far each is from the gate)
        bq = {}
        for r in sl:
            if r.get("Q_eng") is None or not r.get("beta_valid"):
                continue
            k = f"{r['model']} / {r['dens']}"
            if k not in bq or r["Q_eng"] > bq[k]["Q_eng"]:
                bq[k] = {kk: r.get(kk) for kk in ("R0", "B", "P_aux", "beta", "f_ren_net", "P_fus", "Q_eng", "P_net",
                                                   "Q_eng_adv", "P_net_adv", "P_fus_adv", "overnight_M", "passes", "sudo_ok")}
        out["best_Q_eng_size_scans"] = bq
        out["stellaris_machine_sudo_density"] = [r for r in sl if r["R0"] == 12.74 and r["B"] == 9.0]
        out["n_size_rows"] = len(sl)
        out["n_size_pass"] = sum(r["passes"] for r in sl)
    json.dump(out, open(os.path.join(RES, "ledger.json"), "w"), indent=1, default=float)
    print(json.dumps({k: out[k] for k in out if k.startswith("stellaris_paper") or k == "smallest_passing"}, indent=1, default=float))


if __name__ == "__main__":
    main()
