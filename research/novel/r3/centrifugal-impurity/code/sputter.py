"""Physical sputtering yields at normal incidence.

Two published fits, formulas copied by hand (no code imported):
 * Yamamura & Tawara 1996 (At. Data Nucl. Data Tables 62, 149), in the form coded in the open
   RustBCA package (formulas.py, yamamura()); Q and U_s per target from the same table.
 * Eckstein (2007) Bohdansky-type fit with the Kr-C nuclear stopping, parameters (Q, E_th, lambda, mu)
   for D on Fe and D on W from Jacob, Sugiyama, Schmid et al., Nucl. Mater. Energy 2016
   (doi 10.1016/j.nme.2016.05.016), Table 1, which also gives the measured yields used as benchmark.
Compounds (hBN, SiC, Al2O3, SiO2) are a stoichiometric average of the elemental yields
of their constituents, with the lighter-binding constituent's U_s [N]; uncertainty taken as x3.
"""
import math

# target: Z, mass (amu), U_s (eV), Yamamura Q
TARGET = {
    'W': (74, 183.84, 8.9, 0.72), 'Fe': (26, 55.845, 4.28, 0.75), 'Mo': (42, 95.95, 6.82, 0.85),
    'B': (5, 10.811, 5.77, 2.62), 'Si': (14, 28.086, 4.72, 0.66), 'C': (6, 12.011, 7.37, 1.70),
    'Al': (13, 26.98, 3.39, 1.09), 'Cu': (29, 63.546, 4.51, 1.30), 'Ni': (28, 58.69, 5.42, 1.06),
    'Ti': (22, 47.867, 4.84, 0.54),
    'N': (7, 14.007, 2.58, 1.0), 'O': (8, 15.999, 2.58, 1.0),   # gas constituents of compounds [N]: U_s of O from RustBCA table, Q=1
}
PROJ = {'D': (1, 2.014), 'T': (1, 3.016), 'He': (2, 4.0026), 'DT': (1, 2.5)}
COMPOUND = {'hBN': {'B': 1, 'N': 1}, 'SiC': {'Si': 1, 'C': 1}, 'Al2O3': {'Al': 2, 'O': 3}, 'SiO2': {'Si': 1, 'O': 2}}


def yamamura(proj, target, E_eV):
    z1, m1 = PROJ[proj]
    z2, m2, Us, Q = TARGET[target]
    if E_eV <= 0:
        return 0.0
    zz = (z1 ** (2 / 3) + z2 ** (2 / 3)) ** 0.5
    eps = 0.03255 / (z1 * z2 * zz) * m2 / (m1 + m2) * E_eV
    K = 8.478 * z1 * z2 / zz * m1 / (m1 + m2)
    a_star = 0.08 + 0.164 * (m2 / m1) ** 0.4 + 0.0145 * (m2 / m1) ** 1.29
    Eth = (1.9 + 3.8 * m1 / m2 + 0.134 * (m2 / m1) ** 1.24) * Us
    if E_eV <= Eth:
        return 0.0
    se_eps = math.sqrt(eps)
    sn = 3.441 * se_eps * math.log(eps + 2.718) / (1 + 6.355 * se_eps + eps * (-1.708 + 6.882 * se_eps))
    k = 0.079 * (m1 + m2) ** 1.5 / (m1 ** 1.5 * m2 ** 0.5) * z1 ** (2 / 3) * z2 ** 0.5 / (z1 ** (2 / 3) + z2 ** (2 / 3)) ** 0.75
    se = k * se_eps
    return 0.42 * a_star * Q * K * sn / Us / (1 + 0.35 * Us * se) * (1 - math.sqrt(Eth / E_eV)) ** 2.8


ECK = {('D', 'Fe'): (0.0919, 40.9, 0.2743, 1.3489), ('D', 'W'): (0.0183, 228.8, 0.3583, 1.441)}


