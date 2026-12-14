"""Concept 3: diode-steered recapture LTD for high-yield pulser MIF (AMPS-like numbers). 0-D."""
import numpy as np
Es=80.; Epulse=72.; Estack=44.; Etgt=8.3        # MJ, Pacific Fusion DS (arXiv 2504.10680)
eta_ch=0.90; eta_th=0.40; M=1.15; aux=0.05
def qeng(Y,f_pool,eta_r,f_fc=0.0):
    pool=f_pool*(Epulse-Etgt)           # field energy left in lines/feeds at burn time (new assumption)
    Erec=eta_r*pool
    Efc=f_fc*0.2*Y                      # alpha->liner blast->flux compression (new, optimistic knob)
    heat=M*0.8*Y+0.2*Y*(1-f_fc)+Etgt
    gross=eta_th*heat+Erec+Efc
    recirc=Es/eta_ch+aux*eta_th*heat
    return gross/recirc
print("Y[MJ]  f_pool eta_r  Q_eng   (f_fc=0)  | Q_eng with f_fc=0.05")
for Y,lab in [(109,'Be liner'),(380,'Al liner'),(816,'65 MA')]:
    for fp,er in [(0,0),(0.3,0.6),(0.5,0.7),(0.6,0.85)]:
        print(f"{Y:4d} {lab:9s} {fp:.1f} {er:.2f}  {qeng(Y,fp,er):.2f}   | {qeng(Y,fp,er,0.05):.2f}")
# yield needed for Q_eng=1
for fp,er in [(0,0),(0.3,0.6),(0.5,0.7)]:
    lo,hi=1,1000
    for _ in range(100):
        m=0.5*(lo+hi); lo,hi=(m,hi) if qeng(m,fp,er)<1 else (lo,m)
    print(f"Q_eng=1 needs Y={m:.0f} MJ at f_pool={fp}, eta_r={er}")
print("\nPer-shot economics (0.1 Hz) at $0.05/kWh net electricity:")
for Y in (109,380,816):
    for fp,er in [(0,0),(0.5,0.7)]:
        q=qeng(Y,fp,er); recirc=Es/eta_ch
        net=(q-1)*recirc   # MJe per shot
        print(f"Y={Y} rec=({fp},{er}): Q_eng={q:.2f}, net {net:.0f} MJe/shot = ${max(net,0)/3.6*0.05:.2f}/shot; MWe at 0.1 Hz {net*0.1:.1f}")
print("Olson RTL estimate $0.70/shot (Sandia AMG) for comparison")
print("\nVacuum-feed inductance implied if 36 MJ were all magnetic at 60 MA: L = 2E/I^2 =", f"{2*36e6/60e6**2*1e9:.0f} nH")
print("\nFlux-compression knob: liner region field energy at stagnation, r0=1mm->b=2cm, h=6mm, I=56MA:")
L=2e-7*0.006*np.log(20); print(f"  L={L*1e9:.1f} nH, E={0.5*L*56e6**2/1e6:.1f} MJ; B at 1 mm={2e-7*56e6/1e-3:.0f} T")
