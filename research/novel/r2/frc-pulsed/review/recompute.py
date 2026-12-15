"""Independent recompute (reviewer) of the decisive D-T number of track
frc-pulsed: Q_eng of the optimistic_measured corner, for (a) the machine with
the most fusion (README 4.1: E_fus 16 MJ, E_circ 339 MJ, Q_eng 0.197, fusion-off
0.125) and (b) the best-Q_eng machine (Q_eng 0.255, fusion-off 0.236).

Written from the README definitions only; it does not import the track's
frc package. Differences on purpose: own Bosch-Hale DT fit, NRL ion-electron
equilibration (not the Wesson form), numerically integrated rigid-rotor
peaking, x_s frozen at its peak value during the dwell, alpha heating split by
a fixed fraction (bracketed), adiabatic closed-form rise and fall.
Run: python3 review/recompute.py   (seconds, one core)."""
import math
import numpy as np

mu0 = 4e-7*math.pi; e = 1.602176634e-19; keV = 1e3*e; amu = 1.66053907e-27
me_g = 9.1093837e-28; amu_g = 1.66053907e-24


def sv_dt(T):
    """Bosch & Hale 1992 D-T, T keV -> m^3/s."""
    BG, mrc2 = 34.3827, 1124656.0
    C = [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35000e-2, -1.06750e-4, 1.36600e-5]
    th = T/(1 - T*(C[1]+T*(C[3]+T*C[5]))/(1+T*(C[2]+T*(C[4]+T*C[6]))))
    xi = (BG**2/(4*th))**(1/3)
    return C[0]*th*math.sqrt(xi/(mrc2*T**3))*math.exp(-3*xi)*1e-6


def peaking(beta):
    """rigid rotor n = n_m sech^2(K u), u = 2r^2/r_s^2 - 1 uniform in area on [-1,1];
    choose K so <n>/n_m = beta; return <n^2>/<n>^2 (numerical quadrature)."""
    u = np.linspace(-1, 1, 20001)
    def avg(f): return np.trapezoid(f, u)/2
    lo, hi = 1e-3, 40.0
    for _ in range(100):
        K = 0.5*(lo+hi)
        if avg(1/np.cosh(K*u)**2) > beta: lo = K
        else: hi = K
    n = 1/np.cosh(K*u)**2
    return avg(n**2)/avg(n)**2


def tau_slough(E, x, rs, nm):          # Slough OSTI 1038663 eq. 3, SI
    return 3.2e-15*math.sqrt(E)*x**0.8*rs**2.1*nm**0.6


