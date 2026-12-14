# Critic: Concept B. Reuse proposer ledger (exec), then add (1) exhaust-state pumping floor on rho2,
# (2) Te>Ti fusion penalty during exhaust, (3) equilibration-time check, (4) ISS04 check.
import numpy as np, io, contextlib, os
os.chdir(os.path.expandvars('$TMPDIR/a8917-nov-astra/calc'))
src=open('c2_stell.py').read().split('Pf0,Ph0,Q0,W0=ledger(0)')[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
def cycle2(rho1,rho2,kE,t1,t2,gPf=1.0,Psw=5e6,Pec_extra=0.0,dt=2e-3,ncyc=40):
    f=0.0; Ef=0;Eh=0;Ee=0;tt=0
    for c in range(ncyc):
        for (rho,k,tp,g,pe) in ((rho1,1.0,t1,1.0,0.0),(rho2,kE,t2,gPf,Pec_extra)):
            for _ in range(int(round(tp/dt))):
                ne,nDT,Pf,W,Pbr=state(f); Pf*=g
                tau=tau_tr*k; tauE=W/(W/tau+Pbr+Psyn+Pimp)
                S=0.25*nDT**2*sv*g
                f+= dt*(S/ne - f/(rho*tauE))
                Ph=max(W/tau+Pbr+Psyn+Pimp-0.2*fa*Pf,0)+pe
                if c>=ncyc//2: Ef+=Pf*dt; Eh+=Ph*dt; tt+=dt
    Pf=Ef/tt; Ph=Eh/tt
    rec=Ph/eta_h+other+Psw; gross=0.42*(Pf+Ph)
    return gross/rec, f
print("repro static rho=10:",round(ledger(f_steady(10))[2],2)," breathing 10->1 kE=.7:",round(cycle2(10,1,0.7,4,1)[0],2))
# Static electron-root alternative (JPP 2025 says e-root designable at Te=Ti): static rho = rho_static_eroot
print("\nStatic design with exhaust-state rho everywhere (no breathing, no switching power):")
for r in (2,3,5): print(f"  static rho={r}: Qeng={ledger(f_steady(r))[2]:.2f}")
print("\nBreathing with pumping floor on rho2 and Te>Ti penalty during exhaust (kE=0.7, 4s/1s):")
gTe=float(sigv(10.0,'DT'))/sv   # Ti 15->10 keV at fixed n if Te=2Ti at fixed pressure-ish
print(f"  Pf multiplier during exhaust if Ti 15->10 keV: {gTe:.2f}")
for rs in (5,10,15):
    row=[]
    for rho2 in (1,3,5):
        for g in (1.0,gTe):
            row.append(f"rho2={rho2},g={g:.2f}:{cycle2(rs,rho2,0.7,4,1,gPf=g)[0]:.2f}")
    print(f"  static rho={rs} (Q {ledger(f_steady(rs))[2]:.2f}) | "+"  ".join(row))
# equilibration time (NRL formulary temperature-relaxation rate), n in cm^-3, T eV, masses g
me=9.109e-28; mD=2.5*1.6605e-24
for ne in (1.0e20,1.49e20):
  for Te,Ti in ((15,15),(20,10)):
    nu=1.8e-19*np.sqrt(me*mD)*ne*1e-6*17/(me*Ti*1e3+mD*Te*1e3)**1.5
    print(f"n={ne:.2e} Te={Te} Ti={Ti}: tau_eq(e->i)={1/nu:.2f} s ; (Te-Ti)/Ti ~ 1/(nu*tauEi) at tauEi=1s: {1/nu:.2f}")
# ISS04 (Yamada et al NF 45 1684 2005; DOI attempted, 429): tau=0.134 a^2.28 R^0.64 P^-0.61 n19^0.54 B^0.84 iota^0.41
for A in (6,8,10,12):
    a=(80/(2*np.pi**2*A))**(1/3); R=A*a
    P=1.5*7.2e5*80/1e6  # W/tau at tau=1 -> 86 MW loss power
    t=0.134*a**2.28*R**0.64*P**-0.61*14.9**0.54*6**0.84*1.0**0.41
    print(f"A={A}: a={a:.2f} R={R:.2f} P={P:.0f}MW tau_ISS04={t:.2f}s -> f_ren needed for 1 s: {1/t:.2f}")
