"""Coronal radiation and mean charge of impurities (Mavrin 2018 polynomial fits).

Source: A. A. Mavrin, Radiation Effects and Defects in Solids 173 (2018) 388,
doi 10.1080/10420150.2018.1462361, as tabulated in the open TORAX code
(torax/_src/physics/radiation/mavrin_fit.py and charge_states, commit 023be2a1).
The coefficients below were copied by hand from those tables (no code imported).
Fit:  log10(L [W m^3]) = sum_k c_k (log10 T_keV)^k ,  Z = same polynomial (not log),
valid 0.1 - 100 keV (T clipped).  Intervals are split at the knots (plain step,
TORAX smooths the joins).  Mavrin's L is the total coronal power (line + recombination
+ bremsstrahlung); check_brems() compares it with Z^2 bremsstrahlung for stripped ions.

Fe is not in the table: log-linear interpolation in Z between Ar and Kr [N].
B, Si, Al are not in the table: fully stripped bremsstrahlung (a lower bound) [N].
"""
import math

C_BREMS = 5.34e-37   # W m^3 keV^-1/2 ; P = C Z^2 n_e n_Z sqrt(T_keV) (NRL formulary, used by MCTrans)

# per species: (knots, [coefficient rows c4..c0 per interval])
COOL = {
    'He': ([], [[2.5020e-02, -9.3730e-02, 1.0156e-01, 3.1469e-01, -3.5551e01]]),
    'Li': ([], [[3.5190e-02, -1.6070e-01, 2.5082e-01, 1.9475e-01, -3.5115e01]]),
    'Be': ([], [[4.1690e-02, -2.1384e-01, 3.8363e-01, 3.7270e-02, -3.4765e01]]),
    'C': ([0.5], [[-7.2904, -16.637, -12.788, -5.0085, -34.738],
                  [4.4470e-2, -0.29191, 0.68856, -0.36687, -34.174]]),
    'N': ([0.5, 2.0], [[-6.9621, -11.570, -6.0605, -2.3614, -34.065],
                       [5.8770e-2, -0.1716, 0.76272, -0.59668, -33.899],
                       [2.835e-2, -0.2279, 0.70047, -0.52628, -33.913]]),
    'O': ([0.3], [[0.0, -5.3765, -17.141, -15.635, -37.257],
                  [1.436e-2, -0.2085, 0.79655, -0.76211, -33.640]]),
    'Ne': ([0.7, 5.0], [[15.648, 28.939, 15.230, 1.7309, -33.132],
                        [0.17244, -0.39544, 0.86842, -0.8775, -33.290],
                        [-0.02693, 0.04396, 0.29731, -0.45345, -33.410]]),
    'Ar': ([0.6, 3.0], [[15.353, 39.161, 30.769, 6.5221, -32.155],
                        [4.9806, -7.6887, 1.5389, 0.5449, -32.530],
                        [-0.08226, 0.1748, 0.61339, -1.6674, -31.853]]),
    'Kr': ([0.447, 2.364], [[-13.564, -40.133, -44.723, -21.484, -34.512],
                            [-5.2704, -2.5865, 1.9148, -0.50091, -31.399],
                            [0.48356, -2.9674, 6.6831, -6.3683, -29.954]]),
    'W': ([1.5, 4.0], [[-0.10103, -1.0311, -0.95126, 0.38304, -30.374],
                       [51.849, -63.303, 22.824, -2.9208, -30.238],
                       [-0.36759, 2.6627, -6.2740, 5.2499, -32.153]]),
}
ZBAR = {
    'C': ([0.7], [[-7.2007, -12.217, -7.3521, -1.7632, 5.8588], [0, 0, 0, 0, 6.0]]),
    'N': ([0.7], [[0, 3.3818, 1.8861, 0.15668, 6.9728], [0, 0, 0, 0, 7.0]]),
    'O': ([0.3, 1.5], [[0, -18.560, -38.664, -22.093, 4.0451],
                       [-4.3092, -0.46261, -0.03705, 0.08018, 7.9878], [0, 0, 0, 0, 8.0]]),
    'Ne': ([0.5, 2.0], [[-25.303, -64.696, -53.631, -13.242, 8.9737],
                        [-7.0678, 3.6868, -0.80723, 0.21413, 9.9532], [0, 0, 0, 0, 10.0]]),
    'Ar': ([0.6, 3.0], [[6.8717, -11.595, -43.776, -20.781, 13.171],
                        [-0.04883, 1.8455, 2.5023, 1.1413, 15.986],
                        [-0.59213, 3.5667, -8.0048, 7.9986, 14.948]]),
    'Kr': ([0.447, 4.117], [[136.30, 463.20, 568.90, 306.38, 77.040],
                            [-102.79, 68.446, 15.744, 1.5186, 24.728],
                            [-2.4682, 13.215, -25.703, 23.443, 25.368]]),
    'W': ([1.5, 4.0], [[16.823, 34.582, 21.027, 16.518, 26.703],
                       [-258.87, -10.577, 255.32, -79.611, 36.902],
                       [15.119, -84.207, 159.85, -100.11, 63.795]]),
}
# atomic number, mass (amu)
ELEM = {'H': (1, 2.5), 'He': (2, 4.0026), 'Li': (3, 6.94), 'Be': (4, 9.012), 'B': (5, 10.811), 'C': (6, 12.011),
        'N': (7, 14.007), 'O': (8, 15.999), 'Ne': (10, 20.18), 'Al': (13, 26.98), 'Si': (14, 28.086),
        'Ar': (18, 39.95), 'Fe': (26, 55.845), 'Kr': (36, 83.80), 'Mo': (42, 95.95), 'W': (74, 183.84)}


