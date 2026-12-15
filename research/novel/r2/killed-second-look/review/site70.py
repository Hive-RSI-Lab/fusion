"""Fixed 70.6 MW site load (lab P_site_ref, no length scaling): shortest 25 T machine with Q_eng >= 1."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tandem_check as t
for Bmm in (24.0, 26.0):
    cal = t.calib(Bmm)
    best = None
    for L in t.L_GRID:
        for Bc in t.BC_GRID:
            n, V, pf = t.core(Bc, L)
            m0 = t.machine(L, Bc, 25.0, 1.0, cal, 0.0, 0.0)
            # site_fixed_per50 chosen so that site term = 70.6 MW
            m = t.machine(L, Bc, 25.0, 1.0, cal, 0.0, 70.6 * 50 / m0["L_tot"])
            if m["Q_eng"] >= 1 and best is None:
                best = m
        if best: break
    print(Bmm, best)
