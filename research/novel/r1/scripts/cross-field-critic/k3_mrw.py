# Critic check of Concept 3 (MRW). All numbers [N] unless noted.
import numpy as np
keV=1.602176634e-16
R0,a,kap,B,n20,g=4.0,1.3,1.8,10.0,1.5,0.45
aeff=a*np.sqrt(kap); V=2*np.pi*R0*np.pi*aeff**2
def Psyn(T,Rw,bexp): return 4.14e-7*n20**0.5*T**2.5*B**bexp*(1-Rw)**0.5*aeff**-0.5*(1+2.5*T/511)*V
print("V=%.0f m3, aeff=%.3f m"%(V,aeff))
print("Scaling check: optically thick up to s*, s* ~ (T)^(1/2) p_a^(1/6), p_a ~ n a/B ->")
print("  P/V ~ T*(s* w_ce)^3/a ~ T^2.5 B^3 (n a/B)^0.5 / a = n^0.5 T^2.5 B^2.5 a^-0.5  -> B exponent 2.5")
kk=g/(n20*R0)  # MA per MW
print("gamma/(n20 R) = %.4f MA/MW"%kk)
print("%5s %5s | %8s %8s | %9s %9s | %10s | %12s %12s | %10s"%("T","Rw","Pnet1.5","Pnet2.5","I_prop1.5","I_prop2.5","Ifresh(A=.1)","Ibound(1x)","Ibound(2x)","I(ds/(1-s)=0.5)"))
for T,Rw in ((15,0.99),(40,0.98),(60,0.98),(60,0.99),(60,0.995),(60,0.999)):
    out=[]
    P15=Psyn(T,Rw,1.5); P25=Psyn(T,Rw,2.5)
    Iprop=lambda P,A=0.1: kk*A*Rw*P/(1-Rw)
    # 'fresh emission' bound: directed power <= A x (emission before any reflection), use R=0 net emission
    Ifresh=kk*0.1*Psyn(T,0.0,2.5)
    print("%5.0f %5.3f | %8.1f %8.1f | %9.1f %9.1f | %10.2f | %12.2f %12.2f | %10.2f"%(T,Rw,P15,P25,Iprop(P15),Iprop(P25),Ifresh,kk*P25,2*kk*P25,0.5*kk*P25))
print("(I in MA, P in MW; I_prop = proposal formula with A=0.1; bounds use B^2.5 P_net)")
# passivity: R+ <= 1 => delta_sigma <= 2(1-sigma0)
for Rw in (0.98,0.99): print("Rw=%.2f: max delta_sigma = %.3f ; proposal A=0.05-0.1 (as delta-sigma-like) exceeds it"%(Rw,2*(1-Rw)))
# host power balance at T=60 keV D-He3 50:50, n_e=1.5e20 (Bosch-Hale fit as in k2)
def sv(T):
    BG=68.7508; mrc2=1124572.; C=[5.51036e-10,6.41918e-3,-2.02896e-3,-1.91080e-5,1.35776e-4,0,0]
    th=T/(1-T*(C[1]+T*(C[3]+T*C[5]))/(1+T*(C[2]+T*(C[4]+T*C[6])))); xi=(BG**2/(4*th))**(1/3)
    return C[0]*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
ne=1.5e20; nD=nHe=ne/3; T=60
for Ti in (60,80,100):
    Pf=nD*nHe*sv(Ti)*18.35e3*keV*V/1e6
    t=T/511; Zeff=(nD+4*nHe)/ne
    Pbr=5.35e-37*ne**2*np.sqrt(T)*(Zeff*(1+0.7936*t+1.874*t**2)+3/np.sqrt(2)*t)*V/1e6
    W=1.5*(ne*T+(nD+nHe)*Ti)*keV*V/1e6
    print("Ti=%d Te=60: P_fus=%.0f MW (all charged), P_brems=%.0f MW, P_syn(Rw=.98,B^2.5)=%.0f MW, W=%.0f MJ; P_aux at tau_E=1 s and 3 s: %.0f and %.0f MW -> Q=%.2f and %.2f"%(Ti,Pf,Pbr,Psyn(60,0.98,2.5),W,(W/1+Pbr+Psyn(60,.98,2.5)-Pf),(W/3+Pbr+Psyn(60,.98,2.5)-Pf),Pf/max(1e-9,W/1+Pbr+Psyn(60,.98,2.5)-Pf),Pf/max(1e-9,W/3+Pbr+Psyn(60,.98,2.5)-Pf)))
# Hagen-Rubens
eps0=8.854e-12
for name,sig in (("Cu 300K",5.96e7),("W 300K",1.79e7),("W ~800K",4.5e6)):
    for f in (1e12,3e12): print("HR R(%s, %.0f THz)=%.4f"%(name,f/1e12,1-2*np.sqrt(2*eps0*2*np.pi*f/sig)))