def _poly(table, T_keV):
    knots, rows = table
    T = min(max(T_keV, 0.1), 100.0)
    i = sum(1 for k in knots if T >= k)
    x = math.log10(T)
    c4, c3, c2, c1, c0 = rows[i]
    return (((c4 * x + c3) * x + c2) * x + c1) * x + c0


def zbar(sp, T_keV):
    """Mean charge state (coronal)."""
    Z = ELEM[sp][0]
    if sp in ZBAR:
        return min(Z, max(1.0, _poly(ZBAR[sp], T_keV)))
    if sp == 'Fe':   # [N] interpolate fraction of nuclear charge between Ar and Kr
        fa, fk = zbar('Ar', T_keV) / 18.0, zbar('Kr', T_keV) / 36.0
        return Z * (fa + (fk - fa) * (Z - 18) / (36 - 18))
    return float(Z)  # He, Li, Be, B, Al, Si: fully stripped at T >= 0.1 keV [N for B, Al, Si]


def cooling(sp, T_keV):
    """Total coronal power coefficient L [W m^3]: P = n_e n_Z L."""
    if sp in COOL:
        return 10.0 ** _poly(COOL[sp], T_keV)
    if sp == 'Fe':   # [N] log-linear in Z between Ar and Kr
        la, lk = _poly(COOL['Ar'], T_keV), _poly(COOL['Kr'], T_keV)
        return 10.0 ** (la + (lk - la) * (26 - 18) / (36 - 18))
    Z = ELEM[sp][0]  # stripped light ion: bremsstrahlung only (lower bound) [N]
    return C_BREMS * Z * Z * math.sqrt(min(max(T_keV, 0.1), 100.0))


def check_brems(Ts=(5.0, 10.0, 20.0, 40.0)):
    """Ratio of Mavrin L to stripped-ion bremsstrahlung C Z^2 sqrt(T): should be ~1-1.3 for
    light, fully stripped ions at fusion temperatures (Gaunt factor), >>1 for W/Kr (line radiation)."""
    out = {}
    for sp in ['He', 'Be', 'C', 'N', 'O', 'Ne', 'Ar', 'Fe', 'Kr', 'W']:
        out[sp] = {f'{T:g}keV': dict(L=cooling(sp, T), Zbar=zbar(sp, T),
                                     ratio_to_brems_Zbar=cooling(sp, T) / (C_BREMS * zbar(sp, T) ** 2 * math.sqrt(T)))
                   for T in Ts}
    return out


if __name__ == '__main__':
    import json
    print(json.dumps(check_brems(), indent=1))
