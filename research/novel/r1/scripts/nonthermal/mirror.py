import numpy as np
e=1.602e-19; amu=1.6605e-27; mD=2.0141*amu; mT=3.016*amu
def sigDT(E):
    A=[6.927e4,7.454e8,2.050e6,5.2002e4];B=[6.38e1,-9.95e-1,6.981e-5,1.728e-4]
    S=(A[0]+E*(A[1]+E*(A[2]+E*A[3])))/(1+E*(B[0]+E*(B[1]+E*(B[2]+E*B[3]))))
    return S/(E*np.exp(34.3827/np.sqrt(E)))*1e-3*1e-28
print("Ef/Einj  Rm Eb nTau  pol fch etaDC | Q_plasma Q_eng")
for Rm in [10,20]:
  for Eb in [100,150]:
    nTau=1e19*(Eb/100)**1.5*np.log10(Rm)      # Post-type ion-ion Pastukhov scaling, extrapolated
    v=np.sqrt(2*Eb*1e3*e/mD); sv=0.5*sigDT(Eb*mT/(mT+mD))*v   # 0.5 derate for spread (new)
    Q0=nTau*sv*17.6e3/(4*Eb)   # n_D=n_T=n/2: P_f=n^2/4 sv Ef; P_in=n Eb/tau
    for pol in [1,1.5]:
      for fch in [0,0.5]:
        Q=Q0*pol
        # channeling: fraction fch of alpha power (0.2 Pf) replaces NBI power
        Qc=Q/(1-fch*0.2*Q) if fch*0.2*Q<1 else np.inf
        for eta in [0.6]:
          # Q_eng: electricity = 0.4*(Pn+ blanket) + eta_DC*(end loss) ; input = P_NBI/0.6
          Pin=1.0; Pf=Qc*Pin
          Pend=Pin+(0.2*Pf)*(1-fch)   # end loss = injected + unchanneled alphas (channeled ones end up in ions)
          Pend=Pin+0.2*Pf
          Pel=0.4*0.8*Pf*1.15+eta*Pend
          Qe=Pel/(Pin/0.6)
          print(f"{Rm:3d} {Eb:4d} {nTau:.1e} {pol} {fch} {eta} | {Qc:5.2f} {Qe:5.2f}")
