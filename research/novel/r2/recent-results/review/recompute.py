"""Independent reviewer recompute (no imports from the track's code).
1. Astra B (V 80 m3, A 10, B 6 T, <beta> 5%, T 15 keV, iota 0.9): ISS04 tau_E self-consistent
   (P = W/tau) and fixed-P (86 MW), and Q_eng with the round-1 ledger, for f_ren 0.8 / 1.0 / 1.1 / 1.4.
   Also: f_ren needed for Q_eng = 1 (SC), and the f_ren=1 SC tau scanned over T and beta to check the
   kill does not hinge on the chosen operating point.
2. Simpson dipole: <p> and implied peaking from the paper's stated stored energy U_p (543 / 263 MJ,
   arXiv 2602.20564 Table 6), instead of the track's W = tau (Paux + Pfus/5); and the 30 m3, 3 T
   round-1 geometry Q_eng at that peaking.
Bosch-Hale D-T reactivity written out here from the 1992 NF paper coefficients."""
import math

KEV = 1.602176634e-16; MU0 = 4e-7 * math.pi; EDT = 17.59e6 * 1.602176634e-19


def sv_dt(T):  # m^3/s, Bosch & Hale 1992
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG**2 / (4 * th)) ** (1 / 3)
    return C1 * th * math.sqrt(xi / (mrc2 * T**3)) * math.exp(-3 * xi) * 1e-6


def iss04_coef(a, R, n19, B, iota, fren):  # tau = coef * P_MW^-0.61
    return 0.134 * fren * a**2.28 * R**0.64 * n19**0.54 * B**0.84 * iota**0.41


def plasma(T, V, B, beta):
    p = beta * B**2 / (2 * MU0); ne = p / (2 * T * KEV)
    Pf = 0.25 * ne**2 * sv_dt(T) * EDT * V
    Pbr = 5.35e-37 * ne**2 * math.sqrt(T) * V
    return p, ne, Pf, 1.5 * p * V, Pbr


def q_eng(Pf, W, tau, Pbr, Psyn, Pimp, fa, other, eta_h=0.6):
    Ph = max(W / tau + Pbr + Psyn + Pimp - 0.2 * fa * Pf, 0.0)
    return 0.42 * (Pf + Ph) / (Ph / eta_h + other), Ph


def astra(fren, T=15.0, V=80.0, B=6.0, beta=0.05, A=10.0, iota=0.9):
    a = (V / (2 * math.pi**2 * A)) ** (1 / 3); R = A * a
    p, ne, Pf, W, Pbr = plasma(T, V, B, beta)
    c = iss04_coef(a, R, ne / 1e19, B, iota, fren)
    tau_sc = (c * (W / 1e6) ** -0.61) ** (1 / 0.39)
    tau_fp = c * 86.0 ** -0.61
    Qsc, _ = q_eng(Pf, W, tau_sc, Pbr, 5e6, 3e6, 0.95, 20e6)
    Qfp, _ = q_eng(Pf, W, tau_fp, Pbr, 5e6, 3e6, 0.95, 20e6)
    return dict(a=a, R=R, ne=ne, Pf=Pf, W=W, tau_sc=tau_sc, tau_fp=tau_fp, Qsc=Qsc, Qfp=Qfp)


def bisect(f, lo, hi, n=200):
    flo = f(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi); fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


print('== 1. Astra B, A 10, iota 0.9, B 6 T, <beta> 5%, T 15 keV, V 80 m3, no ash')
r = astra(1.0)
print(f'   a {r["a"]:.3f} m  R {r["R"]:.2f} m  ne {r["ne"]:.3e}  Pf {r["Pf"]/1e6:.0f} MW  W {r["W"]/1e6:.1f} MJ')
print('   f_ren  tau_SC(s)  W/tau(MW)  Q_SC   tau_FP(s)  Q_FP')
for fr in (0.8, 1.0, 1.1, 1.4):
    r = astra(fr)
    print(f'   {fr:4.2f}   {r["tau_sc"]:.4f}    {r["W"]/r["tau_sc"]/1e6:7.0f}   {r["Qsc"]:.3f}   {r["tau_fp"]:.3f}     {r["Qfp"]:.3f}')
