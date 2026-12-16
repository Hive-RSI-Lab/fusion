#!/usr/bin/env python3
"""r3 checks -> results/checks.json: r3 binary identity with switches off (3 points), transport coefficients
against Braginskii, round-2 point reproduced with r2 physics, and the effect of each new term alone."""
import os, json, hashlib
import mct, mixpoint as MP, transport as TR
import ledger as LG

out = {}
pts = [dict(V=5e6, B_mid=3.0, B_throat=18.0, n20=0.6, width=0.25), dict(V=3e6, B_mid=3.125, B_throat=25.0, n20=0.0456, width=0.187),
       dict(V=3e6, B_mid=25 / 7, B_throat=25.0, n20=0.4, width=0.15)]
ident = []
for p in pts:
    c = mct.config(**p)
    a, b, d = (mct.run(c, binary=x)[1] for x in ('pristine', 'r2', 'r3'))
    e = {'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': 0.714, 'MCT_PICKUP_HEATING': 1}
    g, h = (mct.run(c, e, x)[1] for x in ('r2', 'r3'))
    ident.append(dict(point=p, n_bytes=len(a), r3_off_equals_pristine=a == d, r2_off_equals_pristine=a == b, r3_equals_r2_with_r2_switches=g == h,
                      sha256=hashlib.sha256(d.encode()).hexdigest()))
out['identity'] = ident
assert all(i['r3_off_equals_pristine'] and i['r3_equals_r2_with_r2_switches'] and i['n_bytes'] > 500 for i in ident)
out['braginskii'] = TR.bench()
zt = {}
from atomic import zbar
for ze in (1.2, 1.5, 2.0, 2.4, 3.0):
    for sp in ('He', 'C', 'O', 'Ar', 'Fe', 'W'):
        Z = zbar(sp, 20.0)
        c = (ze - 1) / (Z * Z - Z)
        f = 1 - Z * c
        if f <= 0:
            continue
        F = TR.factors(f, [(c, MP.MASS[sp], Z)])
        zt[f'{sp}_{ze}'] = dict(c=c, f_fuel=f, viscosity_over_MCTrans=float(F['S_VISC'] * f * f), viscosity_per_fuel2=float(F['S_VISC']))
out['viscosity_vs_Zeff'] = zt


def q(r):
    if not r.get('_ok'):
        return None
    row = dict(r, V=V, Bmax=Bmax, Rm=Rm, Bmid=Bm, width=w, gap=1.5, length=20.0, P_aux=0.0, n20=n20, R_mid=1.5 + w / 2)
    return LG.ledger(row, 0.6, 'qlim', 'nom')['Q_p']


V, Bmax, Rm, s, w = 3e6, 25.0, 8.0, 0.07, 0.187
Bm = Bmax / Rm; n20 = s * 0.6 * (Bm / 3) ** 2
t = {}
for lab, imp in (('O Z_eff 3', {'O': 0.0357}), ('Ar Z_eff 3', {'Ar': 0.00654})):
    k = dict(imp=imp, ash='none', pickup=False)
    t[lab] = {'round-2 physics': q(MP.solve(V, Bm, Bmax, n20, w, phys='r2', **k)),
              'dilution + radiation only': q(MP.solve(V, Bm, Bmax, n20, w, parts=(), **k)),
              '+ ion viscosity only': q(MP.solve(V, Bm, Bmax, n20, w, parts=('visc',), **k)),
              '+ ion conduction only': q(MP.solve(V, Bm, Bmax, n20, w, parts=('kappa',), **k)),
              '+ parallel ion scattering only': q(MP.solve(V, Bm, Bmax, n20, w, parts=('par',), **k)),
              'all terms': q(MP.solve(V, Bm, Bmax, n20, w, **k))}
out['term_by_term_Qp_at_r2_best_3MV_point'] = t
json.dump(out, open(os.path.join(LG.OUT, 'checks.json'), 'w'), indent=1, default=float)
print(json.dumps(t, indent=1, default=float)); print(out['braginskii'])
