// 1-D PJMIF target-compression model, re-implemented from Langendorf & Hsu,
// Phys. Plasmas 24, 032704 (2017), arXiv:1612.07368, equations (1)-(48).
// Lagrangian liner (equal-mass or file-given shells, artificial viscosity), one isobaric D-T fluid
// element with Ti, Te, radiation energy and magnetic flux. SI inside; inputs in cm, g/cc, eV, cm/us.
// Usage: lh17 key=value ...   Prints one line of key=value results.
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <string>
#include <map>
#include <vector>
#include <fstream>
#include <algorithm>
using namespace std;
const double PI=M_PI,QE=1.602176634e-19,ME=9.1093837e-31,AMU=1.66053907e-27,CL=2.99792458e8,MU0=4e-7*PI,
  ARAD=7.5657e-16*pow(11604.518,4); // J/m3/eV^4
map<string,double> P; string prof;
double g(const string&k){auto i=P.find(k); if(i==P.end()){fprintf(stderr,"missing %s\n",k.c_str());exit(2);}return i->second;}
double boschhale(double T){ // keV -> cm3/s, Bosch & Hale 1992 D(t,n)
  if(T<0.2)return 0; if(T>100)T=100;
  const double BG=34.3827,mrc2=1124656,C1=1.17302e-9,C2=1.51361e-2,C3=7.51886e-2,C4=4.60643e-3,C5=1.35e-2,C6=-1.0675e-4,C7=1.366e-5;
  double th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))));
  double xi=pow(BG*BG/(4*th),1./3); return C1*th*sqrt(xi/(mrc2*T*T*T))*exp(-3*xi);}