def shot(n1=1e22, Tt1=1.5, TiTe=5.0, x1=0.8, E1=5.0, r_w=0.6, CR=5.3, eps=0.25,
         f_tau=3.0, t_d=1e-2, B2max=15.0, f_alpha_ret=0.9, f_alpha_ion=0.15,
         eta_rec=0.98, eta_form=0.6, tau_LR=0.1, eta_th=0.45, eta_ch=0.95,
         f_aux=0.03, P_fixed=0.5e6, f_rep=1.0, Lc_fac=1.0, M=1.15, verbose=False):
    a = 3+eps
    Ti1, Te1 = Tt1*TiTe/(1+TiTe), Tt1/(1+TiTe)
    B1 = math.sqrt(2*mu0*n1*Tt1*keV)          # on-axis pressure = external field pressure
    CRe = min(CR, B2max/B1); B2 = CRe*B1
    rs1 = x1*r_w; ls1 = 2*E1*rs1; V1 = math.pi*rs1**2*ls1
    b = lambda x: 1-x*x/2
    N1 = b(x1)*n1*V1
    W1 = 1.5*N1*Tt1*keV
    # rise: flux and N conserved, adiabatic; x ~ B^(-1/a); V ~ (<b> B^2)^(-3/5)
    x2 = x1*CRe**(-1/a)
    s = (b(x2)*B2**2)/(b(x1)*B1**2)
    V2 = V1*s**(-0.6); W2 = W1*s**0.4
    Tfac = s**0.4
    Ti, Te = Ti1*Tfac, Te1*Tfac
    W_in = W2-W1
    rs2 = x2*r_w
    ls2 = V2/(math.pi*rs2**2)
    g = peaking(b(x2))
    pm = B2**2/(2*mu0)
    N = N1; V = V2
    # dwell at fixed B2 with x frozen at x2: V = W/(1.5 <b> pm)
    Efus = Ebr = Etr = Ech_lost = En = W_dwell_in = 0.0
    nsteps = 20000; dt = t_d/nsteps if t_d > 0 else 0.0
    Ti_pk, Te_pk, nm_pk = Ti, Te, N/V2/b(x2)
    for _ in range(nsteps if t_d > 0 else 0):
        W = 1.5*N*(Ti+Te)*keV
        V = W/(1.5*b(x2)*pm)
        nav = N/V; nm = nav/b(x2)
        tau = f_tau*tau_slough(ls2/(2*rs2), x2, rs2, nm)
        Pf = (nav/2)**2*sv_dt(Ti)*g*V*17.59e3*keV
        Pa = Pf*3.52/17.59
        ne_cc = nav*1e-6
        lnL = 24 - math.log(math.sqrt(ne_cc)/(Te*1e3))
        mi = 2.5*amu_g
        nu = 1.8e-19*math.sqrt(mi*me_g)*ne_cc*lnL/(mi*Te*1e3 + me_g*Ti*1e3)**1.5
        Pie = nu*1.5*nav*(Te-Ti)*keV*V*g
        Pbr = 5.35e-37*nav**2*math.sqrt(Te)*V*g
        Wi, We = 1.5*N*Ti*keV, 1.5*N*Te*keV
        Qi = Pie + f_alpha_ret*f_alpha_ion*Pa - (5/3)*Wi/tau
        Qe = -Pie - Pbr + f_alpha_ret*(1-f_alpha_ion)*Pa - (5/3)*We/tau
        dlnV = 0.6*(Qi+Qe)/W*dt
        W_dwell_in += max(-(2/3)*W*dlnV, 0.0)    # field work on a shrinking plasma
        Wi += Qi*dt - (2/3)*Wi*dlnV; We += Qe*dt - (2/3)*We*dlnV
        N *= math.exp(-dt/tau)
        Ti, Te = Wi/(1.5*N*keV), We/(1.5*N*keV)
        if Ti < 0.05 or Te < 0.05 or N < 0.02*N1:   # plasma gone (cooled/lost)
            Etr += max(Wi, 0) + max(We, 0); N = max(N, 1e-30); Ti = Te = 1e-3
            break
        Efus += Pf*dt; En += Pf*dt*14.07/17.59; Ebr += Pbr*dt
        Etr += (5/3)*(Wi+We)/tau*dt; Ech_lost += (1-f_alpha_ret)*Pa*dt
    W_end_pk = 1.5*N*(Ti+Te)*keV
    W_in += W_dwell_in
    # fall: B2 -> B1, flux has decayed with N (psi ~ N here); x ~ (psi B1/B)^(1/a)
    psi_r = N/N1
    x3 = min(x1*psi_r**(1/a), 0.95)
    s_out = (b(x3)*B1**2)/(b(x2)*B2**2)
    W_end = W_end_pk*s_out**0.4
    W_out = W_end_pk-W_end
    Vp = V2
    E_circ = pm*(math.pi*r_w**2*Lc_fac*ls1 - Vp)
    dwell_loss = E_circ*(1-math.exp(-2*t_d/tau_LR))
    eta1 = math.sqrt(eta_rec)
    draw_bank = W1/eta_form + (1-eta_rec)*E_circ + W_in/eta1 - eta1*W_out + dwell_loss
    E_heat = M*En + Ech_lost + Ebr + Etr + W_end
    gross = eta_th*E_heat
    recirc = draw_bank/eta_ch + f_aux*gross + P_fixed/f_rep
    E_heat_nf = E_heat - M*En - (Efus-En)
    Qnf = eta_th*E_heat_nf/(draw_bank/eta_ch + f_aux*eta_th*E_heat_nf + P_fixed/f_rep)
    out = dict(B1=B1, B2=B2, CR_eff=CRe, W1_MJ=W1/1e6, Ti_pk=Ti_pk, Te_pk=Te_pk, n_pk=nm_pk,
               x_s_pk=x2, r_s_pk=rs2, l_s_pk=ls2, g=g, E_fus_MJ=Efus/1e6, E_circ_MJ=E_circ/1e6,
               dwell_loss_MJ=dwell_loss/1e6, W_in_MJ=W_in/1e6, W_out_MJ=W_out/1e6,
               E_heat_MJ=E_heat/1e6, recirc_MJ=recirc/1e6, Q_eng=gross/recirc, Q_eng_nofus=Qnf,
               E_fus_over_E_circ=Efus/E_circ)
    return out


