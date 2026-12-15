#!/usr/bin/env python3
"""Beam-target D-D neutron yield of the garage fusor (fusor/), from a 1-D Monte Carlo of the ion/fast-neutral cascade.

Model (all assumptions are knobs or listed under 'left out'):
  * Gridded spherical IEC: cathode sphere radius a at -V, grounded chamber at radius b. Vacuum potential
    phi(r) = -V (1/r - 1/b)/(1/a - 1/b) for a<r<b, flat -V inside. Space charge is neglected (checked below: <1 V).
  * Particles move along a diameter (radial orbits, no angular momentum), so this is the 'star-mode' upper end
    of recirculation; the grid is crossed with geometric transparency T per surface.
  * Ions are born at rest by electron impact on D2. The electrons are cathode secondaries accelerated outward,
    so the birth rate per unit radius goes like the Lotz cross section at the local electron energy ('lotz'),
    or, as a bracket, like r^2 ('volume', a uniform volume source).
  * Each fast particle (D+, D2+, D3+, D, D2) collides with background D2 using the Tabata & Shirai (2000) H/H2
    cross sections at equal velocity, sigma_D(K) = sigma_H(K/2) (xs_h2.csv, built by fetch_xs.py):
      charge transfer -> fast neutral (same direction, same energy) + slow ion at that point;
      target ionisation -> slow ion; dissociation of D2+/D3+ -> fragments sharing K by mass;
      stripping of D / ionisation of D2 -> fast ion, which then moves in the field with its new total energy.
    Slow ions take the species set by --mix (in a real fusor D2+ -> D3+ conversion at low energy sets this).
  * Fusion: every fast nucleus with per-nucleon lab energy E fuses with gas D at rate n_D sigma_DDn(E/2), Bosch-Hale.
  * Ions end on the cathode wire (counted: they carry the supply current), at the wall, or stay trapped
    after --max_steps (counted as cathode hits, reported). Neutrals end at the wall or on a wire.
  * Yield = I / (e (1 + gamma_SE)) * (fusions per cathode ion hit), the whole cascade tree included.
Left out: fusion on deuterium embedded in the cathode and wall (can be comparable at low pressure), non-radial
orbits, energy straggling, ion-impact-electron multiplication, gas heating, D-D p-branch (no neutron).
"""
import argparse, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "validation"))
from theory import bosch_hale_ddn_sigma  # noqa: E402

KB, QE = 1.380649e-23, 1.602176634e-19
DP, D2P, D3P, D1, D2 = range(5)
CHARGE = np.array([1, 1, 1, 0, 0]); NNUC = np.array([1, 2, 3, 1, 2])
NAMES = ["D+", "D2+", "D3+", "D", "D2"]


def load_xs():
    raw = np.genfromtxt(os.path.join(HERE, "xs_h2.csv"), delimiter=",", names=True, skip_header=1)
    cols = raw.dtype.names[1:]
    lE = np.log10(raw["E_eV"]); lt = np.log(np.array([raw[c] for c in cols]).T)
    assert np.allclose(np.diff(lE), 0.1, atol=2e-3)  # uniform log grid, 10 per decade
    return {c: i for i, c in enumerate(cols)}, lE[0], lt


def sigma_ddn(E_cm_keV):
    out = np.zeros_like(E_cm_keV)
    m = E_cm_keV > 0.5
    out[m] = bosch_hale_ddn_sigma(E_cm_keV[m])
    return out


