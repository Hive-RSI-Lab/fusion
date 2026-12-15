"""0-D pulsed FRC shot: merged FRC (state 1) -> magnetic compression (rise),
dwell at peak field, decompression (fall), with an energy ledger for an
inductive recovery circuit.

State: N (ions), W_i, W_e, psi. Geometry from radial pressure balance and
flux conservation:
  x_s = x_s1 [ (psi/psi1)(B1/B) ]^{1/(3+eps)}         (Spencer flux law)
  <beta> = 1 - x_s^2/2,  V = (W_i+W_e) / (1.5 <beta> B^2/2mu0)
  d lnV = (3/5)(Q/W - 2 dlnB - dln<beta>)               (adiabatic + heating)
  dW_s = -(2/3) W_s dlnV + Q_s
Confinement: tau_N (Slough eq. 3) x f_tau; tau_E = tau_psi = tau_N.

Round-2 review fixes:
- ls_cap: the plasma length cannot exceed ls_cap x L_c (the compression coil
  length). Heating that would push l_s past the coil end leaves through the
  ends (energy and particles, counted in E_trans) instead of doing work on the
  coil field. Without this cap, alpha heating during a 10 ms dwell made l_s
  grow to 2.5x the coil length at 25 T.
- eta_dc: the p dV work done by the part of the plasma energy that came from
  retained charged-product heating (direct conversion, E_dc) is returned to
  the bank at eta_dc instead of the ring-back one-way efficiency
  sqrt(eta_rec). That part is tracked as a passive energy W_a: it gains the
  retained charged power, does p dV work like the rest, and shares every loss
  in proportion W_a/W. None means eta_dc = sqrt(eta_rec) (the round-1 model).
"""
from dataclasses import dataclass, field, asdict, replace
import numpy as np
from scipy.integrate import solve_ivp
from .constants import mu0, e, keV, amu, ION
from .reactivity import sv, PRODUCTS, MeV
from . import physics as ph

eps0 = 8.8541878128e-12
_BG = np.linspace(0.40, 0.999, 300)
_GG = np.array([ph.rigid_rotor_g(b) for b in _BG])
REACTIONS = ['DT', 'DHe3', 'DDn', 'DDp']
CONV = 5.0/3.0   # energy lost per unit thermal energy of lost particles


def g_peak(beta):
    return float(np.interp(beta, _BG, _GG))


@dataclass
class Machine:
    fuel: str = 'DT'          # DT | DHe3 | catDD | DD
    n1: float = 5e21          # post-merge peak ion density m^-3 [assumption 1e21-1e22]
    Tt1: float = 1.0          # post-merge Ti+Te keV
    TiTe: float = 4.5         # Ti/Te (C-2: Tt ~ 5.5 Te)
    x_s1: float = 0.8         # post-merge x_s (IPA, Slough report)
    E1: float = 5.0           # post-merge elongation l_s/2r_s
    r_w: float = 0.4          # burn-chamber wall/coil radius m
    eps: float = 0.25         # Spencer flux-profile index
    CR: float = 5.3           # B2/B1
    B2max: float = 15.0       # T, coil/stress limit (assumption)
    t_r: float = 20e-6        # rise time s
    t_d: float = 1e-3         # dwell s
    f_tau: float = 1.0        # multiplier on Slough tau_N
    rho_mult: float = 1.0     # orbit-loss multiplier
    Lc_fac: float = 1.2       # coil length / l_s1
    eta_rec: float = 0.95     # round-trip recovery of circulating field energy
    eta_form: float = 0.3     # bank -> thermal energy of merged FRC
    tau_LR: float = 20e-3     # L/R of the compression circuit during dwell
    eta_th: float = 0.40
    eta_ch: float = 0.90      # wall-plug -> bank charge efficiency
    f_aux: float = 0.05       # aux load fraction of gross
    P_fixed: float = 2e6      # W, fixed plant load
    f_rep: float = 1.0        # Hz
    M_blanket: float = 1.15   # neutron energy multiplication (DT only)
    comp: dict = field(default=None)   # composition override (fractions of ions)
    ls_cap: float = 1.0       # max l_s / L_c (None: no cap, the round-1 model)
    eta_dc: float = None      # bank return of heating-driven expansion work (None: sqrt(eta_rec))


def composition(fuel, Ti_keV=10.0):
    if fuel == 'DT':
        return {'D': 0.5, 'T': 0.5}
    if fuel == 'DHe3':
        return {'D': 0.5, 'He3': 0.5}
    if fuel == 'DD':
        return {'D': 1.0}
    if fuel == 'catDD':
        # equilibrium of T and He3 burned at the rate they are made
        fT = sv('DDp', Ti_keV)/(2*sv('DT', Ti_keV))
        fH = sv('DDn', Ti_keV)/(2*sv('DHe3', Ti_keV))
        s = 1 + fT + fH
        return {'D': 1/s, 'T': fT/s, 'He3': fH/s}
    raise ValueError(fuel)