def show(tag, d, ref):
    print(f'\n{tag}')
    for k, v in d.items():
        r = ref.get(k)
        rs = '' if r is None else f'   track {r:.4g}'
        print(f'  {k:18s} {v:.4g}{rs}')


if __name__ == '__main__':
    ref_a = dict(B1=2.458, B2=13.03, W1_MJ=8.517, Ti_pk=4.755, Te_pk=1.575, n_pk=6.657e22,
                 x_s_pk=0.479, r_s_pk=0.287, l_s_pk=1.545, E_fus_MJ=15.97, E_circ_MJ=339.4,
                 dwell_loss_MJ=61.5, W_in_MJ=38.2, W_out_MJ=15.5, E_heat_MJ=49.1,
                 recirc_MJ=112.5, Q_eng=0.1965, Q_eng_nofus=0.1252)
    show('(a) fusion-best optimistic_measured D-T machine: n1 1e22, r_w 0.6, CR 5.3, dwell 10 ms',
         shot(), ref_a)
    ref_b = dict(B2=13.03, W1_MJ=0.3154, Ti_pk=4.755, E_fus_MJ=0.150, E_circ_MJ=12.57,
                 dwell_loss_MJ=0.732, E_heat_MJ=2.29, recirc_MJ=4.04, Q_eng=0.255, Q_eng_nofus=0.2365)
    show('(b) best-Q_eng optimistic_measured D-T machine: n1 1e22, r_w 0.2, CR 5.3, dwell 3 ms',
         shot(r_w=0.2, t_d=3e-3), ref_b)
    print('\n(c) brackets on (a): alpha retention / ion share, f_tau, dwell')
    for kw in [dict(f_alpha_ret=1.0, f_alpha_ion=0.5), dict(f_alpha_ret=0.0),
               dict(f_tau=10.0), dict(f_tau=30.0), dict(t_d=3e-3), dict(t_d=3e-2),
               dict(eta_rec=0.995, tau_LR=0.3)]:
        d = shot(**kw)
        print(f'  {str(kw):45s} E_fus {d["E_fus_MJ"]:7.2f} MJ  E_fus/E_circ {d["E_fus_over_E_circ"]:.3f}'
              f'  Q_eng {d["Q_eng"]:.3f}  (fusion-off {d["Q_eng_nofus"]:.3f})')
    print('\n(d) 15 T cap and n1 above the scan ceiling (r_w 0.6, CR <= 5.3, dwell 10 ms, f_tau 3)')
    for n1 in (1e22, 3e22, 1e23):
        for cap in (15.0, 25.0):
            for rw in (0.6, 1.0):
                d = shot(n1=n1, B2max=cap, r_w=rw)
                print(f'  n1 {n1:.0e} cap {cap:4.0f} T r_w {rw}: CR_eff {d["CR_eff"]:.2f} Ti_pk {d["Ti_pk"]:5.2f}'
                      f' E_fus/E_circ {d["E_fus_over_E_circ"]:.3f} Q_eng {d["Q_eng"]:.3f}')


