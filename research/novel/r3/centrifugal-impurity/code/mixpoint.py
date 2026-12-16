"""One operating point of MCTrans++ (r3 binary) made self-consistent with an impurity mix. [N]

imp   : external impurities {symbol: n_z/n_e}, e.g. {'O': 0.004, 'W': 1e-5}
ash   : 'none' | 'conf' (thermal He confined like any ion, behind its own centrifugal barrier)
phys  : 'r2'  impurities act as in round 2 (Z_eff in bremsstrahlung, fuel fraction in fusion)
        'full' dilution, ion viscosity / conduction / parallel scattering, i-e exchange, Mavrin radiation
Iterates MCTrans++ until T_e, T_i, f and the ash fraction settle.

He balance per m^3:   S_a (1 - prompt loss) = n_He (nu_par,He + nu_cl)
  nu_par,He = nu_par,i * 3.162 * [chi_i e^chi_i] / [chi_He e^chi_He] * ln(R S)/ln(R S)
  (Pastukhov rate, pitch-angle scattering at E = chi T scales as Z^2/sqrt(m): 4 sqrt(2.5/4) = 3.16)
  chi_i = Q_par_i/(Gamma_par T_i) - 1 from the code; chi_j = [(A_j/2.5) W + Z_j phi]/T_i with
  W = m_i u^2 (1 - 1/R_m)/2 and phi = chi_i T_i - W (ambipolar potential of the code's own solution).
  nu_cl = the code's classical fuel loss rate; classical transport in fact drives He INWARD, so this
  is an optimistic (low-ash) choice; ash_cl=False removes it.
"""
import math
import atomic as AT
import transport as TR
import mct

AMU, QE = 1.66053907e-27, 1.602176634e-19
MASS = {'He': 4.0026, 'Li': 6.94, 'Be': 9.012, 'B': 10.81, 'C': 12.011, 'N': 14.007, 'O': 15.999, 'Ne': 20.18, 'Al': 26.98,
        'Si': 28.085, 'Ti': 47.87, 'Ar': 39.95, 'Cr': 52.0, 'Fe': 55.845, 'Kr': 83.8, 'Xe': 131.3, 'W': 183.84}


def mix(imp, Te):
    """-> f, Z_eff, [(c, A, Zbar)], radiation ratio (Mavrin total / bremsstrahlung of the mix)"""
    L = [(c, MASS[s], AT.zbar(s, Te)) for s, c in imp.items() if c > 0]
    f = 1 - sum(c * z for c, a, z in L)
    ze = f + sum(c * z * z for c, a, z in L)
    rad = f + sum(c * AT.cooling(s, Te) / (AT.C_BREMS * math.sqrt(Te)) for s, c in imp.items() if c > 0)
    return f, ze, L, rad / ze


def barriers(r, Rm):
    Rc = 0.5 * (r['R_inner'] + r['R_outer'])
    m, u = 2.5 * AMU, r['u_ms']
    G = r['P_drive_par_code'] / (m * u * u * (r['R_exhaust'] / Rc) ** 2)   # parallel ion loss, 1/s
    Ti = r['Ti_keV']
    W = 0.5 * m * u * u * (1 - 1 / Rm) / QE / 1e3      # keV
    chi = r['Q_par_i'] / (G * Ti * 1e3 * QE) - 1
    return G, chi, W, chi * Ti - W


