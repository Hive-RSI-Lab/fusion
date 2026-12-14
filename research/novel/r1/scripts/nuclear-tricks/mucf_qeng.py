# muCF energy balance (0-D). Inputs from arXiv 2606.07077 (measured/model), muon cost (PSI/J-PARC figure), rest new.
import numpy as np
lam0=4.55e5          # /s muon decay (measured)
w0=8.57e-3; R=0.35   # initial sticking, collisional reactivation (theory, 2606.07077)
lam_c=1.1e8*1.25     # cycle rate, ordinary dtmu formation at phi=1.25 (2606.07077)
def N(ws,lc=lam_c): return 1/(lam0/lc+ws)
ws=w0*(1-R)
print(f"baseline: ws_eff={ws*100:.3f}%  N={N(ws):.1f}")
print(f"resonant lam_c=1e10: N={N(ws,1e10):.1f}  (cap 1/ws={1/ws:.0f})")
E_f=17.59 # MeV per DT fusion
def Qeng(Nf,Emu_GeV,eta_acc=0.4,M=1.15,eta_th=0.45):
    Pout=Nf*E_f*M*eta_th     # MeV electric per muon
    Pin=Emu_GeV*1e3/eta_acc  # MeV electric per muon
    return Pout/Pin
print("\nQ_eng table (eta_acc=0.4, M=1.15 blanket, eta_th=0.45)")
print("   N   E_mu=5GeV  3GeV  2GeV  1GeV")
for Nf in [112,150,200,300,500,1000,2000]:
    print(f"{Nf:5d}  "+"  ".join(f"{Qeng(Nf,E):6.3f}" for E in [5,3,2,1]))
# scientific breakeven N_sci: N*17.6 MeV = E_mu (beam energy)
for E in [5,3,2]: print(f"scientific breakeven at E_mu={E} GeV: N={E*1e3/E_f:.0f}")
# required N for Q_eng=1
for E in [5,3,2,1]:
    Nreq=E*1e3/0.4/(E_f*1.15*0.45); print(f"Q_eng=1 needs N={Nreq:.0f} at E_mu={E} GeV -> ws_eff<= {1/Nreq*100:.3f}% (if lam_c->inf)")
# what R is needed for N=1000 with resonant cycling 1e10
for Rt in [0.35,0.6,0.8,0.9,0.95]:
    print(f"R={Rt}: ws={w0*(1-Rt)*100:.3f}%  N(lam_c=1.4e8)={N(w0*(1-Rt)):.0f}  N(lam_c=1e10)={N(w0*(1-Rt),1e10):.0f}")
