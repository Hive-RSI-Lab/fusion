"""Check of hybrid D's mechanism: is the ion heating that channelling saves real, or an artefact of pinning Ti >= Te?

In hyb_d_qi.py the parent is pinned at Ti = Te, so P_ie = 0 and the classical alpha heat that lands on electrons
(83 % at 10 keV) cannot reach the ions: the ions need heaters and the electron surplus is thrown away. A real
plasma with no ion heater runs Ti < Te and the electrons feed the ions through P_ie. Here both parent and hybrid
may choose Ti/Te in [0.5, 1.8] (P_ie signed; the ion-channel penalty k_i gives no bonus when Ti < Te).
Usage: check_d_split.py <case>|merge  -> results/check_D_split.json
"""
import os
import sys
import json
import common as C
import hyb_d_qi as D

SPEC = [s if s[0] != 'tr' else ('tr', 0.5, 1.8) for s in D.SPEC]
FIX0 = dict(fch=0.0, rho=3.0)
PAR, PAR_A = D.NOM, D.ADV       # parent = same physics with f_ch = 0 (no waves) and rho = 3 (no ash pumping)
CASES = dict(
    parent_split_2000MW=(PAR, PAR_A, 'robust', FIX0, 2000.),
    D_split_2000MW=(D.NOM, D.ADV, 'robust', {}, 2000.),
    parent_split_5000MW=(PAR, PAR_A, 'robust', FIX0, 5000.),
)
PARTS = os.path.join(C.RES, 'check_D_split_parts')


def run(k):
    n, a, mode, fix, Pmax = CASES[k]
    sp = C.Space([s if s[0] not in fix else (s[0], fix[s[0]] * 0.9999 if fix[s[0]] else 0.0, fix[s[0]] * 1.0001 if fix[s[0]] else 1e-9)
                  for s in SPEC])
    r = C.search(D.make(n, a, mode, Pmax=Pmax), sp)
    r['spearman'] = C.spearman(sp, r.pop('U'), r.pop('O')); r.pop('best_u')
    b = r['best_aux']
    print(f"{k:22s} Qn {b['Qn']:.2f} ({b['netn']:+.0f}) Qa {b['Qa']:.2f} ({b['neta']:+.0f}) Pf {b['Pf']:.0f} Pie {b['Pie']:.0f} "
          f"Ph {b['Phi']:.0f}+{b['Phe']:.0f}", {q: round(v, 3) for q, v in r['best_x'].items()}, flush=True)
    return dict(nominal=n, adverse=a, mode=mode, fixed=fix, Pmax=Pmax, **r)


if __name__ == '__main__':
    arg = sys.argv[1]
    if arg in CASES:
        os.makedirs(PARTS, exist_ok=True)
        C.dump(os.path.join('check_D_split_parts', arg + '.json'), run(arg))
    else:
        out = dict(doc=__doc__)
        for k in CASES:
            fp = os.path.join(PARTS, k + '.json')
            out[k] = json.load(open(fp)) if os.path.exists(fp) else dict(missing=True)
        C.dump('check_D_split.json', out)