def solve(V, Bmid, Bmax, n20, w, imp=None, ash='conf', phys='full', pickup=True, aux=0.0, ash_cl=True, f_ash=1.0,
          length=20.0, itmax=60, tol=1e-3, parts=('visc', 'kappa', 'par', 'ei', 'class'), par_fudge=None, perp_fudge=None, **kw):
    imp = dict(imp or {})
    Te, cHe = 15.0, (0.01 if ash != 'none' else 0.0)
    prev = None
    cH_hist = []
    r = None
    for it in range(itmax):
        cur = dict(imp)
        if cHe > 0:
            cur['He'] = cur.get('He', 0) + cHe
        f, ze, L, rad = mix(cur, Te)
        if f <= 0.05:
            return dict(_ok=False, why='diluted')
        env = {'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': f}
        if pickup:
            env['MCT_PICKUP_HEATING'] = 1
        F = TR.factors(f, L)
        if phys == 'full':
            env['MCT_ION_FRACTION'] = f
            names = dict(visc='S_VISC', kappa='S_KAPPA', par='S_PAR', ei='S_EI')
            names['class'] = 'S_CLASS'
            for p in parts:
                env['MCT_' + names[p]] = F[names[p]]
            share = (ze - f) / ze
            if share > 1e-6:
                env['MCT_RECOMB_EION_KEV'] = Te * (rad - 1) / share
        r, _ = mct.run(mct.config(V, Bmid, Bmax, n20, w, zeff=ze, aux=aux, length=length, par_fudge=par_fudge,
                                  perp_fudge=perp_fudge, **kw), env, 'r3', 'mix')
        # a partial MCTrans print (no parallel-loss line) is treated as no solution (round 3: two 5 MV graphite mixes)
        if not r['_ok'] or any(k not in r for k in ('Ti_keV', 'Te_keV', 'P_drive_par_code', 'Q_par_i', 'u_ms')) \
                or r['Ti_keV'] <= 0.2 or r['Te_keV'] <= 0.2:
            return dict(_ok=False, why='no solution')
        G, chi, W, phi = barriers(r, Bmax / Bmid)
        ne = n20 * 1e20
        Sa = r['P_alpha_fus'] / (3.52e6 * QE) / r['volume_m3']
        prompt = min(1.0, r['P_alpha_prompt'] / r['P_alpha_fus']) if r['P_alpha_fus'] > 0 else 0
        cnew, chiHe = 0.0, float('nan')
        if ash != 'none':
            nu_i = G / (f * ne * r['volume_m3'])
            chiHe = (4.0026 / 2.5 * W + 2 * phi) / r['Ti_keV']
            nu = nu_i * 3.162 * chi * math.exp(min(chi, 300)) / (max(chiHe, 0.1) * math.exp(min(chiHe, 300)))
            if ash_cl:
                nu += max(0.0, 1 / r['tau_i'] - nu_i) if r['tau_i'] > 0 else 0
            cnew = f_ash * Sa * (1 - prompt) / nu / ne
            cnew = min(cnew, 0.6)
            # dilution feedback: S_a ~ f^2, so solve c = K (1 - x - 2c)^2 with K from this pass
            K = cnew / f ** 2
            f0 = f + 2 * cHe
            a, b, c0 = 4 * K, -(4 * K * f0 + 1), K * f0 ** 2
            cnew = (-b - math.sqrt(max(0, b * b - 4 * a * c0))) / (2 * a) if K > 1e-12 else cnew
        state = (r['Te_keV'], r['Ti_keV'], cnew)
        done = prev and all(abs(x - y) <= tol * (abs(x) + 1e-4) for x, y in zip(state, prev)) and abs(cnew - cHe) < 2e-3 * (cnew + 1e-4)
        # limit cycle: MCTrans prints T to 0.1 keV, so after 20 passes T can be frozen while c_He flips by <1 %;
        # accept that (before this, such points were thrown away as unsolved: W 3e-6 on the TMX optimum, round 3)
        if not done and it >= 20 and prev and all(abs(x - y) <= tol * (abs(x) + 1e-4) for x, y in zip(state[:2], prev[:2])) \
                and abs(cnew - cHe) < 1e-2 * (cnew + 1e-4):
            done = True
        if done:
            break
        relax = 1.0 if it < 2 else (0.6 if it < 15 else 0.3)
        prev = state
        Te = Te + relax * (r['Te_keV'] - Te)
        cHe = cHe + relax * (cnew - cHe)
    r.update(_ok=bool(done), f_fuel=f, zeff=ze, c_He=cHe, chi_i=chi, chi_He=chiHe, W_keV=W, phi_keV=phi, rad_ratio=rad, iters=it + 1,
             burnup=(Sa * ne ** 0 / (ne * f) * r['tau_i'] * 2) / (1 + Sa / (ne * f) * r['tau_i'] * 2), **F)
    return r


if __name__ == '__main__':
    V, Bmax, Rm, s, w = 3e6, 25.0, 8.0, 0.07, 0.187
    Bm = Bmax / Rm; n20 = s * 0.6 * (Bm / 3) ** 2
    qp = lambda r: 5.0 * r['P_alpha_fus'] / (r['P_drive_visc'] + r['P_drive_cx'] + r['P_drive_par_code'] / Rm) if r.get('P_alpha_fus') else 0
    for pick in (False, True):
        for lab, k in {'r2 O Zeff3': dict(imp={'O': 0.0357}, ash='none', phys='r2'), 'clean no ash': dict(ash='none'),
                       'clean + ash': dict(), 'clean + ash, no classical ash loss': dict(ash_cl=False),
                       'O Zeff3 full, no ash': dict(imp={'O': 0.0357}, ash='none'), 'O 0.4% + ash': dict(imp={'O': 0.004})}.items():
            r = solve(V, Bm, Bmax, n20, w, pickup=pick, **k)
            print(pick, lab, {a: round(r[a], 4) if isinstance(r[a], float) else r[a] for a in ('_ok', 'f_fuel', 'zeff', 'c_He', 'Te_keV', 'Ti_keV', 'Mach', 'chi_i', 'chi_He', 'tau_i', 'burnup', 'iters') if a in r}, 'Qp %.2f' % qp(r), r.get('why', ''))