double zbar(double T,double Z){double t=T/pow(Z,4./3); return Z/(1+2/pow(max(t,1e-12),0.85));}
int main(int ac,char**av){
  P={{"RT",3.5},{"rhoT",6e-5},{"TT",100},{"Trad",10},{"B",10.8},{"LL",1},{"rhoL",0.09},{"TL",1.5},{"uL",5.5},{"muL",131.2},{"ZL",54},
     {"N",40},{"d1",0.25},{"fend",0.005},{"flim",0.06},{"alpha",1},{"bohm",0},{"nernst",1},{"cond",1},{"fa_fix",-1},{"aion",-1},
     {"cq",2.0},{"cl",0.2},{"cfl",0.2},{"tmax",6},{"fA",1},{"fV",1},{"noloss",0},{"ts",0},{"bfx",1},{"brx",1}};
  for(int i=1;i<ac;i++){string s=av[i];size_t e=s.find('=');string k=s.substr(0,e);if(k=="prof")prof=s.substr(e+1);
    else{ if(!P.count(k)){fprintf(stderr,"unknown %s\n",k.c_str());return 2;} P[k]=atof(s.substr(e+1).c_str());}}
  int N=(int)g("N"); double R0=g("RT")*.01,mi=2.5141*AMU; // mean D-T ion mass
  double mT=g("rhoT")*1e3*4*PI/3*pow(R0,3), NT0=mT/mi, ZL=g("ZL"),mL1=g("muL")*AMU;
  vector<double> r(N+1),u(N+1),m(N),e(N),rho(N),p(N),q(N),T(N),V(N);
  if(prof.empty()){ double r2=R0+g("LL")*.01,c0=pow(R0,3),c1=pow(r2,3);
    for(int j=0;j<=N;j++){r[j]=cbrt(c0+(c1-c0)*j/N);u[j]=-g("uL")*1e4;}
    for(int j=0;j<N;j++)m[j]=g("rhoL")*1e3*4*PI/3*(pow(r[j+1],3)-pow(r[j],3)),T[j]=g("TL");
  } else { // file: N lines "r_outer_cm mass_g u_cm_us T_eV"; the inner edge is RT
    ifstream f(prof); double a,b,c,d; r.assign(1,R0);u.clear();m.clear();T.clear();
    while(f>>a>>b>>c>>d){r.push_back(a*.01);m.push_back(b*1e-3);u.push_back(-c*1e4);T.push_back(d);}
    N=m.size(); vector<double> uz=u; u.assign(N+1,0);u[0]=uz[0];u[N]=uz[N-1];for(int j=1;j<N;j++)u[j]=.5*(uz[j]+uz[j-1]);
    e.resize(N);rho.resize(N);p.resize(N);q.resize(N);V.resize(N);}
  auto eos_e=[&](double T){return 1.5*(1+zbar(T,ZL))*T*QE/mL1;};
  auto eos_T=[&](double e,double Tg){double t=Tg;for(int k=0;k<40;k++){double f=eos_e(t)-e,d=(eos_e(t*1.001)-eos_e(t))/(t*.001);
      double tn=max(t-f/d,t*.3);tn=max(tn,1e-3);if(fabs(tn-t)<1e-8*t){t=tn;break;}t=tn;}return t;};
  double mLt=0,E0=0;
  for(int j=0;j<N;j++){e[j]=eos_e(T[j]);mLt+=m[j];E0+=m[j]*(e[j]+.25*(u[j]*u[j]+u[j+1]*u[j+1]));}
  double Ti=g("TT"),Te=Ti,RT=R0,VT=4*PI/3*pow(R0,3),Er=ARAD*pow(g("Trad"),4)*VT; // total radiation energy
  double Phi=g("B")*.5*PI*R0*R0, nburn=0, t=0,d1=g("d1"),bf=min(1.0,(0.18*d1*d1+0.41*d1+0.41)*g("bfx"));
  double Ei=1.5*NT0*Ti*QE,Ee=1.5*NT0*Te*QE;
  double Ein0=E0+Ei+Ee+Er+pow(g("B"),2)/(2*MU0)*VT; // E0 is the liner; LH17 count target energy separately
  double CR=1,Ts=0,Ps=0,Pinm=0,yT=0,yR=0,Yl=0,tst=0,Tmax=0,esc=0,Wnern=0; double rmin=R0;
  double tau_lo=0,tau_hi=0; long step=0; bool turned=false; double tauprev=0;
  const double Ea=3.5e6*QE; vector<double> Yhist,thist; double lf=0,xe=0,fa=0;
  double LEi=0,LEe=0,LEr=0,LEend=0;
  while(t<g("tmax")*1e-6){
    double dt=1e-9;
    for(int j=0;j<N;j++){V[j]=4*PI/3*(pow(r[j+1],3)-pow(r[j],3));rho[j]=m[j]/V[j];p[j]=2./3*rho[j]*e[j];
      double du=u[j+1]-u[j],cs=sqrt(5./3*p[j]/rho[j]); q[j]=du<0?rho[j]*(g("cq")*du*du+g("cl")*cs*(-du)):0;
      dt=min(dt,g("cfl")*(r[j+1]-r[j])/(cs+2*g("cq")*fabs(du)+1));
      if(du<0)dt=min(dt,g("cfl")*(r[j+1]-r[j])/(-du)*.5);}
    RT=r[0];VT=4*PI/3*pow(RT,3);double A0=4*PI*RT*RT;
    dt=min(dt,0.005*RT/(fabs(u[0])+1e3));
    double nT=NT0*(1-nburn/NT0)/VT, ncc=nT*1e-6, ne=NT0/VT, necc=ne*1e-6; // electrons are conserved; ash ions ignored
    Ti=Ei/(1.5*NT0*QE);Te=Ee/(1.5*NT0*QE);
    double B=Phi/(.5*PI*RT*RT),pB=B*B/(2*MU0),pT=(2./3*(Ei+Ee)+Er/3)/VT+pB;
    // transport
    double le=Te<10?23-log(sqrt(necc)*pow(Te,-1.5)):24-log(sqrt(necc)/Te); le=max(le,2.);
    double li=max(23-log(sqrt(2*necc)*pow(Ti,-1.5)),2.);
    double Bg=B*bf*1e4; double te=3.44e5*pow(Te,1.5)/(necc*le),tii=2.09e7*sqrt(2.5)*pow(Ti,1.5)/(necc*li);
    xe=1.76e7*Bg*te; double xi=9.58e3*Bg/2.5*tii;
    auto k0=[&](double T,double ms,double tau,double L){ // W/m/eV : 20(2/pi)^1.5 (kT)^2.5 tau/(m^.5 e^4 lnL), e^4 in SI (e^2/4pi eps0)^2
      double e2=2.30707755e-28; return 20*pow(2/PI,1.5)*pow(T*QE,2.5)*tau/(sqrt(ms)*e2*e2*L)*QE;};
    double ke0=k0(Te,ME,0.43/4.44,le),ki0=k0(Ti,mi,0.162,li);
    double c3=g("bohm")>0?0:1;
    double Xe=(6.18+4.66*xe)/(1.93+2.31*xe+5.35*xe*xe+c3*xe*xe*xe)/3.2021, Xi=(2*xi*xi+2.64)/(pow(xi,4)+2.7*xi*xi+.68)/3.8823;
    if(g("bohm")>0)Xi=(6.18+4.66*xi)/(1.93+2.31*xi+5.35*xi*xi)/3.2021;
    double TL0=T[0],fe=g("fend")*A0,on=g("noloss")>0?0:g("cond");
    double dTe=max(Te-TL0,0.),dTi=max(Ti-TL0,0.);
    double lim=g("flim")*pow(3,1.5)/2*ne*pow(Te*QE,1.5)/sqrt(ME);
    double Phe=on*min(ke0*Xe*dTe/(d1*RT),lim)*A0,Phi_=on*ki0*Xi*dTi/(d1*RT)*A0;
    double limi=g("flim")*pow(3,1.5)/2*ne*pow(Ti*QE,1.5)/sqrt(mi);
    double Pee=on*min(ke0*dTe/(d1*RT),lim)*fe,Pei=on*min(ki0*dTi/(d1*RT),limi)*fe;
    double bw=(1.5*xe*xe+2.54*xe)/(pow(xe,3)+7.09*xe*xe+3.27*xe+2.87);
    double dPhi=(on>0&&g("nernst")>0)?-(2+PI)*bw*dTe/d1:0; // V = Wb/s
    // electron-ion, electron-radiation
    double mig=mi*1e3,meg=ME*1e3,nu=1.8e-19*sqrt(mig*meg)*ncc*le/pow(mig*Te+meg*Ti,1.5);
    double Pie=1.5*NT0*QE*nu*(Te-Ti); // to ions
    double sig=g("brx")*1e-14*necc*pow(Te,-3.5)*0.1; // m2/kg
    double rT=mT/VT,ab=CL*sig*rT,Per0=ab*ARAD*pow(Te,4)*VT; if(g("noloss")>0){ab=0;Per0=0;}
    double chi=1e2*rT*1e-3*100; double lossr=g("noloss")>0?0:CL*A0/VT/(1+3*chi*d1*RT);
    double ErL=ARAD*pow(TL0,4)*VT;
    // burn
    double sv=boschhale(Ti*1e-3)*1e-6, rate=0.25*nT*nT*sv*VT;
    double eA=3.5e6,nf=1.7e-4*2*pow(eA,-1.5)*necc*4*le,ns=1.6e-9/4*pow(Te,-1.5)*necc*4*le;
    double la=1.3e9*(1/nf+1/ns)*.01,Rb=RT/la,b=RT*B/0.2695; // rho_alpha B = 0.2695 T m
    double x=1.5*Rb*(1+pow(b/3,4./3)); fa=(x+x*x)/(1+13./9*x+x*x); if(g("fa_fix")>=0)fa=g("fa_fix");
    double Pa=rate*Ea,Pad=g("alpha")>0?fa*Pa:0,fi=Te*1e-3/(32+Te*1e-3); if(g("aion")>=0)fi=g("aion");
    double Pesc=g("alpha")>0?Pa-Pad:0;
    double Wi=2./3*Ei/VT,We=2./3*Ee/VT; double ad=A0*u[0];
    double dEi=-Wi*ad+fi*Pad-Phi_-Pei+Pie, dEe=-We*ad+(1-fi)*Pad-Phe-Pee-Pie-Per0+ab*Er;
    dt=min(dt,0.02*Ei/(fabs(dEi)+fabs(Pie)+1e-30));dt=min(dt,0.02*Ee/(fabs(dEe)+fabs(Pie)+1e-30));dt=min(dt,1.02*tauprev>0?1.1*tauprev:dt);
    if(dPhi!=0)dt=min(dt,0.02*Phi/fabs(dPhi));
    tauprev=dt;
    // alpha escape into the liner: areal density vs range, eq (48)
    double dm=0;for(int j=0;j<N;j++)dm+=rho[j]*(r[j+1]-r[j]);
    double Tl=T[0],zb=zbar(Tl,ZL),nL=rho[0]/mL1*zb*1e-6+1,nsL=1.6e-9/4*pow(max(Tl,1.),-1.5)*nL*4*5,nfL=1.7e-4*2*pow(eA,-1.5)*nL*4*5;
    double lL=1.3e9*(1/nfL+1/nsL)*.01,fL=1/(1+pow(lL/(r[N]-r[0]),2));
    double Prad=0; { double En=(Er*(1-ad/VT/3*dt)+dt*(Per0+lossr*ErL))/(1+dt*(ab+lossr)); Prad=lossr*(En-ErL);
      // electrons must see the same implicit exchange
      dEe+=ab*(En-Er); Er=max(En,0.);}
    double Pl=(Phe+Phi_+Pee+Pei+Prad+fL*Pesc)/mLt; // per unit mass, equal-mass zones -> uniform per zone
    // momentum (leapfrog)
    vector<double> un=u;
    un[0]+=dt*(pT-p[0]-q[0])*A0/(.5*m[0]);
    for(int j=1;j<N;j++)un[j]+=dt*(p[j-1]+q[j-1]-p[j]-q[j])*4*PI*r[j]*r[j]/(.5*(m[j]+m[j-1]));
    un[N]+=dt*(p[N-1]+q[N-1])*4*PI*r[N]*r[N]/(.5*m[N-1]);
    vector<double> rn(N+1);for(int j=0;j<=N;j++)rn[j]=r[j]+dt*un[j];
    for(int j=0;j<N;j++){double Vn=4*PI/3*(pow(rn[j+1],3)-pow(rn[j],3)),dV=Vn-V[j];
      if(Vn<=0){printf("error=tangled t=%g\n",t);return 1;}
      double es=(e[j]-q[j]*dV/m[j]+Pl*dt-.5*p[j]*dV/m[j])/(1+.5*2./3*dV/Vn); e[j]=max(es,eos_e(0.01)); T[j]=eos_T(e[j],T[j]);}
    double VTn=4*PI/3*pow(rn[0],3),f=pow(VT/VTn,2./3); // adiabatic exactly, then sources
    Ei=Ei*f+dt*(dEi+Wi*ad);Ee=Ee*f+dt*(dEe+We*ad); if(!(Ei>0&&Ee>0)){printf("error=negE t=%g\n",t);return 1;}
    Phi=max(Phi+dPhi*dt,1e-9);
    LEi+=Phi_*dt;LEe+=Phe*dt;LEend+=(Pee+Pei)*dt;LEr+=Prad*dt;esc+=Pesc*dt;
    nburn+=2*rate*dt;Yl+=rate*dt;yT+=rate*dt*Ti;yR+=rate*dt*rT*1e-3*RT*100;
    r=rn;u=un;t+=dt;step++;
    if(g("ts")>0&&step%(long)g("ts")==0)fprintf(stderr,"%.5f %.4f %.1f %.1f %.3g %.3g %.3g %.3g %.3f %.3g\n",t*1e6,RT*100,Ti,Te,pT*1e-11,B,Yl,xe,fa,T[0]);
    Tmax=max(Tmax,Ti);Ps=max(Ps,pT);
    if(RT<rmin){rmin=RT;Ts=Ti;CR=R0/RT;tst=t;}
    thist.push_back(t);Yhist.push_back(Yl);
    if(RT>3*rmin&&t>tst)break; if(step>20000000)break;}
  double Efus=Yl*17.589e6*QE,KE=0;for(auto y=0u;y<Yhist.size();y++){if(Yhist[y]<.1*Yl)tau_lo=thist[y];if(Yhist[y]<.9*Yl)tau_hi=thist[y];}
  for(int j=0;j<N;j++)KE+=m[j]*(e[j]+.25*(u[j]*u[j]+u[j+1]*u[j+1]));
  printf("E0_MJ=%.4f mL_g=%.4f CR=%.3f Ti_stag_keV=%.3f Ti_max_keV=%.3f Pmax_Mbar=%.1f Yn=%.4e gain=%.4g burn=%.4g Ti_burn_keV=%.3f rhoR=%.4g t_stag_us=%.4f tburn_ns=%.2f Lcond_MJ=%.4g Lend_MJ=%.4g Lrad_MJ=%.4g steps=%ld\n",
    E0*1e-6,mLt*1e3,CR,Ts*1e-3,Tmax*1e-3,Ps*1e-11,Yl,Efus/E0,nburn/NT0,yT/max(Yl,1.)*1e-3,yR/max(Yl,1.),tst*1e6,(tau_hi-tau_lo)*1e9,(LEi+LEe)*1e-6,LEend*1e-6,LEr*1e-6,step);
}
