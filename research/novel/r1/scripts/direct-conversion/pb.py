import numpy as np
def brentq(f,a,b):
    import math
    for _ in range(200):
        m=math.sqrt(a*b)
        if f(a)*f(m)<=0: b=m
        else: a=m
    return math.sqrt(a*b)
# Generic: driver power P_d (elec) -> plasma P_in = eta_d P_d. P_fus = Q P_in.
# Exhaust: (P_in + f_ch_ret*f_c*Q*P_in) leaves as charged/kinetic -> fraction g to DEC (eta_dc), rest thermal (eta_th)
def qeng(Q, eta_d, eta_dc, g, f_c, eta_th=0.40, f_aux=0.05):
    Pin=1.0; Pf=Q*Pin
    charged = Pin + f_c*Pf        # all non-neutron power leaves plasma
    neut = (1-f_c)*Pf*1.1         # blanket multiplication 1.1
    Pe = eta_dc*g*charged + eta_th*((1-g)*charged + (1-eta_dc)*g*charged*0.8 + neut)
    Pd = Pin/eta_d
    return Pe/(Pd*(1+f_aux))
def qcrit(**k): return brentq(lambda Q: qeng(Q,**k)-1, 1e-3, 1e4)
print("== C1 mirror D-T (f_c=0.2) ==")
for name,ed,edc,g in [("thermal-only, gas NBI",0.35,0.0,0.0),("Realta-like DEC 0.6, gas NBI",0.35,0.6,0.8),
                      ("photoneutr NBI 0.6 + DEC 0.65",0.60,0.65,0.8),("DC-coupled NBI 0.65 + DEC 0.70",0.65,0.70,0.85)]:
    print(f"{name:34s} Q_p for Q_eng=1: {qcrit(eta_d=ed,eta_dc=edc,g=g,f_c=0.2):6.2f}  Q_eng@Q=1: {qeng(1,ed,edc,g,0.2):.2f} @Q=3: {qeng(3,ed,edc,g,0.2):.2f}")
print("== C3 pulsed inductive (Z-pinch) ==")
# Bennett: thermal/magnetic energy per length = 3/(4 ln(b/a))
for ba in [3,5,10]:
    print(f" b/a={ba}: W_th/W_B = {3/(4*np.log(ba)):.2f}")
# pulse: bank E0 -> magnetic+plasma (eta_d=0.9 transfer); fraction r of field energy recoverable at eta_r
def qeng_pinch(Q, r, eta_r, eta_d=0.9, eta_th=0.4, ba=5, f_c=0.2):
    WB_frac = 1/(1+3/(4*np.log(ba)))   # fraction of delivered energy in field
    Wth = 1-WB_frac
    Wd=eta_d
    rec = eta_r*r*WB_frac*Wd + eta_r*0.3*f_c*Q*Wth*Wd    # 30% of alpha energy as expansion work
    heat = eta_th*((1-r)*WB_frac*Wd + Wth*Wd + Q*Wth*Wd*(1-0.3*f_c))
    return (rec+heat)/1.0
for r,er in [(0,0),(0.8,0.9),(0.95,0.95)]:
    qc=brentq(lambda Q: qeng_pinch(Q,r,er)-1,1e-3,1e5)
    print(f" recover r={r} eta_r={er}: Q_sci (on plasma thermal) for Q_eng=1: {qc:.1f}")
print("== C2 AFC (MCTrans++ reactor point: P_in 20 MW, Q_sci 7, D-T) ==")
Pin=20.; Pf=7*Pin; Pa=0.2*Pf
for eta_ch in [0,0.25,0.5,0.75]:
    Pch=eta_ch*Pa; Pdrive=max(Pin-Pch,0); Pgen=max(Pch-Pin,0)
    Pe_th=0.40*(Pf*0.8*1.1 + Pin + Pa*(1-eta_ch))
    Pd_elec=Pdrive/0.9; Pe=Pe_th+0.9*Pgen
    print(f" eta_ch={eta_ch}: P_channel={Pch:5.1f} MW, drive left={Pdrive:5.1f} MW, Q_eff={Pf/max(Pdrive,1e-9):6.1f}, Q_eng={Pe/(Pd_elec+0.05*Pe+5):.2f}")
# alpha potential needed
print(" potential to absorb whole D-T alpha: %.2f MV; reactor has ~5 MV (MCTrans++)"%(3.52/2))
# centrifugal: AFC needs alpha crossing deltaPhi: fraction absorbed for given dPhi
for dphi in [0.1,0.5,1.0,1.76]: print(f"  dPhi={dphi} MV -> max fraction of alpha energy to field {min(2*dphi/3.52,1):.2f}")
