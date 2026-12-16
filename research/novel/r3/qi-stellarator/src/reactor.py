"""Reactor-scale QI stellarator: what confinement renormalisation f_ren does the W7-X-calibrated 1-D model
produce at reactor beta, and how does it move with heating power?

Geometry: Proxima Stellaris point A (Lion et al., Fusion Eng. Des. 2025, Table 5) [X]: R 12.74 m, a 1.3 m,
B 9 T, V 425 m3, <n_e> 3.17e20, <beta> 2.76 %, iota 0.86 -> 0.98, ignited (P_fus 2700 MW).
Neoclassical: published DKES monoenergetic database of the nfp-2 QI reactor equilibria of Lascas Neto et al.
(Zenodo 11302192) [X], rescaled to a = 1.3 m (dkes.D11Table r_scale). Stellaris's own DKES database is not public;
this is the closest published QI reactor table (same family: nfp 2, R ~ 12 m, a ~ 1.2 m) [A].
Anomalous transport: the variants calibrated on W7-X in w7x.py (read from results/w7x.json), no refit.
Density: prescribed shapes (W7-X gas-fuelled = flat, Stellaris alpha_n 0.35, W7-X post-pellet = peaked) or solved
from an edge pellet source with neoclassical (+ optional anomalous pinch) particle transport (PelletDensity).
f_ren is defined as Stellaris and the round-2 ledger do: tau_E = W / P_loss with P_loss = P_alpha + P_aux - P_rad
(f_ren_net); the W7-X convention with absorbed power (f_ren_abs) is printed too.

Usage: reactor.py results_dir [quick]
Writes reactor_stellaris_check.json, reactor_scan.json/.csv, reactor_size.json/.csv.
"""
import csv, json, os, sys, time
import numpy as np
from multiprocessing import Pool
import physics as ph
import transport as T
import dkes

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
TABLE_A = {"onlyQI": 1.1901, "QI_Er_finiteb": 1.1995, "QI_Er_Vacuum": 1.1778}   # minor radius of each DKES equilibrium [X]
ST = dict(R=12.74, a=1.3, B=9.0, V=425.0, n_avg=3.17e20, beta=0.0276, P_fus=2700.0, W=504.65, tau=1.46,
          Te0=15.40, Ti0=14.63, ne0=5.06e20, nD0=1.96e20, nHe0=0.56e20, aT=1.2, an=0.35, S=327.0)   # Lion 2025 Table 5 [X]


# ------------------------------------------------------------------ Stellaris point A, prescribed profiles
def stellaris_check():
    """P_fus, W and beta of the Table 5 profiles (Eq. 3 shapes, V(rho) = V rho^2), ISS04 at that point."""
    rho = np.linspace(0, 1, 2001)[1:-1]
    dV = 2 * ST["V"] * rho * (rho[1] - rho[0])
    sh_n, sh_T = (1 - rho ** 2) ** ST["an"], (1 - rho ** 2) ** ST["aT"]
    ne = ST["ne0"] * sh_n; nD = nT = ST["nD0"] * sh_n; nHe = ST["nHe0"] * sh_n
    Te = ST["Te0"] * sh_T; Ti = ST["Ti0"] * sh_T
    nW = 1e-5 * (nD + nT)
    pf = nD * nT * ph.sigmav_dt(Ti) * ph.E_FUS
    P_fus = float(np.sum(pf * dV)) / 1e6
    W = 1.5 * float(np.sum((ne * Te + (nD + nT + nHe + nW) * Ti) * 1e3 * ph.E * dV)) / 1e6
    vol = lambda x: float(np.sum(x * dV)) / ST["V"]
    ne_line = float(np.mean(ne))
    beta = 2 * ph.MU0 * W * 1e6 / 1.5 / ST["V"] / ST["B"] ** 2
    P_rad = float(np.sum((ph.p_brems(ne, Te, (nD + nT) / ne) + ne * nHe * ph.Lz("He", Te) + ne * nW * ph.Lz("W", Te)
                          + ph.p_sync_stellaris(ne, Te, ST["B"], ST["a"], ST["R"])) * dV)) / 1e6
    iota23 = 0.86 + 0.12 * (2 / 3) ** 2
    # self-consistent ISS04 (P = W/tau): tau = (C W^-0.61)^(1/0.39)
    C = ph.tau_iss04(ST["a"], ST["R"], ne_line, ST["B"], 1.0, iota23)
    tau_sc = (C * W ** -0.61) ** (1 / 0.39)
    tau_sc_paperW = (C * ST["W"] ** -0.61) ** (1 / 0.39)
    return dict(P_fus_MW=[P_fus, ST["P_fus"]], W_MJ=[W, ST["W"]], beta=[beta, ST["beta"]], ne_avg_1e20=[vol(ne) / 1e20, 3.17],
                P_alpha_MW=0.95 * P_fus / 5.0 * 1.0, P_rad_MW=P_rad, ne_line_1e20=ne_line / 1e20,
                tau_iss04_selfconsistent_s=[tau_sc, ST["tau"]], tau_iss04_at_paper_W_s=tau_sc_paperW,
                P_loss_implied_MW=ST["W"] / ST["tau"],
                note="P_alpha = 0.95 x P_fus/5 (f_alpha 0.95, Table 4). Paper tau 1.46 s from W/tau self-consistent ISS04 [X].")


