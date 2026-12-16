"""ISS04 stellarator confinement (Yamada et al., NF 45 (2005) 1684) and its self-consistent form.
tau = f_ren * 0.134 a^2.28 R^0.64 n19^0.54 B^0.84 P^-0.61 iota^0.41  (P in MW, n19 line-avg in 1e19 m^-3)
Self-consistent (Stellaris, FED 2025, App. A): P = W/tau  ->  tau = (f C W^-0.61)^(1/0.39).
Benchmarks: (1) Stellaris Points A and B, (2) the PROCESS implementation, (3) the 0.465 (n in 1e20) form."""
import json, os, subprocess
import numpy as np

EXP = dict(a=2.28, R=0.64, n=0.54, B=0.84, P=-0.61, i=0.41)


def iss04(a, R, n19, B, P_MW, iota, f_ren=1.0):
    return f_ren * 0.134 * a**2.28 * R**0.64 * n19**0.54 * B**0.84 * P_MW**-0.61 * iota**0.41


def tau_sc(a, R, n19, B, W_MJ, iota, f_ren=1.0):
    """tau with the loss power set by P = W/tau (W in MJ, P in MW)."""
    C = f_ren * 0.134 * a**2.28 * R**0.64 * n19**0.54 * B**0.84 * iota**0.41
    return (C * W_MJ**-0.61) ** (1 / 0.39)


def process_iss04(a, R, n19, B, P, iota):
    """Call the PROCESS function (installed under .envs/process) if present."""
    root = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()
    py = os.path.join(root, '.envs/process/bin/python')
    if not os.path.exists(py):
        return None
    code = ('from process.models.physics.confinement_time import _iss04_stellarator_confinement_time as f;'
            f'print(f({a},{R},{n19},{B},{P},{iota}))')
    r = subprocess.run([py, '-I', '-c', code], capture_output=True, text=True, timeout=300)
    try:
        return float(r.stdout.strip().splitlines()[-1])
    except Exception:
        return None


def main():
    os.makedirs('results', exist_ok=True)
    out = {}
    # (3) coefficient form check: 0.134 * 10^0.54 should equal 0.465 (Infinity Two Eq. 2.2, n in 1e20)
    out['coef_1e20_form'] = 0.134 * 10**0.54
    # (2) PROCESS cross-check at an arbitrary point
    pt = (0.74, 7.4, 14.9, 6.0, 86.0, 1.0)
    out['process_point'] = dict(args=pt, ours=iss04(*pt), process=process_iss04(*pt))
    # (1) Stellaris benchmark. Inputs from Table 5 (a, R, B, W, <n_e>) and Table 1 (iota axis 0.86, edge 0.98).
    # ISS04 needs line-avg density and iota at r/a=2/3; Table 5 gives vol-avg density only, so scan:
    # n_line/n_vol 1.0-1.1 (flat alpha_n=0.35 profile) and iota_2/3 0.86-0.98.
    bench = []
    for name, W, nvol, tau_pub in (('Point A', 504.65, 31.7, 1.46), ('Point B', 533.14, 42.1, 1.99)):
        grid = []
        for kn in (1.0, 1.05, 1.1):
            for io in (0.86, 0.913, 0.98):
                grid.append(tau_sc(1.3, 12.74, nvol * kn, 9.0, W, io))
        mid = tau_sc(1.3, 12.74, nvol * 1.05, 9.0, W, 0.913)
        bench.append(dict(point=name, tau_published=tau_pub, tau_ours_mid=mid, tau_ours_min=min(grid),
                          tau_ours_max=max(grid), ratio_mid=mid / tau_pub, P_loss_MW_mid=W / mid))
    out['stellaris_benchmark'] = bench
    # Closed-form check of Stellaris Eq. A.8 exponents from Eq. A.7 with W ~ n T a^2 R
    k = 1 / 0.39
    out['eqA8_exponents'] = dict(f_ren=k, a=2.28 * k - 2 * (k - 1), B=0.84 * k, iota=0.41 * k,
                                 n19=0.54 * k - (k - 1), R=0.64 * k - (k - 1), T=-(k - 1))
    json.dump(out, open('results/iss04_benchmark.json', 'w'), indent=1)
    print('0.134*10^0.54 =', round(out['coef_1e20_form'], 4), '(paper form 0.465)')
    print('PROCESS cross-check:', out['process_point'])
    for b in bench:
        print(f"{b['point']}: published {b['tau_published']} s, ours {b['tau_ours_mid']:.2f} s "
              f"(range {b['tau_ours_min']:.2f}-{b['tau_ours_max']:.2f}), ratio {b['ratio_mid']:.2f}")
    print('Eq A.8 exponents:', {k2: round(v, 2) for k2, v in out['eqA8_exponents'].items()})


if __name__ == '__main__':
    main()