fq1 = bisect(lambda fr: astra(fr)['Qsc'] - 1.0, 0.5, 6.0)
print(f'   f_ren needed for Q_eng = 1 (SC, A 10, iota 0.9): {fq1:.2f}')
best = max(((astra(1.0, T=T, beta=b)['Qsc'], T, b) for T in range(4, 31) for b in [x / 1000 for x in range(10, 101, 5)]))
print(f'   best SC Q_eng at f_ren 1 over T 4-30 keV and <beta> 1-10% (no other change): {best[0]:.3f} at T {best[1]} keV, beta {best[2]}')
best14 = max(((astra(1.4, T=T, beta=b)['Qsc'], T, b) for T in range(4, 31) for b in [x / 1000 for x in range(10, 101, 5)]))
print(f'   same at f_ren 1.4: {best14[0]:.3f} at T {best14[1]} keV, beta {best14[2]}')

print('\n== 2. Simpson dipole: <p> from the paper stored energy U_p, and implied peaking')
SIM = {'A': dict(V=1.36e4, Pfus=667e6, Up=543e6, Up_track=623e6),
       'B': dict(V=7.41e3, Pfus=237e6, Up=263e6, Up_track=None)}
pk = {}
for k, s in SIM.items():
    p = 2 * s['Up'] / (3 * s['V'])
    for T in (10, 15, 20):
        ne = p / (2 * T * KEV); Pflat = 0.25 * ne**2 * sv_dt(T) * EDT * s['V']
        pk[(k, T)] = s['Pfus'] / Pflat
    print(f'   {k}: <p> from U_p {p/1e3:.1f} kPa; implied peaking at 10/15/20 keV '
          f'{pk[(k,10)]:.2f} / {pk[(k,15)]:.2f} / {pk[(k,20)]:.2f}')
print('   (track used W = tau (Paux + Pfus/5): <p> 30.5 / 33.5 kPa, peaking at 15 keV 6.3 / ~3.6)')

print('\n== 3. Round-1 geometry, 30 m3, 3 T, T 15 keV, tau 0.65 s and inf, house load 25 MW, fa 0.9,')
print('      Psyn 2 MW, Pimp 3 MW, peaking applied to Pf and Pbr (same convention as the track)')
for peak_lbl, peak in (('flat', 1.0), ('track 6.3', 6.3), ('U_p A @15keV', pk[('A', 15)]), ('U_p B @15keV', pk[('B', 15)])):
    for beta in (0.0437, 0.0484):
        out = []
        for tau in (0.65, float('inf')):
            p, ne, Pf, W, Pbr = plasma(15.0, 30.0, 3.0, beta)
            Pf *= peak; Pbr *= peak
            Q, Ph = q_eng(Pf, W, tau, Pbr, 2e6, 3e6, 0.9, 25e6) if math.isfinite(tau) else \
                q_eng(Pf, W, 1e30, Pbr, 2e6, 3e6, 0.9, 25e6)
            out.append(f'tau {tau}: Pf {Pf/1e6:5.1f} MW Q_eng {Q:.2f}')
        print(f'   {peak_lbl:13s} beta {beta}: ' + ' | '.join(out))
for peak_lbl, peak in (('track 6.3', 6.3), ('U_p A @15keV', pk[('A', 15)])):
    for tau in (0.65, float('inf')):
        def f(beta):
            p, ne, Pf, W, Pbr = plasma(15.0, 30.0, 3.0, beta)
            t = tau if math.isfinite(tau) else 1e30
            return q_eng(Pf * peak, W, t, Pbr * peak, 2e6, 3e6, 0.9, 25e6)[0] - 1.0
        print(f'   beta for Q_eng 1, peaking {peak_lbl}, tau {tau}: {bisect(f, 0.005, 1.0):.4f}')