# ------------------------------------------------------------------ cases
def models():
    """Anomalous variants calibrated on W7-X (w7x.py); name -> (C_an, options)."""
    d = json.load(open(os.path.join(HERE, "..", "results", "w7x.json")))
    out = {k: (v["C_an"], v["options"]) for k, v in d.items() if isinstance(v, dict) and "C_an" in v}
    for t in (0.8, 0.9, 1.0):        # gas-shot f_ren targets over the measured W7-X spread
        out[f"gBg gas f_ren {t}"] = (d["C_an sensitivity (gBg)"][f"f_ren target {t}"], {})
    return out


def shape_fn(kind):
    return {"flat": lambda r: 0.85 * (1 - r ** 10) + 0.15,                         # W7-X gas-fuelled shape (w7x.prof)
            "stellaris": lambda r: 0.9 * (1 - r ** 2) ** 0.35 + 0.1,               # Lion 2025 Eq. 3, alpha_n 0.35
            "peaked": lambda r: 0.95 * (1 - r ** 2) + 0.05}[kind]                    # W7-X post-pellet shape (w7x.prof)


def machine(R=ST["R"], a=ST["a"], B=ST["B"], V=None, table="onlyQI", iota0=0.86, iota1=0.12):
    tab = dkes.D11Table(os.path.join(DATA, f"dkes_{table}.npz"), r_scale=a / TABLE_A[table])
    return T.Machine("QI", R, a, B, V=V, iota0=iota0, iota1=iota1, A_i=2.5, fusion=True, f_alpha=0.95, table=tab)


BASE = dict(model="gas-cal", dens="pellet", c_pinch=0.0, f_D=1.0, rho_dep=0.85, n_avg=3.17e20, P_aux=0.0,
            R=ST["R"], a=ST["a"], B=ST["B"], V=ST["V"], table="onlyQI", root="maxwell", T_edge=0.2, f_He=0.10,
            f_W=1e-5, mu_mass=0.0, f_neo=1.0, seed_T=15.0, aux_rho0=0.0, N=32, C_scale=1.0, c_ei=1.0)