def eckstein(proj, target, E_eV):
    q, Eth, lam, mu = ECK[(proj, target)]
    z1, m1 = PROJ[proj]
    z2, m2 = TARGET[target][:2]
    if E_eV <= Eth:
        return 0.0
    eps = E_eV * m2 / (m1 + m2) * 0.04685 / (1.44 * z1 * z2 * (z1 ** (2 / 3) + z2 ** (2 / 3)) ** 0.5)
    w = eps + 0.1728 * math.sqrt(eps) + 0.008 * eps ** 0.1504
    sn = 0.5 * math.log(1 + 1.2288 * eps) / w
    x = (E_eV / Eth - 1) ** mu
    return q * sn * x / (lam / w + x)


def yield_any(proj, target, E_eV):
    """Atoms released per incident ion. Compounds: atoms of every constituent (total)."""
    if target in COMPOUND:
        comp = COMPOUND[target]
        n = sum(comp.values())
        return sum(c / n * yamamura(proj, el, E_eV) for el, c in comp.items())
    return yamamura(proj, target, E_eV)


def constituents(target):
    return COMPOUND.get(target, {target: 1})


# Jacob et al. 2016 Table 1 (keV, Fe WL, Fe RBS, W WL, W RBS) [M]
JACOB = [(0.06, 2.30e-3, 9.4e-4, None, None), (0.1, 7.69e-3, 0.0101, None, None), (0.2, 0.0292, 0.0226, None, None),
         (0.3, 0.0255, 0.0336, None, 3.0e-4), (0.4, 0.0394, 0.0412, None, 1.17e-3), (0.5, 0.0407, 0.0563, 1.14e-3, 1.41e-3),
         (0.7, 0.0463, 0.0571, 1.62e-3, 3.11e-3), (1.0, 0.0413, 0.0740, 6.12e-3, 6.30e-3), (1.5, 0.0347, 0.0542, 6.29e-3, 7.84e-3),
         (2.0, 0.0312, 0.0400, 5.36e-3, 9.58e-3)]


def benchmark():
    rows, stats = [], {}
    for E, fwl, frbs, wwl, wrbs in JACOB:
        for tgt, ms in (('Fe', (fwl, frbs)), ('W', (wwl, wrbs))):
            for meth, ym in zip(('WL', 'RBS'), ms):
                if ym is None:
                    continue
                y1, y2 = yamamura('D', tgt, E * 1e3), eckstein('D', tgt, E * 1e3)
                rows.append(dict(E_keV=E, target=tgt, method=meth, measured=ym, yamamura=y1, eckstein=y2))
    for tgt in ('Fe', 'W'):
        for fit in ('yamamura', 'eckstein'):
            lr = [math.log10(r[fit] / r['measured']) for r in rows if r['target'] == tgt and r[fit] > 0]
            nz = sum(1 for r in rows if r['target'] == tgt and r[fit] == 0)
            stats[f'{tgt}_{fit}'] = dict(n=len(lr), n_zero=nz, mean_log10_ratio=sum(lr) / len(lr),
                                         max_abs_log10_ratio=max(abs(x) for x in lr))
    return rows, stats


def table(energies_keV=(0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 5, 10, 30, 100, 300, 500)):
    out = []
    for proj in ('D', 'T', 'He'):
        for tgt in ('W', 'Fe', 'Mo', 'B', 'C', 'hBN', 'SiC', 'Al2O3', 'SiO2'):
            for E in energies_keV:
                out.append(dict(proj=proj, target=tgt, E_keV=E, Y=yield_any(proj, tgt, E * 1e3)))
    return out


if __name__ == '__main__':
    rows, st = benchmark()
    for r in rows:
        print(r)
    print(st)
    for E in (0.1, 0.3, 1, 10, 100, 350):
        print(E, {t: '%.2e' % yield_any('DT', t, E * 1e3) for t in ('W', 'Fe', 'hBN', 'SiO2', 'Al2O3', 'SiC')},
              'He-W %.2e' % yield_any('He', 'W', E * 1e3))