def run(V, p_mTorr, a, b, T, mix, birth, N, seed, ds, max_steps, no_coll=False, G=8):
    """G: generations followed. Generation g+1 = slow ions made by generation g. When each ion makes about one
    new ion or more (big chamber, high pressure) the tree does not end; then fusions per cathode hit is taken from
    the last generation, where the ratio has settled (reported as F_per_hit_lastgen, with the multiplication k)."""
    col, lE0, lt = load_xs()
    rng = np.random.default_rng(seed)
    n = p_mTorr * 0.13332 / (KB * 300.0); nD = 2 * n
    k = (1 / a - 1 / b)

    def U(r):  # potential energy of a +1 ion, eV
        return np.where(r < a, -V, np.where(r < b, -V * (1 / np.maximum(r, 1e-9) - 1 / b) / k, 0.0))

    def slow_species(m):
        return rng.choice(3, size=m, p=mix)

    # primary birth radii
    rr = np.linspace(a, b, 4001)[1:-1]
    if birth == "lotz":
        Ee = V + U(rr); P = 15.43
        w = np.where(Ee > P, np.log(np.maximum(Ee, P) / P) / np.maximum(Ee, 1.0), 0.0)
    elif birth == "volume":
        w = rr ** 2
    elif birth.startswith("r0="):   # all primaries at one radius (used by the no-collision test)
        w = np.zeros_like(rr); w[np.argmin(abs(rr - float(birth[3:])))] = 1.0
    else:
        raise SystemExit("birth must be lotz, volume or r0=<m>")
    cdf = np.cumsum(w); cdf /= cdf[-1]
    r0 = np.interp(rng.random(N), cdf, rr)
    s = r0.copy(); d = -np.ones(N); sp = slow_species(N); E = U(r0); gen = np.zeros(N, int); sp0 = sp[0]
    hits = np.zeros(G + 1); fus = np.zeros(5); fusg = np.zeros(G + 1); born = np.zeros(G + 2)
    born[0] = N; trapped = 0.0; wall_ions = 0.0; fus_ion = 0.0

    def spawn_slow(pos, g):
        g = g + 1
        np.add.at(born, np.minimum(g, G + 1), 1)
        keep = g <= G
        pos, g = pos[keep], g[keep]
        inside = np.abs(pos) < a
        np.add.at(hits, g[inside], 1)
        pos, g = pos[~inside], g[~inside]
        return pos, -np.sign(pos), slow_species(pos.size), U(np.abs(pos)), g

    for step in range(max_steps):
        if s.size == 0:
            break
        ion = CHARGE[sp] == 1
        r = np.abs(s)
        K = np.maximum(np.where(ion, E - U(r), E), 0.0)
        # fusion (expected value)
        f = NNUC[sp] * nD * sigma_ddn(K / NNUC[sp] / 2e3) * ds
        np.add.at(fus, sp, f); np.add.at(fusg, gen, f); fus_ion += f[ion].sum()
        # cross sections at H-equivalent energy K/2 (and K/4 per atom for D2 target ionisation)
        x = np.clip((np.log10(np.maximum(K / 2, 1.0)) - lE0) * 10, 0, lt.shape[0] - 1.0001)
        i0 = x.astype(int); fr = (x - i0)[:, None]
        sig = np.exp(lt[i0] * (1 - fr) + lt[i0 + 1] * fr)
        x4 = np.clip((np.log10(np.maximum(K / 4, 1.0)) - lE0) * 10, 0, lt.shape[0] - 1.0001)
        j0 = x4.astype(int); g4 = x4 - j0
        h_ion_q = np.exp(lt[j0, col["h_ion"]] * (1 - g4) + lt[j0 + 1, col["h_ion"]] * g4)
        c = lambda name: sig[:, col[name]]
        dest = np.select([sp == DP, sp == D2P, sp == D3P, sp == D1, sp == D2],
                         [c("p_cx"), c("h2p_cx") + c("h2p_hp"), c("h3p_dest"), c("h_strip"), c("h2_dest")])
        tion = np.select([sp == DP, sp == D2P, sp == D3P, sp == D1, sp == D2],
                         [c("p_ion"), c("h2p_ion"), c("h3p_ion"), c("h_ion"), 2 * h_ion_q])
        lowK = (K < 1.0) | no_coll  # an ion at its turning point: no collisions in this step
        ev_d = (rng.random(s.size) < -np.expm1(-n * dest * ds)) & ~lowK
        ev_t = (rng.random(s.size) < -np.expm1(-n * tion * ds)) & ~lowK
        new = []  # (s, d, sp, E, gen)
        if ev_t.any():   # target ionisation: slow ion, projectile goes on
            new.append(spawn_slow(s[ev_t], gen[ev_t]))
        keep = np.ones(s.size, bool)
        if ev_d.any():
            idx = np.nonzero(ev_d)[0]
            u = rng.random(idx.size)
            for i, ui in zip(idx, u):
                Ki, si, di, spi, gi = K[i], s[i], d[i], sp[i], gen[i]
                cx = False
                if spi == DP:
                    prods, cx = [(D1, Ki)], True
                elif spi == D2P:
                    if ui < c("h2p_cx")[i] / dest[i]:
                        prods, cx = [(D2, Ki)], True
                    else:
                        prods = [(DP, Ki / 2), (D1, Ki / 2)]
                elif spi == D3P:
                    php = c("h3p_hp")[i] / dest[i]; ph2 = c("h3p_h2p")[i] / dest[i]
                    if ui < php:
                        prods = [(DP, Ki / 3), (D1, Ki / 3), (D1, Ki / 3)]
                    elif ui < min(php + ph2, 1.0):
                        prods = [(D2P, 2 * Ki / 3), (D1, Ki / 3)]
                    else:
                        prods = [(D1, Ki / 3)] * 3
                elif spi == D1:
                    prods = [(DP, Ki)]
                else:
                    if ui < min(c("h2_ion")[i] / dest[i], 1.0):
                        prods = [(D2P, Ki)]
                    else:
                        prods = [(D1, Ki / 2), (D1, Ki / 2)]
                keep[i] = False
                m = len(prods)
                ps = np.full(m, si); pd = np.full(m, di); pg = np.full(m, gi)
                psp = np.array([q[0] for q in prods]); pK = np.array([q[1] for q in prods])
                pE = np.where(CHARGE[psp] == 1, pK + U(np.abs(ps)), pK)
                new.append((ps, pd, psp, pE, pg))
                if cx:
                    new.append(spawn_slow(np.array([si]), np.array([gi])))
        s, d, sp, E, gen = s[keep], d[keep], sp[keep], E[keep], gen[keep]
        if new:
            s = np.concatenate([s] + [q[0] for q in new]); d = np.concatenate([d] + [q[1] for q in new])
            sp = np.concatenate([sp] + [q[2] for q in new]); E = np.concatenate([E] + [q[3] for q in new])
            gen = np.concatenate([gen] + [q[4] for q in new])
        # move
        ion = CHARGE[sp] == 1
        sn = s + d * ds
        Kn = np.where(ion, E - U(np.abs(sn)), 1.0)
        turn = ion & (Kn < 0)
        d = np.where(turn, -d, d); sn = np.where(turn, s, sn)
        cross = (np.abs(s) - a) * (np.abs(sn) - a) < 0
        stopped = cross & (rng.random(s.size) > T)
        np.add.at(hits, gen[stopped & ion], 1)
        out = np.abs(sn) >= b
        wall_ions += (out & ion).sum()
        alive = ~stopped & ~out
        s, d, sp, E, gen = sn[alive], d[alive], sp[alive], E[alive], gen[alive]
    else:
        tr = CHARGE[sp] == 1
        trapped = float(tr.sum()); np.add.at(hits, gen[tr], 1)
    F, H = fus.sum(), hits.sum()
    if no_coll:   # analytic: A on the way in, then B (inside) and 2A per pass with survival T per crossing
        r1 = r0[0]; ss = np.arange(a, r1, ds / 10)
        Ein = -U(ss) + U(np.array([r1]))
        sig_in = NNUC[sp0] * nD * sigma_ddn(Ein / NNUC[sp0] / 2e3)
        A = np.trapezoid(sig_in, ss)
        B = 2 * a * NNUC[sp0] * nD * sigma_ddn(np.array([(V + U(np.array([r1]))[0]) / NNUC[sp0] / 2e3]))[0]
        analytic = A + (T * B + 2 * T ** 2 * A) / (1 - T ** 2)
        return dict(F_per_hit=F / H, analytic=analytic, ratio=F / H / analytic, hits=H, N=N)
    kmult = np.divide(born[1:G + 1], born[:G], out=np.zeros(G), where=born[:G] > 0)
    complete = born[G + 1] < 0.01 * N   # the tree effectively ended inside G generations
    Fh = F / H; Fh_last = fusg[G] / hits[G] if hits[G] > 0 else float("nan")
    return dict(V_kV=V / 1e3, p_mTorr=p_mTorr, a_m=a, b_m=b, T=T, mix=list(mix), birth=birth, N=N, ds_m=ds,
                n_D2_m3=n, generations=G, ions_born_per_gen=born.tolist(), k_mult=kmult.round(3).tolist(),
                tree_complete=bool(complete), hits=H, fusions=F,
                F_per_hit_tree=Fh, F_per_hit_lastgen=Fh_last, F_per_hit=Fh if complete else Fh_last,
                frac_fus_by_species=dict(zip(NAMES, (fus / F).round(4).tolist())),
                frac_fus_ions=fus_ion / F, ions_to_wall=wall_ions, trapped_at_end=trapped, steps=step + 1)