def run_case(spec):
    s = dict(BASE, **spec)
    C, opts = models()[s["model"]]
    mod = T.Model(C_an=C * s["C_scale"], root=s["root"], T_edge=s["T_edge"], mu_mass=s["mu_mass"], f_neo=s["f_neo"],
                  c_ei=s["c_ei"], **opts)
    m = machine(s["R"], s["a"], s["B"], s["V"], s["table"])
    imps = [("He", 2, 4, s["f_He"]), ("W", 40, 184, s["f_W"])]    # W at Z ~ 40 (charge at 10-15 keV) [A]
    N = s["N"]
    rc, _ = T.grid(N)
    seed = s["seed_T"] * (1 - rc ** 2) + s["T_edge"]
    dens = None
    if s["dens"] == "pellet":
        dens = T.PelletDensity(m, mod, imps, s["n_avg"], rho_dep=s["rho_dep"], f_D=s["f_D"], c_pinch=s["c_pinch"])
        pl = T.Plasma(lambda r: s["n_avg"] * shape_fn("flat")(np.asarray(r)) / 0.85, imps, ne_edge=dens.ne_edge)
    else:
        f = shape_fn(s["dens"])
        x = np.linspace(0, 1, 2001); k = s["n_avg"] / (np.sum(f(x) * 2 * x) / np.sum(2 * x))
        pl = T.Plasma(lambda r: k * f(np.asarray(r, float)), imps)
    t0 = time.time()
    try:
        o = T.solve(m, mod, pl, s["P_aux"], aux_rho0=s["aux_rho0"], N=N, Te0=seed, Ti0=seed.copy(), max_steps=3000,
                    density_solver=dens, tol=5e-5, collapse_stop=True)
    except Exception as e:      # noqa: BLE001
        return dict(spec=s, error=repr(e))
    rho = np.array(o["rho"]); ne = np.array(o["ne"])
    aLn06 = float(-np.interp(0.6, rho, np.gradient(ne, rho)) / np.interp(0.6, rho, ne))
    rf = np.array(o["rho_f"]); mid = (rf > 0.3) & (rf < 0.8)
    keys = ("converged", "collapsed", "rel", "steps", "W_MJ", "P_aux", "P_alpha", "P_fus", "P_rad", "P_brems", "P_line", "P_sync",
            "P_abs", "P_net_heat", "ne_line", "ne_avg", "ne0", "Te0", "Ti0", "Zeff", "beta", "tau_E_abs", "tau_E_net",
            "tau_iss04_net", "f_ren_abs", "f_ren_net", "nTtau", "P_neo_frac_max",
            "P_cond_e", "P_cond_i", "P_src_net", "P_exch", "balance_rel")
    r = {k: o[k] for k in keys if k in o}
    r.update(spec=s, seconds=round(time.time() - t0, 1), aLn_06=aLn06, ne_peaking=float(ne[0] / o["ne_avg"]),
             neo_share_mid=float(np.mean(np.array(o["neo_share"])[mid])), Er_mid_kVm=float(np.mean(np.array(o["Er_kVm"])[mid])),
             chi_an_mid=float(np.mean(np.array(o["chi_an_f"])[mid])),
             chi_neo_mid=float(np.mean(0.5 * (np.array(o["chi_neo_e_f"]) + np.array(o["chi_neo_i_f"]))[mid])),
             ignited=bool(o["P_alpha"] > 1.0 and s["P_aux"] == 0.0 and o["Te0"] > 5.0 and not o["collapsed"]),
             ok=bool(o["converged"] and not o["collapsed"]),
             n_sudo_1e20=0.25 * np.sqrt(max(o["P_net_heat"], 1e-3) * s["B"] / (s["a"] ** 2 * s["R"])),
             prof={k: np.round(np.array(o[k]) / (1e20 if k == "ne" else 1), 3).tolist()[::2] for k in ("rho", "ne", "Te", "Ti")})
    return r


# ------------------------------------------------------------------ scan plan
P_GRID = (0.0, 50.0, 100.0, 200.0, 300.0, 500.0, 800.0, 1200.0)     # MW of central ECRH: reaches and passes reactor beta
DENS = [dict(dens="flat"), dict(dens="stellaris"), dict(dens="peaked"),
        dict(dens="pellet", c_pinch=0.0), dict(dens="pellet", c_pinch=1.0)]
