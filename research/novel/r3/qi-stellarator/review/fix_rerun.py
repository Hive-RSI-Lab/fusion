"""Reviewer rerun with the electron-ion exchange made energy-conserving (pe_nx = pe instead of pe + pei in
src/transport.py; nothing else changed). Recalibrates the anomalous coefficient on the same W7-X targets
(gas shot f_ren_abs 0.70; post-pellet f 1.30; adverse = target 0.60), then reruns the decisive reactor cases
with the track's own reactor.py / ledger.py functions.
Usage: python fix_rerun.py OUT.json [NPROC]   (run from review/; uses the track's src/ and data/ read-only)"""
import json, os, sys, types
import numpy as np
from multiprocessing import Pool
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
FIX = os.environ.get("FIX", "1") == "1"

txt = open(os.path.join(SRC, "transport.py")).read()
assert txt.count("pe_nx = pe + pei") == 1
Tm = types.ModuleType("transport"); Tm.__file__ = os.path.join(SRC, "transport.py")
exec(compile(txt.replace("pe_nx = pe + pei", "pe_nx = pe") if FIX else txt, "transport", "exec"), Tm.__dict__)
sys.modules["transport"] = Tm
import w7x                      # noqa: E402  (now uses the patched module)
import reactor as R             # noqa: E402
import ledger as L              # noqa: E402
from scipy.optimize import brentq  # noqa: E402


def calib(kw, target, nbar=0.6, shape="gas"):
    kw = dict(c_pl=w7x.C_PL, **kw)
    f = lambda lc: Tm.solve(w7x.M, Tm.Model(C_an=np.exp(lc), **kw), w7x.prof(shape, nbar), 5.0)["f_ren_abs"] - target
    return float(np.exp(brentq(f, np.log(1e-2), np.log(3e2), xtol=0.01)))


CAL = None


def models():
    return CAL


def init(cal, cadv):
    global CAL
    CAL = cal
    R.models = models
    R.C_ADV = cadv


if __name__ == "__main__":
    out_p = sys.argv[1]
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    cal = {"gas-cal": (calib({}, 0.70), {}), "pellet-cal": (calib({}, 1.30, 0.65, "pellet"), {}),
           "gas-cal no switch": (calib({"f_red": 1.0}, 0.70), {"f_red": 1.0}),
           "gas-cal h_edge 5": (calib({"h_edge": 5.0}, 0.70), {"h_edge": 5.0})}
    c06 = calib({}, 0.60)
    cadv = c06 / cal["gas-cal"][0]
    res = dict(fix=FIX, C_an={k: v[0] for k, v in cal.items()}, C_an_target_0p6=c06, C_ADV=cadv)
    print(res, flush=True)
    init(cal, cadv)
    # (1) W7-X post-pellet prediction with the gas calibration, and power degradation
    m = Tm.Model(C_an=cal["gas-cal"][0], c_pl=w7x.C_PL)
    res["w7x_pellet_3p5MW_nbar0p7_gascal"] = {k: v for k, v in w7x.run(m, "pellet", 0.7, 3.5).items() if k != "prof"}
    res["w7x_tau_vs_P_gas"] = w7x.slope(m, "gas", 0.6)
    # (2) f_ren at reactor beta, Stellaris machine, heating scan
    cases = []
    for mn in ("gas-cal", "gas-cal no switch", "gas-cal h_edge 5", "pellet-cal"):
        for dens in ("flat", "stellaris"):
            for P in R.P_GRID:
                cases.append(dict(group="beta", model=mn, dens=dens, P_aux=P))
    for P in R.P_GRID:
        cases.append(dict(group="beta", model="gas-cal", dens="pellet", c_pinch=1.0, P_aux=P))
    # (3) prescribed W7-X post-pellet peaked density at the Stellaris machine, nominal and adverse
    for mn, cs in (("gas-cal", 1.0), ("gas-cal", cadv), ("pellet-cal", 1.0)):
        for n in (1.8e20, 2.2e20, 2.6e20):
            for P in (0.0, 50.0, 100.0, 200.0, 400.0, 800.0):
                cases.append(dict(group="peaked_n", model=mn, dens="peaked", n_avg=n, P_aux=P, C_scale=cs))
    with Pool(nproc, initializer=init, initargs=(cal, cadv)) as p:
        rows = p.map(R.run_case, cases, chunksize=1)
    beta_rows = [r for r in rows if r.get("spec", {}).get("group") == "beta"]
    res["fren_at_beta"] = L.fren_at_beta(beta_rows)
    pk_rows = [r for r in rows if r.get("spec", {}).get("group") == "peaked_n"]
    import reactor as R2
    R2.C_ADV = cadv
    res["peaked_at_beta"] = L.peaked_at_beta(pk_rows)
    # (4) the track's smallest / cheapest passing machines, beta held at 2.76 % (beta_density + adverse)
    sz = [dict(group="size_peaked", model="gas-cal", R=12.74, a=1.3, B=11.0, V=None, P_aux=100.0, dens="peaked"),
          dict(group="size_peaked", model="gas-cal", R=15.0, a=15.0 / 9.8, B=9.0, V=None, P_aux=100.0, dens="peaked"),
          dict(group="size_peaked", model="gas-cal", R=15.0, a=15.0 / 9.8, B=9.0, V=None, P_aux=50.0, dens="peaked"),
          dict(group="size_peaked", model="gas-cal", R=18.0, a=18.0 / 9.8, B=11.0, V=None, P_aux=100.0, dens="peaked"),
          dict(group="size_peaked", model="pellet-cal", R=10.0, a=10.0 / 9.8, B=11.0, V=None, P_aux=50.0, dens="peaked"),
          dict(group="size_peaked", model="pellet-cal", R=12.74, a=1.3, B=9.0, V=None, P_aux=50.0, dens="peaked")]
    with Pool(nproc, initializer=init, initargs=(cal, cadv)) as p:
        srows = p.map(R.beta_density, sz, chunksize=1)
    res["size_peaked"] = [{k: v for k, v in r.items() if k not in ("passes_sudo",)} for r in L.size_ledger(srows)]
    res["raw_beta_rows"] = [R.flat(r) for r in rows]
    json.dump(res, open(out_p, "w"), indent=1, default=float)
    for r in res["fren_at_beta"]:
        print(r["model"], r["density"], r.get("f_ren_net_at_beta"), r.get("P_aux_at_beta"), r.get("Q_eng_nominal_at_beta"), flush=True)
    for r in res["peaked_at_beta"]:
        print(r["model"], r["C_scale"], r["n_avg"], r.get("f_ren_net_at_beta"), r.get("Q_eng_nominal_at_beta"), r.get("Q_eng_adv_at_beta"), r.get("note"))
    for r in res["size_peaked"]:
        print(r["model"], r["R0"], r["B"], r["P_aux"], r.get("beta"), r.get("f_ren_net"), r.get("Q_eng"), r.get("P_net"), r.get("Q_eng_adv"), r.get("P_net_adv"), r.get("passes"))
