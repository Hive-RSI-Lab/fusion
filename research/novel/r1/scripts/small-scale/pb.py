import numpy as np
# 1) FuZE yield exponent (measured points)
I1,Y1,fD1=200,1.25e5,0.2   # arXiv 1806.05894 (20% D)
I2,Y2=370,4e7              # arXiv 2408.05171 (assume pure D)
Y1D=Y1/fD1**2              # Y ~ fD^2 (measured scaling)
n_raw=np.log(Y2/Y1)/np.log(I2/I1); n_corr=np.log(Y2/Y1D)/np.log(I2/I1)
print(f"yield exponent raw {n_raw:.1f}, D-corrected {n_corr:.1f}")
# 2) Q_sci(I) ~ (I/I1)^q with Q_sci=1 at I_b (assumed 600 kA, company design target); q=5 from adiabatic+T^2 reactivity
for q in (5,):
  for pol in (1.0,1.5):
    Ib=600/pol**(1/q)
    print(f"pol x{pol}: Q_sci=1 current {Ib:.0f} kA")
# Q_eng for pulsed pinch: E_bank -> plasma coupling eta_c; recovered fraction f_r of uncoupled + plasma magnetic energy
def qeng(Q,eta_th=0.40,eta_c=0.3,f_r=0.7,eta_chg=0.95):
    Ein=1.0; Ep=eta_c*Ein
    Efus=Q*Ep
    heat=Efus+Ep            # plasma energy and fusion end up as heat (blanket M=1.1 on neutrons)
    heat=heat+0.1*0.8*Efus
    lost=(1-eta_c)*Ein*(1-f_r)   # unrecovered circuit loss, goes to heat too
    Egross=eta_th*(heat+lost)
    Enet_draw=(Ein-(1-eta_c)*Ein*f_r)/eta_chg
    return Egross/Enet_draw
print("Q_sci needed for Q_eng=1 (pinch):")
for fr in (0.0,0.5,0.8):
  Qs=np.linspace(0.1,60,6000); qe=np.array([qeng(Q,f_r=fr) for Q in Qs])
  print(f"  f_rec={fr}: Q_sci={Qs[np.argmax(qe>=1)]:.1f}")
# current needed
for fr,Qn in ((0.0,None),(0.8,None)):
  pass
def Ineed(Qn,pol,Ib=600,q=5): return Ib*(Qn/pol)**(1/q)
for Qn in (2.6,4.8,10.3):
  print(f"  Q_sci={Qn}: I={Ineed(Qn,1):.0f} kA unpolarized, {Ineed(Qn,1.5):.0f} kA polarized")
# 3) generic: Q_sci for Q_eng=1 with heating efficiency eta_h, eta_th=0.4, 5% house load
for name,eh in (("RF/NBI tokamak",0.4),("pulsed-power w/o recovery",0.3),("DC rotation drive",0.9)):
  # Q_eng = eta_th*(Q+1)*P_in*1.08 / (P_in/eh + 0.05*gross)
  Qs=np.linspace(0,100,100001)
  gross=0.4*(Qs*1.08+1); qe=gross/(1/eh+0.05*gross)
  print(f"{name}: Q_sci for Q_eng=1 = {Qs[np.argmax(qe>=1)]:.2f}")
# 4) centrifugal mirror ion temp limit Ti ~ (q B a)^2/m scaling; MCTrans++ reactor 3 T midplane a=0.125
mp=1.67e-27;e=1.6e-19
for B,a in ((0.34,0.08),(3.0,0.125),(0.3,0.04)):
  v_lim=e*B*a/(2.5*mp); print(f"B={B} a={a}: v(rho_i=a)={v_lim:.2e} m/s, E_rot(DT)={0.5*2.5*mp*v_lim**2/e/1e3:.1f} keV")
# 5) garage micro-pinch D-D yield
for I in (60,100,150):
  print(f"garage pinch {I} kA pure D: Y ~ {Y1D*(I/I1)**n_corr:.1e} n/shot")