M_BETA = ("gas-cal", "pellet-cal", "gas-cal h_edge 5", "gas-cal no switch", "gas-cal f_red 8", "gas-cal local gB",
          "gBg gas f_ren 0.8", "gBg gas f_ren 1.0")
SENS = [dict(root="ion"), dict(root="electron"), dict(table="QI_Er_finiteb"), dict(table="QI_Er_Vacuum"),
        dict(T_edge=0.1), dict(T_edge=0.5), dict(T_edge=1.0), dict(T_edge=2.0), dict(mu_mass=0.5), dict(mu_mass=-0.5),
        dict(f_He=0.05), dict(f_He=0.15), dict(f_W=0.0), dict(f_W=3e-5), dict(f_neo=0.0), dict(f_neo=2.0),
        dict(c_ei=0.5), dict(aux_rho0=0.5), dict(N=48)]
PSENS = [dict(rho_dep=0.7), dict(f_D=0.3), dict(c_pinch=2.0), dict(c_pinch=0.5)]
def _c_adv():
    """Adverse plasma: chi_an scaled so the W7-X gas-shot calibration reads f_ren 0.60 instead of 0.70 (w7x.json) [N]."""
    d = json.load(open(os.path.join(HERE, "..", "results", "w7x.json")))["C_an sensitivity (gBg)"]
    return d["f_ren target 0.6"] / d["f_ren target 0.7"]


C_ADV = _c_adv()


def plan(quick=False):
    cases = []
    for mname in M_BETA:                                    # f_ren at reactor beta + power degradation
        for d in DENS:
            for P in P_GRID:
                cases.append(dict(group="beta", model=mname, P_aux=P, **d))
    for d in (dict(dens="stellaris"), dict(dens="peaked")):  # W7-X-fitted power law, not size-transferable
        for P in P_GRID:
            cases.append(dict(group="powerlaw", model="gas-cal powerlaw", P_aux=P, **d))
    for mname in ("gas-cal", "pellet-cal"):                # density
        for d in (dict(dens="stellaris"), dict(dens="pellet", c_pinch=0.0)):
            for n in (2.0e20, 2.5e20, 3.8e20):
                for P in (0.0, 100.0, 300.0, 800.0, 1200.0):
                    cases.append(dict(group="density", model=mname, n_avg=n, P_aux=P, **d))
    for d in (dict(dens="stellaris"), dict(dens="pellet", c_pinch=0.0)):   # one input at a time around gas-cal
        for sv in SENS + (PSENS if d["dens"] == "pellet" else []):
            for P in (0.0, 300.0, 500.0, 800.0, 1200.0):
                cases.append(dict(dict(group="sens", model="gas-cal", P_aux=P, **d), **sv))
    if quick:
        cases = [c for c in cases if c["group"] == "beta" and c["model"] == "gas-cal" and c["dens"] == "stellaris"]
    return cases


def plan_peaked():
    """W7-X post-pellet density shape (prescribed) at lower <n_e>, so <beta> crosses 2.76 %; gas-cal also at C_ADV [N]."""
    out = []
    for mname, cs in (("gas-cal", 1.0), ("gas-cal", C_ADV), ("gas-cal f_red 8", 1.0), ("pellet-cal", 1.0),
                      ("gBg gas f_ren 0.8", 1.0), ("gBg gas f_ren 1.0", 1.0)):
        for n in (1.8e20, 2.2e20, 2.6e20):
            for P in (0.0, 50.0, 100.0, 200.0, 400.0, 800.0):
                out.append(dict(group="peaked_n", model=mname, dens="peaked", n_avg=n, P_aux=P, C_scale=cs))
    return out


SIZE_MODELS = ("gas-cal", "gBg gas f_ren 1.0", "pellet-cal")
SIZE_R = (8.0, 10.0, 12.74, 15.0, 18.0, 22.0)
SIZE_B = (6.0, 9.0, 11.0)
SIZE_P = (0.0, 50.0, 100.0, 200.0)