def wave(t, m, B1, B2):
    tr, td = m.t_r, m.t_d
    if t < tr:
        s = 0.5*(1-np.cos(np.pi*t/tr)); ds = 0.5*np.pi/tr*np.sin(np.pi*t/tr)
    elif t < tr+td:
        s, ds = 1.0, 0.0
    else:
        u = min(t-tr-td, tr)
        s = 0.5*(1+np.cos(np.pi*u/tr)); ds = -0.5*np.pi/tr*np.sin(np.pi*u/tr)
    B = B1+(B2-B1)*s
    return B, (B2-B1)*ds/B


def _rates(Ti, comp, nav, g, V):
    out = {}
    for r in REACTIONS:
        (a, b), En, ch = PRODUCTS[r]
        if comp.get(a, 0) == 0 or comp.get(b, 0) == 0:
            continue
        na, nb = comp[a]*nav, comp[b]*nav
        dd = 2.0 if a == b else 1.0
        out[r] = na*nb*sv(r, Ti)/dd*g*V
    return out


def simulate(m: Machine, history=False):
    comp = m.comp or composition(m.fuel)
    Zbar = sum(f*ION[s][1] for s, f in comp.items())
    Zeff = sum(f*ION[s][1]**2 for s, f in comp.items())/Zbar
    Abar = sum(f*ION[s][0] for s, f in comp.items())
    Ti1 = m.Tt1*m.TiTe/(1+m.TiTe); Te1 = m.Tt1/(1+m.TiTe)
    pm1 = m.n1*keV*(Ti1+Zbar*Te1)
    B1 = np.sqrt(2*mu0*pm1)
    CR_eff = min(m.CR, m.B2max/B1)
    B2 = CR_eff*B1
    x1 = m.x_s1; b1 = ph.beta_avg(x1)
    rs1 = x1*m.r_w; ls1 = 2*m.E1*rs1
    V1 = np.pi*rs1**2*ls1
    N1 = b1*m.n1*V1
    W1 = 1.5*b1*pm1*V1
    tauN1 = m.f_tau*ph.tau_N_slough(m.E1, x1, rs1, m.n1)
    a = 3+m.eps
    Lcap = m.ls_cap*m.Lc_fac*ls1 if m.ls_cap else np.inf

    def state(t, y):
        lnN, wi, we, lnpsi = y[:4]
        B, dlnB = wave(t, m, B1, B2)
        xr = x1*(np.exp(lnpsi)*B1/B)**(1/a)
        clipped = xr > 0.95
        x = min(xr, 0.95)
        beta = ph.beta_avg(x)
        wi = max(wi, 1e-12); we = max(we, 1e-12)
        W = (wi+we)*W1
        V = W/(1.5*beta*B**2/(2*mu0))
        N = np.exp(lnN)
        nav = N/V; nm = nav/beta; ne = Zbar*nav
        Ti = wi*W1/(1.5*N*keV); Te = max(we*W1/(1.5*Zbar*N*keV), 1e-3)
        rs = x*m.r_w; ls = V/(np.pi*rs**2); E = ls/(2*rs)
        tau = m.f_tau*ph.tau_N_slough(E, x, rs, nm)
        return dict(B=B, dlnB=dlnB, x=x, clipped=clipped, beta=beta, W=W, V=V,
                    N=N, nav=nav, nm=nm, ne=ne, Ti=Ti, Te=Te, rs=rs, ls=ls,
                    E=E, tau=tau, wi=wi, we=we)

    def rhs(t, y):
        s = state(t, y)
        g = g_peak(s['beta'])
        nions = {k: f*s['nav'] for k, f in comp.items()}
        rates = _rates(s['Ti'], comp, s['nav'], g, s['V'])
        Qi = Qe = Pn = Pret = Plost = 0.0
        yields = []
        for r in REACTIONS:
            R = rates.get(r, 0.0)
            yields.append(R)
            if R == 0.0:
                continue
            _, En, ch = PRODUCTS[r]
            Pn += R*En*MeV
            for (Ep, A, Z) in ch:
                rho = ph.larmor(Ep, A, Z, s['B'])
                forb = np.clip(1-m.rho_mult*rho/s['rs'], 0, 1)
                ts = ph.tau_slow(A, Z, s['ne'], s['Te'])
                fret = forb*s['tau']/(s['tau']+ts)
                P = R*Ep*MeV
                Ec = ph.E_crit_keV(A, s['Te'], s['ne'], nions)
                fi = ph.stix_fi(Ep*1e3/Ec)
                Qi += P*fret*fi; Qe += P*fret*(1-fi)
                Pret += P*fret; Plost += P*(1-fret)
        Pie = ph.P_ie(s['ne'], nions, s['Ti'], s['Te'])*s['V']*g
        Pbr = ph.P_brem(s['ne'], s['Te'], Zeff)*s['V']*g
        tau = s['tau']
        Wi, We = s['wi']*W1, s['we']*W1
        # particle loss carries the enthalpy 5/2 T per particle (convective);
        # at fixed B this keeps T constant while N and psi decay, as Slough's
        # report states ("density and temperature are maintained")
        Ptr = CONV*(Wi+We)/tau
        Qi += Pie - CONV*Wi/tau
        Qe += -Pie - Pbr - CONV*We/tau
        Q = Qi+Qe
        dlnpsi = -1/tau
        dlnx = 0.0 if s['clipped'] else (dlnpsi - s['dlnB'])/a
        dlnbeta = -(s['x']**2/s['beta'])*dlnx
        dlnV = 0.6*(Q/s['W'] - 2*s['dlnB'] - dlnbeta)
        dlnN = -1/tau
        # axial cap: once l_s nears the coil length, outward growth is
        # suppressed (smooth ramp over the last 3 %); the energy that would
        # have pushed the plasma out leaves through the ends with its particles
        fcap = float(np.clip((s['ls']/Lcap - 0.97)/0.03, 0.0, 1.0)) if dlnV > 0 else 0.0
        if fcap > 0:
            Pend = (5/3)*s['W']*fcap*dlnV
            dlnV *= (1-fcap)
            Qi -= Pend*Wi/s['W']; Qe -= Pend*We/s['W']
            Ptr += Pend
            dlnN -= Pend/(CONV*s['W'])
        Pw = (2/3)*s['W']*dlnV
        # charged-product-origin energy W_a (passive tracer of the same gas)
        Wa = min(max(y[16], 0.0)*W1, s['W'])
        Ploss = Pbr + Ptr
        Pdc = (2/3)*Wa*dlnV                 # its p dV work (signed)
        dwa = (Pret - Wa/s['W']*Ploss - Pdc)/W1
        dwi = (-(2/3)*Wi*dlnV + Qi)/W1
        dwe = (-(2/3)*We*dlnV + Qe)/W1
        return [dlnN, dwi, dwe, dlnpsi,
                Pn/W1, Plost/W1, Pbr/W1, Ptr/W1,
                max(-Pw, 0)/W1, max(Pw, 0)/W1, Pret/W1, Pdc/W1] + yields + [dwa]

    y0 = [np.log(N1), Ti1/(Ti1+Zbar*Te1), Zbar*Te1/(Ti1+Zbar*Te1), 0.0] + [0.0]*8 + [0.0]*4 + [0.0]
    segs = [(0, m.t_r), (m.t_r, m.t_r+m.t_d), (m.t_r+m.t_d, 2*m.t_r+m.t_d)]
    y = np.array(y0, float); peak = None; hist = []; lost = False
    t_end = 0.0

    def gone(t, y):
        return min(y[0]-np.log(0.02*N1), y[1]+y[2]-0.01)
    gone.terminal = True; gone.direction = -1
    for k, (ta, tb) in enumerate(segs):
        if tb <= ta:
            if k == 0:
                peak = state(ta, y)
            continue
        sol = solve_ivp(rhs, (ta, tb), y, method='LSODA', rtol=1e-6,
                        atol=1e-10, max_step=(tb-ta)/20, events=gone)
        if sol.status == -1:
            raise RuntimeError(sol.message)
        if history:
            for i in range(sol.t.size):
                s = state(sol.t[i], sol.y[:, i])
                hist.append(dict(t=sol.t[i], B=s['B'], Ti=s['Ti'], Te=s['Te'],
                                 nm=s['nm'], rs=s['rs'], ls=s['ls'], x_s=s['x'],
                                 tauN=s['tau'], W=s['W']))
        y = sol.y[:, -1]
        t_end = sol.t[-1]
        if k == 0:
            peak = state(tb, y)
        if sol.status == 1:      # plasma lost (N < 2% N1 or W < 1% W1)
            lost = True
            if peak is None:
                peak = state(t_end, y)
            break
    end = state(t_end, y)
    acc = y[4:12]*W1
    En_, Echl, Ebr, Etr, Win, Wout, Eret, Edc = acc
    Y = dict(zip(REACTIONS, y[12:16]))
    Efus = sum(Y[r]*(PRODUCTS[r][1]+sum(p[0] for p in PRODUCTS[r][2]))*MeV
               for r in REACTIONS)
    closure = (end['W'] + Etr + Ebr) - (W1 + Win - Wout + Eret)
    mi = Abar*amu
    Z2 = sum(f*ION[s][1]**2 for s, f in comp.items())
    wpi = np.sqrt(peak['nm']*Z2*e**2/(eps0*mi))
    di = 2.998e8/wpi
    vA1 = B1/np.sqrt(mu0*m.n1*mi)
    res = dict(B1=B1, B2=B2, CR_eff=CR_eff, W1=W1, N1=N1, V1=V1, rs1=rs1, ls1=ls1,
               Ti1=Ti1, Te1=Te1, tauN1=tauN1, tA1=m.r_w/vA1,
               peak={k: float(v) for k, v in peak.items() if k not in ('clipped',)},
               end_W=end['W'], E_n=En_, E_ch_lost=Echl, E_brem=Ebr,
               E_trans=Etr, W_in=Win, W_out=Wout, E_ch_ret=Eret, E_dc=Edc, E_fus=Efus,
               yields={k: float(v) for k, v in Y.items()}, closure=closure,
               s_star_peak=peak['rs']/di, Zeff=Zeff, comp=comp,
               plasma_lost=lost, t_end=t_end)
    if history:
        res['history'] = hist
    return res


