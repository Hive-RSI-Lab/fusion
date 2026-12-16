"""1-D target burn (own LH17 re-implementation, src/lh17.cpp):
 (1) benchmark against LH17 Tables II/III -> results/bench_lh17.json
 (2) gain vs liner thickness at fixed liner mass (18.19 g Xe, 55 km/s) -> results/gain_thickness.json
 (3) gain with the liner profile that jet3d delivers at r = 4.5 cm (1-D shell and 3-D sector average) -> results/gain_profiles.json
usage: lh17_runs.py   (needs $TMPDIR/a8917-r3-pjmif/lh17 and the jet3d *_prof.txt files in .../j3)"""
import os, sys, json, glob, math, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bench_lh17 as B
RES = os.path.join(HERE, "..", "results")
SCR = os.environ.get("PJMIF_SCRATCH") or os.path.join(os.environ.get("TMPDIR", HERE), "a8917-r3-pjmif")
FEND = 0.0025   # the one fitted factor (end loss x0.5 of the LH17 default 0.005), from the benchmark below
def run(**k): return B.run(**k)

def bench():
    out = {}
    for f in (0.005, FEND):
        s, rows = B.score(fend=f); out[f"fend={f}"] = dict(rms_ln_gain=s, rows=rows)
    return out

def thick(mass=18.19, RT=3.5):
    rows = []
    for LL in (0.5, 1, 1.5, 2, 3, 5, 10, 20, 45):
        rho = mass / (4 * math.pi / 3 * ((RT + LL) ** 3 - RT ** 3)); r = run(fend=FEND, LL=LL, rhoL=rho)
        rows.append(dict(LL_cm=LL, rhoL=rho, **{k: r.get(k) for k in ("E0_MJ", "CR", "Pmax_Mbar", "Ti_max_keV", "gain", "error")}))
    return rows

def prof_to_lh17(f, TL=1.5, RT=3.5):
    t = np.loadtxt(f); rin, rout, m, u = t[:, 0], t[:, 1], t[:, 2], t[:, 3]
    keep = m > 1e-6 * m.sum(); rin, rout, m, u = rin[keep], rout[keep], m[keep], u[keep]
    sh = rin[0] - RT; g = f.replace(".txt", ".lh17")
    # lh17 file format: r_outer_cm mass_g inward_speed_cm_us T_eV, inner edge = RT; shells re-stacked contiguously
    with open(g, "w") as o:
        for a, b, c in zip(rout - sh, m, u): o.write(f"{a:.6f} {b:.6e} {-c:.6f} {TL}\n")
    return g, float(m.sum()), float(rout[-1] - rin[0]), float(np.sqrt((m * (u - (m * u).sum() / m.sum()) ** 2).sum() / m.sum()))

def profiles():
    rows = []
    fs = sorted(glob.glob(os.path.join(SCR, "j3", "shell_M*_prof.txt"))) + sorted(glob.glob(os.path.join(SCR, "j3", "conv_nt*_prof.txt"))) + sorted(glob.glob(os.path.join(SCR, "j3", "merge_*_prof.txt")))
    for f in fs:
        g, m, L, du = prof_to_lh17(f); r = run(fend=FEND, prof=g)
        # FWHM-like thickness: mass-weighted 10-90 % span
        t = np.loadtxt(f); mm = t[:, 2]; c = np.cumsum(mm) / mm.sum(); r10 = t[np.searchsorted(c, .1), 0]; r90 = t[np.searchsorted(c, .9), 1]
        rows.append(dict(case=os.path.basename(f)[:-9], mass_g=m, span_cm=L, thick_10_90_cm=float(r90 - r10), du_rms_cm_us=du,
                         **{k: r.get(k) for k in ("E0_MJ", "CR", "Pmax_Mbar", "gain", "error")}))
    return rows

if __name__ == "__main__":
    os.makedirs(RES, exist_ok=True)
    b = bench(); json.dump(b, open(os.path.join(RES, "bench_lh17.json"), "w"), indent=1)
    for k, v in b.items(): print(k, "rms ln gain %.3f" % v["rms_ln_gain"], ["%s %.3g/%.3g" % (x["case"][:2], x["gain"], x["gain_pub"]) for x in v["rows"]])
    t = thick(); json.dump(t, open(os.path.join(RES, "gain_thickness.json"), "w"), indent=1)
    for x in t: print("LL %5.1f cm gain %s CR %s" % (x["LL_cm"], x["gain"], x["CR"]))
    p = profiles(); json.dump(p, open(os.path.join(RES, "gain_profiles.json"), "w"), indent=1)
    for x in p: print("%-40s 10-90%% %6.1f cm  gain %s" % (x["case"], x["thick_10_90_cm"], x["gain"]))