def size_plan():
    """R at the Stellaris aspect ratio 9.8, B, P_aux; density set by the Sudo limit (sudo_density)."""
    return [dict(group="size", model=mn, R=R, a=R / 9.8, B=B, V=None, P_aux=P, dens="stellaris")
            for mn in SIZE_MODELS for B in SIZE_B for R in SIZE_R for P in SIZE_P]


def size_plan_peaked():
    """Size scan with the W7-X post-pellet density shape held (the case that clears the kill line at the Stellaris
    machine); density set for <beta> 2.76 % (beta_density), Sudo limit checked [N]."""
    return [dict(group="size_peaked", model=mn, R=R, a=R / 9.8, B=B, V=None, P_aux=P, dens="peaked")
            for mn in ("gas-cal", "pellet-cal") for B in (9.0, 11.0) for R in (8.0, 10.0, 12.74, 15.0, 18.0)
            for P in (0.0, 50.0, 100.0, 200.0)]


def beta_density(spec, beta_t=0.0276, iters=7, tol=0.03):
    """n_avg set so that <beta> = beta_t (the Stellaris design beta, the beta the kill line uses), by a
    log-secant iteration; the Sudo limit is checked, not imposed (sudo_ok). Then the adverse plasma (chi_an x
    C_ADV) at the same machine, density and heating [N]."""
    n = 2.2e20 * (spec["B"] / 9.0) ** 2 * (12.74 / spec["R"]) ** 0.5
    hist, r = [], None
    for _ in range(iters):
        r = run_case(dict(spec, n_avg=n))
        if "error" in r:
            return r
        b = r.get("beta") or 0.0
        if r["collapsed"] or not r["ok"] or b < 0.003:
            n *= 1.3                      # not burning / collapsed: try denser (more alpha power per volume)
            continue
        hist.append((np.log(n), np.log(b)))
        if abs(b / beta_t - 1) < tol:
            break
        if len(hist) >= 2 and abs(hist[-1][1] - hist[-2][1]) > 1e-3:
            sl = (hist[-1][1] - hist[-2][1]) / (hist[-1][0] - hist[-2][0])
            sl = min(max(sl, 0.5), 3.0)
        else:
            sl = 1.5
        n = float(np.exp(hist[-1][0] + (np.log(beta_t) - hist[-1][1]) / sl))
    r["n_iter_final"] = n
    r["beta_target"] = beta_t
    r["sudo_ok"] = bool(r.get("n_sudo_1e20") and r.get("ne_line") and r["ne_line"] <= r["n_sudo_1e20"] * 1e20)   # Sudo is a line-average limit
    r["beta_on_target"] = bool(r.get("beta") and abs(r["beta"] / beta_t - 1) < tol)
    adv = run_case(dict(r["spec"], C_scale=C_ADV))
    r["adverse"] = {k: adv.get(k) for k in ("converged", "collapsed", "ok", "W_MJ", "P_fus", "P_alpha", "P_rad", "beta",
                                            "Te0", "f_ren_net", "f_ren_abs", "error")}
    return r


def sudo_density(spec, n0=3.0e20, iters=4):
    """Iterate n_avg -> n_Sudo(P_abs - P_rad of the converged solution), capped at <beta> 5 %.
    Then rerun the same machine, density and heating with the adverse plasma (chi_an x C_ADV)."""
    n = n0 * (spec["B"] / 9.0) * np.sqrt(12.74 / spec["R"])
    r = None
    for _ in range(iters):
        r = run_case(dict(spec, n_avg=n))
        if "error" in r:
            return r
        if r["collapsed"]:
            n_new = 0.7 * n
        else:
            n_new = r["n_sudo_1e20"] * 1e20
            if r["beta"] > 0.05:
                n_new = min(n_new, n * 0.05 / r["beta"])
            if abs(n_new / n - 1) < 0.05:
                break
        n = 0.5 * (n + n_new)
    r["n_iter_final"] = n
    adv = run_case(dict(r["spec"], C_scale=C_ADV))
    r["adverse"] = {k: adv.get(k) for k in ("converged", "collapsed", "ok", "W_MJ", "P_fus", "P_alpha", "P_rad", "beta",
                                            "Te0", "f_ren_net", "f_ren_abs", "error")}
    return r


