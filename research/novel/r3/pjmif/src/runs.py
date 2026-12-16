"""Drive jet3d: benchmarks, jet-merging scans, target compression. Results are cached per case in
results/<group>.json so a cut-off run resumes. usage: runs.py <group> [group ...]"""
import json, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recstat import stat
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
SCR = os.environ.get("PJMIF_SCRATCH") or os.path.join(os.environ.get("TMPDIR", HERE), "a8917-r3-pjmif")
OUT = os.path.join(SCR, "j3"); BIN = os.path.join(SCR, "jet3d")
NPAR = int(os.environ.get("NPAR", "4"))

def jet(name, timeout=None, **k):
    timeout = timeout or float(os.environ.get("JTIMEOUT", "3000"))
    out = os.path.join(OUT, name)
    env = dict(os.environ, OMP_NUM_THREADS=os.environ.get("NTH", "1"))
    p = subprocess.run([BIN, f"out={out}"] + [f"{a}={b}" for a, b in k.items()], capture_output=True, text=True, env=env, timeout=timeout)
    l = (p.stdout.strip().splitlines() or [""])[-1]
    r = {a: float(b) for a, b in re.findall(r"(\w+)=([-+\w.]+)", l)}
    if not r: r = dict(error=p.stderr[-300:])
    return r

def clean(k):
    """case args as stored in results/: scratch paths written relative to $PJMIF_SCRATCH (no machine paths in the repo)"""
    return {a: (b.replace(SCR, "$PJMIF_SCRATCH") if isinstance(b, str) else b) for a, b in k.items()}

def group(name, cases, post=None):
    if os.environ.get("ONLY"): cases = [c for c in cases if re.search(os.environ["ONLY"], c[0])]
    f = os.path.join(RES, name + ".json"); done = json.load(open(f)) if os.path.exists(f) else {}
    def one(c):
        n, k = c
        if n in done and done[n]["args"] in (k, clean(k)) and "error" not in done[n]: return
        try: r = jet(f"{name}_{n}", **k)
        except subprocess.TimeoutExpired: r = dict(error="timeout")
        if post and "error" not in r: r.update(post(f"{name}_{n}"))
        done[n] = dict(args=clean(k), **r); json.dump(done, open(f, "w"), indent=1)
        print(name, n, {a: r[a] for a in r if a in ("mass_rms", "impulse_rms", "impulse_max", "impulse_min", "thick_fwhm_cm", "mass_frac", "KE_frac", "Ppk_rs_Mbar", "Yn", "CR", "rms_stag", "Tstag_eV", "Pmean_max", "jump_impulse", "jump_mass", "rms_q", "f_far", "error")}, flush=True)
    with ThreadPoolExecutor(NPAR) as e: list(e.map(one, cases))
    return done

def rs(n):
    """converged asymmetry metrics of the arriving liner (see recstat.py)"""
    return stat(os.path.join(OUT, n + "_rec.txt"))

def jumps(n):
    """highest/lowest column through the merging plane: max/min over theta of the phi-averaged fluence"""
    t = np.loadtxt(os.path.join(OUT, n + "_rec.txt")); th = np.unique(t[:, 0]); c = np.array([t[t[:, 0] == x, 3].mean() for x in th])
    return dict(jump_mass=float(c.max() / c.min()))

X = dict(v0=5.5, Rw=500, mass=18.19, rrec=4.5)
def mk(N=150, fr=0.5, Lj=10, M=28.7, Mcap=37, nr=160, nt=10, **k):
    return dict(X, N=N, fr=fr, Lj=Lj, M=M, Mcap=Mcap, nr=nr, nt=nt, **k)

