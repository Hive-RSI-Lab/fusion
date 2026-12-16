"""Scan of the whole-pulse transport model (deep/transport.py): 28 runs, 4 at a time, about 2 minutes.

Each run: full pulse (ramp-up, L-H, burn access, flat-top to the end of the solenoid flux budget).
H98 is re-calibrated to 525 MW at 5 MW control heating whenever a transport knob changes; runs that
only change the pulse schedule, the sawtooth model or heating keep the nominal H98.
Writes deep/out/scan.json and deep/out/scan_<name>_final.npz.
Run from the repo root:  .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/scan.py
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import transport as tr  # noqa: E402

OUT = os.path.join(HERE, "out")

# (name, overrides, recalibrate H98?)
RUNS = [
    ("nominal", {}, True),
    ("Tped_5.5", dict(T_ped=5.5), True),
    ("Tped_7.5", dict(T_ped=7.5), True),
    ("stiff_2", dict(chi_stiff=2.0), True),
    ("stiff_10", dict(chi_stiff=10.0), True),
    ("RLTc_5", dict(RLTc=5.0), True),
    ("RLTc_7", dict(RLTc=7.0), True),
    ("Zeff_1.3", dict(Zeff=1.3), True),
    ("Zeff_1.8", dict(Zeff=1.8), True),
    ("Zeff_2.1", dict(Zeff=2.1), True),
    ("H98_1.85_fixed", dict(H98=1.85), False),
    ("H98_2.10_fixed", dict(H98=2.10), False),
    ("cf_0", dict(c_f=0.0), False),
    ("cf_0.5", dict(c_f=0.5), False),
    ("cf_2", dict(c_f=2.0), False),
    ("crho_0.5", dict(c_rho=0.5), False),
    ("crho_2", dict(c_rho=2.0), False),
    ("cf_0_rmix_1.2", dict(c_f=0.0, rho_mix_fac=1.2), False),
    ("cf_0_pace_3MW", dict(c_f=0.0, ec_q1=3.0), False),
    ("cf_0_pace_6MW", dict(c_f=0.0, ec_q1=6.0), False),
    ("Paccess_35", dict(P_access=35.0), False),
    ("Paccess_42", dict(P_access=42.0), False),
    ("Paccess_66", dict(P_access=66.0), False),
    ("access_fast", dict(dndt_H=0.5 / 30.0), False),
    ("access_slow", dict(dndt_H=0.5 / 120.0), False),
    ("dIdt_0.05", dict(dIdt=0.05), False),
    ("dIdt_0.2", dict(dIdt=0.2), False),
    ("li0_0.8_CE0_0.6", dict(li0=0.8, C_E0=0.6), False),
]


def one(args):
    name, kw, recal, H_nom = args
    t0 = time.time()
    kw = dict(kw)
    if "H98" not in kw:
        kw["H98"] = tr.calibrate_H(kw) if recal else H_nom
    P = tr.Pulse(**kw)
    s = P.run()
    tr.save_final(P, os.path.join(OUT, f"scan_{name}_final.npz"))
    keep = ("t_LH", "t_ramp_end", "t_access_end", "t_access", "t_flat", "flux_at_access", "V_flat", "fbs_flat",
            "fni_flat", "Pfus_flat", "li_flat", "betaN", "betap", "n_crash", "st_period", "st_rmix")
    r = {k: s.get(k) for k in keep}
    h = s["hist"]
    fl = h[:, 0] >= (s["t_access_end"] or 1e9)
    r.update(name=name, kw=kw, H98=kw["H98"], wall=time.time() - t0, flux_budget=P.p["flux_budget"],
             q0_min_flat=float(h[fl, 12].min()) if fl.any() else None,
             q0_end=float(h[-1, 12]), n_crash_flat=sum(1 for c in P.crashes if c["phase"] == "flat"),
             crash_t_flat=[round(c["t"], 1) for c in P.crashes if c["phase"] == "flat"],
             crash_rmix_flat=[round(c["rmix"], 3) for c in P.crashes if c["phase"] == "flat"],
             flux_at_ramp_end=float(np.interp(s.get("t_ramp_end", np.nan), h[:, 0], h[:, 3]))
             if s.get("t_ramp_end") else None,
             E_aux_access=P.E_aux_access)
    return r


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    H_nom = tr.calibrate_H({})
    jobs = [(n, kw, rc, H_nom) for n, kw, rc in RUNS]
    with Pool(4) as pool:
        res = pool.map(one, jobs, chunksize=1)
    with open(os.path.join(OUT, "scan.json"), "w") as f:
        json.dump(res, f, default=float, indent=1)
    print(f"{len(res)} runs, wall {time.time()-t0:.0f} s, H98 nominal {H_nom:.3f}")
    hdr = "name                H98   t_acc  flux_acc  t_flat_h  V_mV  f_bs  li3   q0min q0end ncr_flat Pfus"
    print(hdr)
    for r in res:
        tf = r["t_flat"] / 3600 if r["t_flat"] else float("nan")
        ta = r["t_access"] if r["t_access"] is not None else float("nan")
        fa = r["flux_at_access"] if r["flux_at_access"] is not None else float("nan")
        g = lambda k: r[k] if r[k] is not None else float("nan")  # noqa: E731
        print(f"{r['name']:18s} {r['H98']:5.3f} {ta:6.1f} {fa:8.1f} {tf:8.3f} {g('V_flat')*1e3:5.1f} "
              f"{g('fbs_flat'):5.3f} {g('li_flat'):5.3f} {g('q0_min_flat'):5.2f} {r['q0_end']:5.2f} "
              f"{r['n_crash_flat']:4d} {g('Pfus_flat'):5.0f}")
