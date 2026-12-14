# Critic check of Concept 2 (CCHI). All numbers [N] unless noted.
import numpy as np
e=1.602176634e-19; me=9.1093837e-31; mp=1.67262192e-27; mu0=4e-7*np.pi; keV=1e3*e
mD=2.0136*1.6605e-27; mHe3=3.0160*1.6605e-27
# Kawazura 2019 fit [S8]
f=lambda b,tr=1.0: 35/(1+(b/15)**-1.4*np.exp(-0.1*tr))
print("Kawazura fit Qi/Qe at beta_i=0.1,1,10 (Te/Ti=1):",[round(f(b),3) for b in (0.1,1,10)])
# Bosch-Hale D-He3 (coefficients recalled, Nucl Fusion 32 (1992) 611; not opened)
def sv_DHe3(T):
    BG=68.7508; mrc2=1124572.; C=[5.51036e-10,6.41918e-3,-2.02896e-3,-1.91080e-5,1.35776e-4,0,0]
    th=T/(1-T*(C[1]+T*(C[3]+T*C[5]))/(1+T*(C[2]+T*(C[4]+T*C[6]))))
    xi=(BG**2/(4*th))**(1/3); return C[0]*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
for T in (50,70,100,250): print("sv D-He3(%d keV)=%.2e m3/s"%(T,sv_DHe3(T)))
# Stix ion fraction
def fion(E0,Te,A,nions):  # nions: list of (n_j/n_e, Z_j, A_j)
    Ec=14.8*Te*A*sum(x*Z**2/Aj for x,Z,Aj in nions)**(2/3)
    x=E0/Ec; u=np.linspace(0,x,20001); return np.trapezoid(1/(1+u**1.5),u)/x
def solve(Ti,tau_i,hi,ne=1e20,r=3.0):
    nD=nHe=ne/3; ions=[(1/3,1,2.0136),(1/3,2,3.016)]
    Pf=nD*nHe*sv_DHe3(Ti)*18.35e3*keV
    Zeff=(nD+4*nHe)/ne
    def resid(Te):
        fi=(14.68*fion(14680,Te,1.007,ions)+3.67*fion(3670,Te,4.0,ions))/18.35
        t=Te/511
        Pbr=5.35e-37*ne**2*np.sqrt(Te)*(Zeff*(1+0.7936*t+1.874*t**2)+3/np.sqrt(2)*t)
        lnL=17.
        # NRL equipartition (cgs)
        nu=sum(1.8e-19*np.sqrt(9.109e-28*(Aj*1.6605e-24))*Z**2*(x*ne*1e-6)*lnL/((Aj*1.6605e-24)*Te*1e3+9.109e-28*Ti*1e3)**1.5 for x,Z,Aj in ions)
        Pie=1.5*ne*nu*(Ti-Te)*keV
        Wi=1.5*(nD+nHe)*Ti*keV; We=1.5*ne*Te*keV
        Pa=(Wi/tau_i+Pie-fi*Pf)/hi
        return (1-hi)*Pa+(1-fi)*Pf+Pie-We/(tau_i/r)-Pbr, Pa
    Ts=np.linspace(2,Ti-0.01,3000); rs=np.array([resid(T)[0] for T in Ts])
    i=np.where(np.sign(rs[:-1])!=np.sign(rs[1:]))[0]
    if len(i)==0: return None
    lo,hi_=Ts[i[-1]],Ts[i[-1]+1]
    for _ in range(60):
        m=0.5*(lo+hi_)
        if np.sign(resid(m)[0])==np.sign(resid(lo)[0]): lo=m
        else: hi_=m
    Pa=resid(m)[1]; return m,Pf/Pa,Pf,Pa
print("\nD-He3 0-D, Ti=70 keV, ne=1e20, tau_Ee=tau_Ei/3 (brems only, no synchrotron, no D-D side reactions):")
for tau in (1,3,10):
    row=[]
    for hi in (0.3,0.5,0.9,0.97):
        s=solve(70,tau,hi); row.append("hi=%.2f Te=%.0f Q=%.2f"%(hi,s[0],s[1]) if s else "hi=%.2f none"%hi)
    print(" tau_Ei=%2d s: "%tau+" | ".join(row))
for Q,lab in ((1.26,'NBI h=0.3, eta .35'),(1.84,'CCHI h=.97, eta .85'),(1.84,'CCHI h=.97, eta .6')):
    eta=float(lab.split('eta')[1]); print("Q=%.2f %s: Q_eng=0.4(Q+1)eta=%.2f"%(Q,lab,0.4*(Q+1)*eta))
print("Q needed for Q_eng=1 at eta_aux 0.85/0.6/0.35, eta_th 0.4: ",[round(1/(0.4*x)-1,2) for x in (0.85,0.6,0.35)])
# beta=1 plasma: B, rho, vA, rho_i
ne=1e20; Ti=70; Te=51; nD=nHe=ne/3
p=(ne*Te+(nD+nHe)*Ti)*keV; B=np.sqrt(2*mu0*p); rho=nD*mD+nHe*mHe3
vA=B/np.sqrt(mu0*rho); vti=np.sqrt(2*Ti*keV/mD); rhoi=mD*vti/(e*B)
vte=np.sqrt(2*Te*keV/me); rhoe=me*vte/(e*B)
print("\nbeta=1: p=%.2e Pa B=%.2f T rho=%.2e kg/m3 vA=%.2e m/s v_ti(D)=%.2e rho_i(D)=%.1f mm rho_e=%.2f mm"%(p,B,rho,vA,vti,rhoi*1e3,rhoe*1e3))
W=1.5*p
for tau in (1,10): print("W=%.2e J/m3, heating density for tau=%d s: %.2f MW/m3"%(W,tau,W/tau/1e6))
# heating vs transport: eps=rho du^3/l, chi=du*l
def chi(eps,l): du=(eps*l/rho)**(1/3); return du,du*l
print("\nturbulent mixing chi=du*l with eps_AW (Alfvenic share) at injection scale l:")
for epsAW,lab in ((2.4e5,'all power Alfvenic'),(2.4e5*0.03,'3% Alfvenic (Q_i/Q_e~32)')):
    for l in (rhoe,1e-3,rhoi,0.1,1.0):
        du,ch=chi(epsAW,l); print("  %s: l=%.4f m du=%.0f m/s chi=%.3g m2/s  tau~a^2/(4chi) (a=1 m)=%.3g s"%(lab,l,du,ch,1/(4*ch)))
    # l needed for chi=0.025 m2/s
    lneed=(0.025/(epsAW/rho)**(1/3))**0.75; print("  -> l for chi=0.025 m2/s (tau 10 s, a=1 m): %.2e m = %.4f rho_i"%(lneed,lneed/rhoi))
# coil drive at 10-100 kHz
for fq in (1e4,1e5):
    w=2*np.pi*fq; print("f=%.0f kHz: fast-wave wavelength 2pi vA/w=%.0f m; slow/TTMP phase speed w/k_par at k_par=2.7/m (n=8,R=3) = %.2e m/s, zeta=w/(k v_ti)=%.3f"%(fq/1e3,2*np.pi*vA/w,w/2.7,w/2.7/vti))
for fq in (1e4,1e5):
    for name,rr in (('316 SS',7.4e-7),('Cu',1.7e-8)):
        print("skin depth %s at %.0f kHz = %.2f mm"%(name,fq/1e3,1e3*np.sqrt(2*rr/(2*np.pi*fq*mu0))))
