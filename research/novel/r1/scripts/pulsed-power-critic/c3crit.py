"""Critic: C3 diode recapture on AMPS-class IMG driver."""
import numpy as np
Es=80.; Epulse=72.; Etgt=8.3; eta_ch=0.9; eta_th=0.4; M=1.15; aux=0.05
def q(Y,Erec):
    heat=M*0.8*Y+0.2*Y+Etgt; g=eta_th*heat
    return (g+Erec)/(Es/eta_ch+aux*g)
# realistic pools [N]: feed field 0.5*2.49nH*(60MA)^2 [X AMPS fig17 inputs]; + liner-region field (proposer 5.6 MJ)
Lf=2.49e-9; I=60e6
Efeed=0.5*Lf*I**2/1e6
print(f"feed field at 60 MA in 2.49 nH: {Efeed:.2f} MJ")
pools={'feed only':Efeed,'feed+liner region':Efeed+5.6,'proposer f=0.3':0.3*(Epulse-Etgt),'proposer f=0.5':0.5*(Epulse-Etgt)}
for k,p in pools.items(): print(f"pool {k}: {p:.1f} MJ  (f_pool={p/(Epulse-Etgt):.2f})")
for Y in (109,380,816):
    row=[f"{q(Y,0):.2f}"]
    for k,p in pools.items():
        for er in (0.6,0.85):
            row.append(f"{q(Y,er*p):.2f}")
    print(Y,row)
def ybe(Erec):
    lo,hi=10,2000
    for _ in range(60):
        m=0.5*(lo+hi)
        if q(m,Erec)>1: hi=m
        else: lo=m
    return hi
for k,p in pools.items():
    print(f"Yield for Q_eng=1, pool {k}: eta 0.6 -> {ybe(0.6*p):.0f} MJ, 0.85 -> {ybe(0.85*p):.0f} MJ (none {ybe(0):.0f})")
# diode silicon: total V*I to be blocked/conducted, per brick or per module, same total
bricks=156*32*10
Ib=I/156/10; Vb=200e3
for vd,idie in ((3.3e3,1e3),(1.7e3,0.5e3)):
    ns=np.ceil(Vb/(0.66*vd)); npar=np.ceil(Ib/idie)
    nd=ns*npar*bricks
    print(f"die {vd/1e3} kV/{idie/1e3} kA surge: per brick {ns:.0f}s x {npar:.0f}p = {ns*npar:.0f}; total {nd:.2e}; at $5-20/die: ${nd*5/1e9:.2f}-{nd*20/1e9:.2f} B (AMPS DS ~$0.5 B [M])")
val=0.05/3.6e6*0.7*0.5*(Epulse-Etgt)*1e6
for f in (0.1,1):
    print(f"recapture value (proposer pool) ${val:.2f}/shot -> ${val*f*3.156e7/1e6:.1f} M/yr at {f} Hz; realistic pool (feed+liner, eta .85): ${0.05/3.6e6*0.85*(Efeed+5.6)*1e6*f*3.156e7/1e6:.2f} M/yr")
print(f"per brick current {Ib/1e3:.0f} kA, bricks {bricks}")