def ledger(res, m: Machine):
    """Per-shot energy ledger and Q_eng."""
    Lc = m.Lc_fac*res['ls1']
    Vp = res['peak']['V']
    E_circ = res['B2']**2/(2*mu0)*max(np.pi*m.r_w**2*Lc - Vp, 0.0)
    dwell_loss = E_circ*(1-np.exp(-2*m.t_d/m.tau_LR))
    eta1 = np.sqrt(m.eta_rec)
    eta_dc = eta1 if m.eta_dc is None else m.eta_dc
    E_form = res['W1']/m.eta_form
    # adiabatic return at eta1; heating-driven (direct-conversion) part at eta_dc;
    # the unconverted remainder is not recovered (like coil Ohmic loss)
    E_dc = max(res['E_dc'], 0.0)
    W_ret = eta1*(res['W_out'] - E_dc) + eta_dc*E_dc
    dE_bank = -(E_form + (1-m.eta_rec)*E_circ + res['W_in']/eta1
                - W_ret + dwell_loss)
    M = m.M_blanket if m.fuel == 'DT' else 1.0
    E_heat = M*res['E_n'] + res['E_ch_lost'] + res['E_brem'] + res['E_trans'] + res['end_W']
    gross = m.eta_th*E_heat
    if dE_bank >= 0:
        gross += m.eta_ch*dE_bank; draw = 0.0
    else:
        draw = -dE_bank/m.eta_ch
    recirc = draw + m.f_aux*m.eta_th*E_heat + m.P_fixed/m.f_rep
    Q_eng = gross/recirc
    # diagnostic: the same ledger with fusion energy removed from the heat
    # (Q_eng never reaches 0 because formation/transport losses are recovered
    # as heat at eta_th; this floor is not fusion)
    E_heat_nf = max(E_heat - (M*res['E_n'] + (res['E_fus'] - res['E_n'])), 0.0)
    Q_eng_nofus = m.eta_th*E_heat_nf/(draw + m.f_aux*m.eta_th*E_heat_nf
                                      + m.P_fixed/m.f_rep) if dE_bank < 0 else np.nan
    return dict(Q_eng=Q_eng, Q_eng_nofus=Q_eng_nofus, E_circ=E_circ, W_ret=W_ret, E_form=E_form, dwell_loss=dwell_loss,
                dE_bank=dE_bank, E_heat=E_heat, gross=gross, recirc=recirc,
                P_net=m.f_rep*(gross-recirc), Q_fus_circ=res['E_fus']/E_circ,
                Q_plasma=res['E_fus']/(res['W1']+res['W_in']))


def run(m: Machine, history=False):
    if m.fuel == 'catDD' and m.comp is None:
        r0 = simulate(replace(m, comp=composition('catDD', 10.0)))
        # equilibrium T/He3 fractions are only meaningful at burn temperature;
        # evaluate at max(Ti_peak, 30 keV), which favours the concept
        Tb = max(r0['peak']['Ti'], 30.0)
        m = replace(m, comp=composition('catDD', Tb))
    r = simulate(m, history)
    r.update(ledger(r, m))
    return r


def best_dwell(m: Machine, dwells=(0.0, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2)):
    best = None
    for td in dwells:
        r = run(replace(m, t_d=td))
        r['t_d'] = td
        if best is None or r['Q_eng'] > best['Q_eng']:
            best = r
    return best
