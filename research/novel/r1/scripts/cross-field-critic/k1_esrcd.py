# Critic check of Concept 1 (ESR-CD). All numbers [N] unless noted.
import numpy as np
e=1.602176634e-19; eps0=8.8541878128e-12; me=9.1093837e-31; c=2.99792458e8; mu0=4e-7*np.pi
lnL=17.0
def Ec(n): return n*e**3*lnL/(4*np.pi*eps0**2*me*c**2)
R,a,kap,B,Ip,fbs=3.3,1.13,1.84,9.2,7.8e6,0.63
n=1.3e20
print("E_c(1.0,1.3,2.0e20) =",[round(Ec(x),4) for x in (1e20,1.3e20,2e20)],"V/m")
IP=1/(2*np.pi*R*Ec(n)); print("ideal I/P = %.3f A/W; gamma_ideal = n20 R I/P = %.2f (= 1/(2 pi E_c/n20) = %.2f)"%(IP,1.3*R*IP,1/(2*np.pi*Ec(1e20))))
Ini=(1-fbs)*Ip; print("non-inductive current %.2f MA"%(Ini/1e6))
# slowing time and orbit shift
W0=5e6; ts=W0/(Ec(n)*c); print("slowing time at 5 MeV %.3f s"%ts)
q=3.5
for W in (5e6,20e6):
    p=np.sqrt((W/ (me*c**2/e)+1)**2-1)*me*c
    print("orbit shift Delta at %d MeV = %.1f mm"%(W/1e6,q*p/(e*B)*1e3))
print("drag drift qE_c/B = %.1f mm/s; x tau_s = %.1f mm"%(q*Ec(n)/B*1e3,q*Ec(n)/B*ts*1e3))
# edge current density if deposited within Delta of injection surface
perim=2*np.pi*a*np.sqrt((1+kap**2)/2)
for d in (7e-3,26e-3):
    A=perim*d; print("shell %2.0f mm: area %.3f m2, j_edge = %.1f MA/m2"%(d*1e3,A,Ini/A/1e6))
jav=Ip/(np.pi*a**2*kap); print("<j> = %.2f MA/m2, perimeter %.1f m"%(jav/1e6,perim))
# local runaway density in the edge shell
NRE=1.25e18; Vsh=2*np.pi*R*perim*7e-3
for ne in (0.3e20,0.5e20,1.3e20):
    print("n_RE(shell)=%.2e m^-3, n_RE/n_e=%.4f at n_e=%.1e"%(NRE/Vsh,NRE/Vsh/ne,ne))
# 1-D diffusion: start x0 from absorbing LCFS (x=0), reflecting at x=L. fraction of slowing life retained
L=a
def retained(D,x0=7e-3,tau=ts,N=400):
    k=(np.arange(N)+0.5)*np.pi/L
    # survival S(t)=sum (2/L) sin(k x0)/k * (1-cos? ) use exact: S(t)=sum_n (2/(L k_n)) sin(k_n x0) exp(-D k_n^2 t)  [for absorbing 0, reflecting L]
    cn=2/(L*k)*np.sin(k*x0)
    # integral 0..tau of S / tau
    return np.sum(cn*(1-np.exp(-D*k**2*tau))/(D*k**2))/tau
for D in (0.01,0.037,0.1,0.3,1.0):
    r=retained(D); print("D=%5.3f m2/s: mean exit time x0 L/D=%.3f s, retained fraction=%.3f, gamma_eff=%.2f, beam MW for 2.9 MA=%.0f, rms spread in tau_s=%.2f m"%(D,7e-3*L/D,r,1.3*R*0.31/0.43*IP*r,9.3/r,np.sqrt(2*D*ts)))
print("gambler's ruin P(reach 0.3 m depth before loss) = %.3f"%(7e-3/0.3))
# Bp, outboard B, q_par at a septum on the LCFS
Bp=mu0*Ip/perim; Bout=B*R/(R+a)
for Psep,lq in ((100e6,0.4e-3),(100e6,1e-3)):
    Apar=2*np.pi*(R+a)*lq*Bp/Bout; print("q_par (half of P_sep=%.0f MW outboard, lambda_q=%.1f mm) = %.1f GW/m2"%(Psep/1e6,lq*1e3,0.5*Psep/Apar/1e9))
# magnetic energy
li=0.8; Lp=mu0*R*(np.log(8*R/a)-2+li/2); print("L_p=%.2e H, W_mag=%.0f MJ"%(Lp,0.5*Lp*Ip**2/1e6))
# plant 0-D, proposer's model
Pg=242.
def Qeng(Pcd,etacd,Pic=13.6,etaic=0.6): Prec=Pcd/etacd+Pic/etaic+0.05*Pg+25; return Pg/Prec
print("baseline (LHCD25+ICRF13.6 @0.4): Q_eng=%.2f"%Qeng(25,0.4,13.6,0.4))
print("ESR 9.3 MW @0.55, ICRF@0.6 (proposal): %.2f"%Qeng(9.3,0.55))
print("ESR 9.3 MW @0.40, ICRF@0.6 (proposal): %.2f"%Qeng(9.3,0.40))
print("ESR 9.3 MW @0.40, ICRF@0.4 (apples-to-apples): %.2f"%Qeng(9.3,0.40,13.6,0.4))
print("ESR 9.3 MW @0.30, ICRF@0.4: %.2f"%Qeng(9.3,0.30,13.6,0.4))
print("LHCD 25 MW @0.4, ICRF @0.4 baseline again %.2f"%Qeng(25,0.4,13.6,0.4))
for r in (0.5,0.2,0.1,0.05):
    print("ESR with retained fraction %.2f: beam %.0f MW, Q_eng(@0.40, ICRF 0.4)=%.2f"%(r,9.3/r,Qeng(9.3/r,0.40,13.6,0.4)))
# rhodotron numbers from [S6]
print("TT-1000: 600 kW beam / (600+400) kW RF = %.2f RF-to-beam; x 0.5 RF generator -> %.2f"%(600/1000,0.6*0.5))