if __name__ == '__main__':
    print('\n(e) helion_claims_X D-T best machine (track: CR_eff 4.32, Ti 8.89, E_fus 142 MJ, E_circ 440 MJ, Q_eng 0.601)')
    d = shot(Tt1=3.0, TiTe=10.0, CR=10.0)
    print('  ' + '  '.join(f'{k} {d[k]:.3g}' for k in ('CR_eff', 'Ti_pk', 'E_fus_MJ', 'E_circ_MJ', 'Q_eng', 'Q_eng_nofus')))
    print('\n(f) tornado threshold point Tt1 5, TiTe 5, f_tau 10, n1 1e22, r_w 0.6, CR 5.3 (track best-dwell: 1.46; cap 10 T 0.45; 25 T 12.2)')
    for dwells, lab in (((1e-3, 3e-3, 1e-2), 'dwell <= 10 ms (track set)'), ((3e-2,), 'dwell 30 ms (beyond track set)')):
        print('  ' + lab)
        for cap in (10.0, 15.0, 25.0):
            best = max((shot(Tt1=5.0, f_tau=10.0, B2max=cap, t_d=td) for td in dwells),
                       key=lambda d: d['Q_eng'])
            print(f'    cap {cap:4.0f} T: ' + '  '.join(f'{k} {best[k]:.3g}' for k in
                  ('CR_eff', 'Ti_pk', 'E_fus_MJ', 'E_circ_MJ', 'E_fus_over_E_circ', 'Q_eng')))


if __name__ == '__main__':
    print('\n(g) own requirement map, D-T, optimistic engineering, CR 5.3, 15 T cap, best over r_w {0.4,0.6} and dwell')
    print('    (track map uses n1 5e21; values in README 4.3 shown in brackets)')
    trk = {(2, 3): 0.24, (2, 10): 0.22, (3, 3): 0.45, (3, 10): 0.55, (3, 30): 0.58, (5, 3): 0.91, (5, 10): 1.35, (5, 30): 1.56,
           (2, 30): 0.21, (8, 3): 1.14, (8, 10): 1.76, (8, 30): 2.10}
    for n1 in (5e21, 1e22):
        for Tt in (2, 3, 5, 8):
            row = []
            for ft in (3, 10, 30):
                q = max(shot(n1=n1, Tt1=Tt, f_tau=ft, r_w=rw, t_d=td)['Q_eng']
                        for rw in (0.4, 0.6) for td in (1e-3, 3e-3, 1e-2))
                row.append(f'{q:5.2f}' + (f' [{trk[(Tt, ft)]:.2f}]' if n1 == 5e21 and (Tt, ft) in trk else ''))
            print(f'  n1 {n1:.0e} Tt1 {Tt}: f_tau 3/10/30 -> ' + '  '.join(row))

if __name__ == '__main__':
    print('\n(h) tornado base exactly as track (t_d 1 ms fixed, Tt1 5, f_tau 10, n1 1e22, r_w 0.6) and the f_tau / cap swings')
    for kw, ref in ((dict(), 1.46), (dict(f_tau=3.0), 1.13), (dict(f_tau=30.0), 1.59),
                    (dict(B2max=10.0), 0.45), (dict(B2max=25.0), 12.2)):
        d = shot(Tt1=5.0, f_tau=10.0, t_d=1e-3, **kw) if 'f_tau' not in kw else shot(Tt1=5.0, t_d=1e-3, **kw)
        print(f'  {kw or "base"}: Q_eng {d["Q_eng"]:.3g} (track {ref})  Ti_pk {d["Ti_pk"]:.3g}  E_fus {d["E_fus_MJ"]:.4g} MJ  E_circ {d["E_circ_MJ"]:.4g} MJ')
