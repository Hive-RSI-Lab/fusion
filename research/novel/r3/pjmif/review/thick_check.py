"""Independent verifier check (not the track's code): how thick is a perfectly symmetric jet-formed
Xe liner when it reaches the target, and what does that do to G and Q_eng?

Own 1-D spherical Lagrangian hydro (staggered grid, von Neumann-Richtmyer + linear viscosity,
gamma 5/3, optional temperature cap p <= rho*ccap^2 as a stand-in for radiative cooling).
Liner: 18.19 g Xe, shell from R_w = 500 cm to R_w + L_j, inward at 55 km/s, launched at Mach M
(adiabatic sound speed). Inner side is vacuum. Zones that cross r_rec = 4.5 cm are removed.
Snapshot when 0.5 % of the mass has crossed r_rec (same trigger as the track): 10-90 % mass span.
Then G from the published LH17 thickness points (Table III: 1 cm -> 22, 2 cm -> 0.10) as an
upper bound (gain falls monotonically with thickness), and Q_eng from a ledger written here.
Usage: python thick_check.py  -> review/thick_check.json
"""
import json, math, os, sys
import numpy as np

def shell(M=28.7, Mcap=37.0, Lj=10.0, chirp=0.0, nz=400, v0=5.5e4, Rw=5.0, mass=18.19e-3, rrec=0.045, gam=5/3):
    # SI units inside
    L = Lj * 1e-2
    r = np.linspace(Rw, Rw + L, nz + 1)
    V = 4 * np.pi / 3 * (r[1:] ** 3 - r[:-1] ** 3)
    m = mass * V / V.sum()
    u = -v0 * (1 + chirp * (r - Rw - 0.5 * L) / L)
    cs0 = v0 / M
    rho = m / V
    e = cs0 ** 2 / (gam * (gam - 1)) * np.ones(nz)        # specific internal energy, p = (g-1) rho e
    ccap2 = (v0 / Mcap) ** 2 if Mcap > 0 else None
    alive = np.ones(nz, bool)                                # zone not yet crossed r_rec
    mtot = m.sum(); t = 0.0; nstep = 0
    while True:
        V = 4 * np.pi / 3 * (r[1:] ** 3 - r[:-1] ** 3)
        rho = m / V
        p = (gam - 1) * rho * e
        if ccap2 is not None:
            p = np.minimum(p, rho * ccap2); e = p / ((gam - 1) * rho)
        du = u[1:] - u[:-1]
        cs = np.sqrt(gam * p / rho)
        q = np.where(du < 0, rho * (2.0 * du ** 2 + 0.3 * cs * (-du)), 0.0)
        P = p + q
        P = np.where(alive, P, 0.0)
        dr = r[1:] - r[:-1]
        dt = 0.25 * np.min((dr / (cs + 2 * np.abs(du) + 1.0))[alive])
        # momentum: interior nodes; vacuum on both free edges of the live block
        A = 4 * np.pi * r ** 2
        f = np.zeros(nz + 1); f[1:-1] = (P[:-1] - P[1:]) * A[1:-1]
        f[0] = -P[0] * A[0]; f[-1] = P[-1] * A[-1]
        mn = np.zeros(nz + 1); mn[1:-1] = 0.5 * (m[:-1] + m[1:]); mn[0] = 0.5 * m[0]; mn[-1] = 0.5 * m[-1]
        # inner node of the live block sees vacuum
        k = np.argmax(alive)
        f[k] = -P[k] * A[k]; mn[k] = 0.5 * m[k]
        u = u + dt * f / mn
        rn = r + dt * u
        Vn = 4 * np.pi / 3 * (rn[1:] ** 3 - rn[:-1] ** 3)
        e = e - (P) * (Vn - V) / m
        e = np.maximum(e, 1e-6 * cs0 ** 2)
        r = rn; t += dt; nstep += 1
        crossed = alive & (r[1:] < rrec)
        alive &= ~crossed
        if m[~alive].sum() > 0.005 * mtot or nstep > 3_000_000:
            break
    rc = 0.5 * (r[1:] + r[:-1]); c = np.cumsum(m) / mtot
    r10 = rc[np.searchsorted(c, 0.10)]; r90 = rc[np.searchsorted(c, 0.90)]
    return dict(M=M, Mcap=Mcap, Lj_cm=Lj, chirp=chirp, t_us=t * 1e6, steps=nstep,
                thick_10_90_cm=(r90 - r10) * 100, r10_cm=r10 * 100, r90_cm=r90 * 100,
                vrms_kms=float(np.sqrt(np.sum(m * (u[:-1] - np.sum(m * u[:-1]) / mtot) ** 2) / mtot)) / 1e3)

def G_upper(L_cm):
    """upper bound on G from LH17 Table III published points (log-linear between 1 cm/22 and 2 cm/0.10;
    beyond 2 cm the published trend only falls, so 0.10 is an upper bound)"""
    if L_cm <= 1: return 22.0
    if L_cm <= 2: return math.exp(math.log(22) + (math.log(0.10) - math.log(22)) * (L_cm - 1))
    return 0.10

def qeng(G, EL=27.7, Mn=1.2, fn=0.8, eta_th=0.40, eta_wp=0.5, house_at_G=22.0, Rplant=6.0):
    """own ledger after reactor/plant.py conventions; house loads sized at G=22 and held"""
    def th(G):
        Ef = G * EL
        Pth0 = Mn * fn * Ef + (1 - fn) * Ef + EL + 0.133
        Ppump = 0.01 * Pth0
        return Ef, Pth0 + 0.9 * Ppump, Ppump
    Ef, Pth, _ = th(G)
    Ef22, Pth22, Ppump22 = th(house_at_G)
    house = Ppump22 + 0.0076 * Ef22 + 70.6 * (Rplant / 8.94) ** 2 + 0.0435 * Pth22 + 1.0
    rec = EL / eta_wp + 0.133 / 0.10 + house
    gross = eta_th * Pth
    return dict(G=G, Q_eng=gross / rec, net_MWe=gross - rec, gross=gross, recirc=rec, house=house)

if __name__ == "__main__":
    rows = []
    for M, cap, L, ch in ((28.7, 37, 10, 0), (28.7, 37, 30, 0), (28.7, 0, 10, 0), (63, 63, 10, 0), (63, 0, 10, 0), (28.7, 37, 30, 0.05)):
        s = shell(M=M, Mcap=cap, Lj=L, chirp=ch); s["G_upper_LH17"] = G_upper(s["thick_10_90_cm"]); rows.append(s)
        print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()}), flush=True)
    # velocity jitter alone (HyperJet 5.8 % shot-to-shot): arrival-radius spread R_w * sigma_v / v
    sig_r = 500 * 0.058
    jit = dict(sigma_v_over_v=0.058, sigma_r_cm=sig_r, uniform_equiv_width_cm=math.sqrt(12) * sig_r,
               sigma_v_for_Leff_1p1cm=math.sqrt((1.1 ** 2 - 1) / 12) / 500)
    led = {f"G={g}": qeng(g) for g in (22, 9.3, 0.10, 0.006, 0.0)}
    for k, v in led.items(): print(k, {a: round(b, 3) for a, b in v.items()})
    print("jitter", jit)
    out = dict(shells=rows, jitter=jit, ledger=led)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "thick_check.json"), "w"), indent=1)