def flat(r):
    s = r.get("spec", {})
    row = {k: s.get(k) for k in ("group", "model", "dens", "c_pinch", "f_D", "rho_dep", "n_avg", "P_aux", "R", "a", "B",
                                 "table", "root", "T_edge", "f_He", "f_W", "mu_mass", "f_neo", "N", "c_ei", "aux_rho0", "C_scale")}
    for k in ("converged", "collapsed", "ok", "W_MJ", "P_fus", "P_alpha", "P_rad", "P_net_heat", "beta", "Te0", "Ti0", "ne0", "ne_avg",
              "ne_peaking", "aLn_06", "tau_E_net", "tau_iss04_net", "f_ren_net", "f_ren_abs", "neo_share_mid", "Er_mid_kVm",
              "chi_an_mid", "chi_neo_mid", "n_sudo_1e20", "seconds", "error"):
        v = r.get(k)
        row[k] = round(v, 4) if isinstance(v, float) else v
    for k, v in r.get("adverse", {}).items():
        row["adv_" + k] = round(v, 4) if isinstance(v, float) else v
    if "n_iter_final" in r:
        row["n_iter_final"] = r["n_iter_final"]
    return row


def dump(rows, base):
    json.dump(rows, open(base + ".json", "w"), indent=1, default=float)
    fl = [flat(r) for r in rows]
    keys = list(fl[0].keys())
    with open(base + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(fl)


def _parts(out, what):
    d = os.path.join(out, "parts")
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.startswith(what + "_")) if os.path.isdir(d) else []


if __name__ == "__main__":
    # reactor.py OUT [quick|full] [all|scan|size|merge] [CHUNK NCHUNK]
    # chunked runs (one heavy --quick step each) write OUT/parts/<what>_<chunk>.json; 'merge' joins them.
    out = sys.argv[1]
    quick = len(sys.argv) > 2 and sys.argv[2] == "quick"
    what = sys.argv[3] if len(sys.argv) > 3 else "all"
    chunk, nchunk = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 1)
    os.makedirs(out, exist_ok=True)
    nproc = int(os.environ.get("NPROC", "4"))
    if what == "merge":
        json.dump(stellaris_check(), open(os.path.join(out, "reactor_stellaris_check.json"), "w"), indent=1)
        for w, base in (("scan", "reactor_scan"), ("size", "reactor_size"), ("peak", "reactor_peaked"),
                        ("szpk", "reactor_size_peaked")):
            ps = _parts(out, w)
            if ps:
                rows = [r for p in ps for r in json.load(open(p))]
                dump(rows, os.path.join(out, base))
                print(f"merged {w}: {len(rows)} rows from {len(ps)} parts")
        sys.exit(0)
    for w, fn, cases in (("scan", run_case, plan(quick)), ("size", sudo_density, [] if quick else size_plan()),
                         ("peak", run_case, [] if quick else plan_peaked()),
                         ("szpk", beta_density, [] if quick else size_plan_peaked())):
        if what not in ("all", w) or not cases:
            continue
        mine = cases[chunk::nchunk]
        t0 = time.time()
        with Pool(nproc) as p:
            rows = p.map(fn, mine, chunksize=1)
        print(f"{w}: {len(rows)} cases (chunk {chunk}/{nchunk}) in {time.time() - t0:.0f} s")
        if nchunk == 1:
            dump(rows, os.path.join(out, "reactor_" + w + ("_quick" if quick else "")))
        else:
            os.makedirs(os.path.join(out, "parts"), exist_ok=True)
            json.dump(rows, open(os.path.join(out, "parts", f"{w}_{chunk:03d}.json"), "w"), default=float)