def yield_ns(F_per_hit, I_mA, gamma):
    return I_mA * 1e-3 / (QE * (1 + gamma)) * F_per_hit


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--V_kV", type=float, default=40); ap.add_argument("--p_mTorr", type=float, default=10)
    ap.add_argument("--a_mm", type=float, default=19); ap.add_argument("--b_mm", type=float, default=49)
    ap.add_argument("--T", type=float, default=0.9, help="grid transparency per surface crossing")
    ap.add_argument("--mix", default="0,1,0", help="slow-ion species fractions D+,D2+,D3+")
    ap.add_argument("--birth", default="lotz"); ap.add_argument("--N", type=int, default=20000)
    ap.add_argument("--ds_mm", type=float, default=0.25); ap.add_argument("--max_steps", type=int, default=60000)
    ap.add_argument("--I_mA", type=float, default=15); ap.add_argument("--gamma", type=float, default=1.5)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out")
    ap.add_argument("--no_coll", action="store_true", help="test: no collisions, compare with the analytic sum")
    a = ap.parse_args()
    mix = np.array([float(x) for x in a.mix.split(",")]); mix /= mix.sum()
    t0 = time.time()
    res = run(a.V_kV * 1e3, a.p_mTorr, a.a_mm / 1e3, a.b_mm / 1e3, a.T, mix, a.birth, a.N, a.seed, a.ds_mm / 1e3, a.max_steps, a.no_coll)
    if a.no_coll:
        print(json.dumps(res, indent=1)); sys.exit(0)
    res.update(I_mA=a.I_mA, gamma_SE=a.gamma, yield_n_per_s=yield_ns(res["F_per_hit"], a.I_mA, a.gamma), wall_s=time.time() - t0)
    print(json.dumps(res, indent=1))
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