def main(g):
    if g == "bench_yates":   # Yates 2020, Ar jets, 23.2 deg between guns; chords at r ~ 15-50 cm
        c = []
        for gam in (1.2, 1.4, 1.667):
            for rr in (20, 35, 50):
                c.append((f"Ar_g{gam}_r{rr}", dict(N=100, a=0.2025, v0=5.0, Rw=130, Lj=10, rj=4.25, M=14, gam=gam, mass=1.0, rrec=rr, nr=160, nt=24)))
        c += [(f"Xe_iso_r{rr}", dict(N=100, a=0.2025, v0=5.0, Rw=130, Lj=10, rj=4.25, M=25, Mcap=30, gam=1.2, mass=1.0, rrec=rr, nr=160, nt=24)) for rr in (20, 35, 50)]
        group(g, c, jumps)
    if g == "bench_sam":
        s = dict(gam=1.2, v0=10, Rw=137.2, Lj=25.5, ix1=1, rrec=0.5, mass=105.7)
        group(g, [("uniform1d", dict(s, shell=1, nr=512, M=58.8)), ("jets90_cone", dict(s, cone=1, N=90, rj=4.27, nr=384, nt=24, M=60)),
                  ("jets90_cell_nt10", dict(s, N=90, rj=4.27, nr=192, nt=10, M=60)), ("jets90_cell_nt20", dict(s, N=90, rj=4.27, nr=192, nt=20, M=60))])
    if g == "shell":         # perfectly symmetric 1-D liner: how thick is it at the target?
        c = []
        for M, cap in ((28.7, 0), (28.7, 37), (63, 0), (63, 63), (100, 100), (200, 200)):
            for L in (1, 3, 10, 30):
                for ch in ((0,) if L < 10 else (0, .05, .1, .2, .3)):
                    c.append((f"M{M}_cap{cap}_L{L}_ch{ch}", dict(X, shell=1, nr=600, M=M, Mcap=cap, Lj=L, chirp=ch)))
        group(g, c)
    if g == "conv":
        group(g, [(f"nt{n}_nr{r}", mk(nt=n, nr=r)) for n, r in ((6, 160), (10, 160), (16, 160), (24, 160), (10, 320), (6, 80))], rs)
    if g == "merge":
        c = [(f"N{N}_fr{f}", mk(N=N, fr=f)) for N in (36, 90, 150, 300, 600, 1200) for f in (.3, .6, 1.0)]
        c += [(f"M{M}_N{N}", mk(N=N, fr=.6, M=M, Mcap=M)) for M in (14, 63, 200) for N in (150, 600)]
        c += [(f"L{L}", mk(fr=.6, Lj=L)) for L in (3, 30)]
        c += [("adiab_g1.67", mk(fr=.6, Mcap=0)), ("adiab_g1.2", mk(fr=.6, Mcap=0, gam=1.2)), ("adiab_g1.67_N600", mk(fr=.6, N=600, Mcap=0))]
        group(g, c, rs)
    if g == "mergeq":        # same jet-count scan at the coarse grid (nt6 nr80; conv: rms_q 1.694 vs 1.693 at nt10 nr160), fits quick lanes
        c = [(f"N{N}_fr{f}", mk(N=N, fr=f, nt=6, nr=80)) for N in (36, 90, 150, 300, 600, 1200) for f in (.3, .6, 1.0)]
        c += [(f"M{M}_N{N}", mk(N=N, fr=.6, M=M, Mcap=M, nt=6, nr=80)) for M in (14, 63, 200) for N in (150, 600)]
        group(g, c, rs)
    if g == "mergeq2":       # extend the jet-count scan beyond 1200 jets, plus a resolution check at the best case
        c = [(f"N{N}_fr{f}", mk(N=N, fr=f, nt=6, nr=80)) for N in (2400, 4800) for f in (.3, .6)]
        c += [("N1200_fr0.3_nt10", mk(N=1200, fr=.3, nt=10, nr=80)), ("N600_fr0.3_nt10", mk(N=600, fr=.3, nt=10, nr=80))]
        c += [(f"L{L}", mk(fr=.6, Lj=L, nt=6, nr=80)) for L in (3, 30)]       # jet length
        c += [("adiab_g1.67", mk(fr=.6, Mcap=0, nt=6, nr=80)), ("adiab_g1.2", mk(fr=.6, Mcap=0, gam=1.2, nt=6, nr=80)),
              ("adiab_g1.67_N600", mk(fr=.6, N=600, Mcap=0, nt=6, nr=80))]   # no temperature cap: adiabatic jets
        group(g, c, rs)
    if g == "target":        # LH17 ideal 1 cm liner onto the target, with the measured jet-scale pattern scaled to a chosen rms
        src = "pat_src"; d = group("patsrc", [(src, mk(fr=.6, nt=6, nr=160))], rs)
        t = np.loadtxt(os.path.join(OUT, "patsrc_" + src + "_rec.txt")); dO, Mc = t[:, 2], t[:, 3]
        rel = Mc / dO / ((Mc).sum() / dO.sum()) - 1; r0 = float(np.sqrt((dO * rel ** 2).sum() / dO.sum()))
        T = dict(target=1, N=150, nt=6, nr=160, gam=5 / 3.)
        c = [("uniform", dict(T))]
        for want in (0.05, 0.1, 0.2, 0.5, r0):
            sc = want / r0; pm = np.maximum(sc * rel, -0.95); f = os.path.join(OUT, f"pat_rms{want:.3f}.txt")
            np.savetxt(f, np.c_[pm, np.zeros_like(pm)], fmt="%.6e")
            c.append((f"rms{want:.3f}", dict(T, am=1, pat=f)))
        group(g, c)
    if g == "targetlo":      # smaller arriving patterns (same shape): which rms keeps the stagnation rms under 10 %?
        t = np.loadtxt(os.path.join(OUT, "patsrc_pat_src_rec.txt")); dO, Mc = t[:, 2], t[:, 3]
        rel = Mc / dO / ((Mc).sum() / dO.sum()) - 1; r0 = float(np.sqrt((dO * rel ** 2).sum() / dO.sum()))
        T = dict(target=1, N=150, nt=6, nr=160, gam=5 / 3.); c = []
        for want in (0.005, 0.01, 0.02):
            f = os.path.join(OUT, f"pat_rms{want:.3f}.txt"); np.savetxt(f, np.c_[np.maximum(want / r0 * rel, -0.95), np.zeros_like(rel)], fmt="%.6e")
            c.append((f"rms{want:.3f}", dict(T, am=1, pat=f)))
        group(g, c)
    if g == "target1d":      # same code, 1-D: uniform ideal liner (cross-check against the sector uniform case)
        group(g, [("shell_uniform", dict(target=1, N=150, nt=1, nr=160, gam=5 / 3., cone=1))])

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); os.makedirs(RES, exist_ok=True)
    for g in sys.argv[1:]: main(g)
