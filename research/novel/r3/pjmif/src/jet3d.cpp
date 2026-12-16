// jet3d: 3-D (one-sector) Euler code on a moving spherical grid, for discrete plasma jets merging
// into an imploding liner (mode=jets) and for that liner compressing a fuel sphere (mode=target).
//
// Units: cm, us, g  -> speed 1 = 10 km/s, pressure 1 = 1 Mbar, energy 1 = 1e5 J.
// Geometry (geom=cell): one quarter of a square cell of the jet lattice, theta in [pi/2-a, pi/2],
//   phi in [0,a], all four side walls mirrors. The jet axis is the corner (pi/2, 0); the opposite
//   corner is the point farthest from all jets. a sin(a) = pi/N gives the cell solid angle 4 pi/N.
// geom=cone: axisymmetric cone round one jet (the model used for the Athena++ cross-check).
// Scheme: finite volume, arbitrary radial face velocity, MC-limited primitives, HLLC, Heun (SSP-RK2),
//   entropy (dual-energy) update outside shocks so that Mach 30-100 flow keeps its true temperature.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <string>
#include <map>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std;
typedef double R; const R PI=M_PI;
map<string,R> P; map<string,string> S;
R g(const char*k){auto i=P.find(k);if(i==P.end()){fprintf(stderr,"missing %s\n",k);exit(2);}return i->second;}
enum{D,VR,VT,VP,PR,KS,FF,NV}; // primitives: rho, vr, vth, vph, p, K=p/rho^gam, fuel fraction
int nr,nt,np,n1; R gam; bool cone; vector<R> rf,rfn,th,ph; // face coordinates
const int G=2; size_t sx,sy,ntot;
inline size_t I(int i,int j,int k){return (size_t)(i+G)+sx*((j+G)+sy*(size_t)(k+(cone?0:G)));}
R g_ent=1; int ix1=0; // inner radial boundary: 0 outflow, 1 mirror
struct Fld{vector<R> a;void init(){a.assign(ntot*NV,0);}R*c(size_t q){return &a[q*NV];}};
void bc(Fld&W){
  #pragma omp parallel for collapse(2) schedule(static)
  for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int q=1;q<=G;q++){
    R*a=W.c(I(-q,j,k)),*b=W.c(I(ix1?q-1:0,j,k));memcpy(a,b,NV*sizeof(R));if(ix1)a[VR]=-a[VR];else if(a[VR]>0)a[VR]=0;
    a=W.c(I(nr-1+q,j,k));b=W.c(I(nr-1,j,k));memcpy(a,b,NV*sizeof(R));if(a[VR]<0&&g("ox_open")<1){} }
  #pragma omp parallel for schedule(static)
  for(int k=0;k<np;k++)for(int i=-G;i<nr+G;i++)for(int q=1;q<=G;q++){
    R*a=W.c(I(i,-q,k)),*b=W.c(I(i,q-1,k));memcpy(a,b,NV*sizeof(R));a[VT]=-a[VT];
    a=W.c(I(i,nt-1+q,k));b=W.c(I(i,nt-q,k));memcpy(a,b,NV*sizeof(R));a[VT]=-a[VT];}
  if(!cone){
  #pragma omp parallel for schedule(static)
  for(int j=-G;j<nt+G;j++)for(int i=-G;i<nr+G;i++)for(int q=1;q<=G;q++){
    R*a=W.c(I(i,j,-q)),*b=W.c(I(i,j,q-1));memcpy(a,b,NV*sizeof(R));a[VP]=-a[VP];
    a=W.c(I(i,j,np-1+q));b=W.c(I(i,j,np-q));memcpy(a,b,NV*sizeof(R));a[VP]=-a[VP];}}
}
inline R lim(R a,R b){if(a*b<=0)return 0;R s=a>0?1:-1;a=fabs(a);b=fabs(b);return s*min(min(1.5*a,1.5*b),.5*(a+b));}
// HLLC through a face moving at w. n = normal velocity slot. F: mass, 3 momenta, energy, rho*K, rho*f
inline void hllc(const R*L,const R*Q,int n,R w,R*F,R&pf){
  R cl=sqrt(gam*L[PR]/L[D]),cr=sqrt(gam*Q[PR]/Q[D]),ul=L[n],ur=Q[n];
  R sl=min(ul-cl,ur-cr),sr=max(ul+cl,ur+cr);
  R dl=L[D]*(sl-ul),dr=Q[D]*(sr-ur),sm=(Q[PR]-L[PR]+dl*ul-dr*ur)/(dl-dr);
  auto side=[&](const R*W,R s,bool star){R u=W[n],d=W[D],E=W[PR]/(gam-1)+.5*d*(W[VR]*W[VR]+W[VT]*W[VT]+W[VP]*W[VP]);
    R U[7]={d,d*W[VR],d*W[VT],d*W[VP],E,d*W[KS],d*W[FF]},p=W[PR];R us=u;
    if(star){R f=d*(s-u)/(s-sm);R ps=max(p+d*(s-u)*(sm-u),0.);R V[3]={W[VR],W[VT],W[VP]};V[n-VR]=sm;
      E=f*(E/d+(sm-u)*(sm+p/(d*(s-u))));U[0]=f;for(int q=0;q<3;q++)U[1+q]=f*V[q];U[4]=E;U[5]=f*W[KS];U[6]=f*W[FF];p=ps;us=sm;}
    for(int q=0;q<7;q++)F[q]=U[q]*(us-w);F[4]+=p*us;pf=p;}; // momentum pressure is added by the caller
  if(w<=sl)side(L,sl,false);else if(w<=sm)side(L,sl,true);else if(w<sr)side(Q,sr,true);else side(Q,sr,false);
}
vector<R> recM,recI,recMt,recMt2,recK; R dfl,pfl; double Efloor=0; long nfloor=0;
R rrec_flux(0);
// smooth mesh from a (interface) to b (outer edge): first cell h, geometric growth
void geomesh(R a,R b,int n,R h,R*f){R L=b-a;if(h*n>=L){for(int i=0;i<=n;i++)f[i]=a+L*i/n;return;}
  R lo=1+1e-9,hi=3;for(int q=0;q<80;q++){R m=.5*(lo+hi);if(h*(pow(m,n)-1)/(m-1)>L)hi=m;else lo=m;}R m=lo;
  R tot=(pow(m,n)-1);for(int i=0;i<=n;i++)f[i]=a+L*(pow(m,i)-1)/tot;}
int main(int ac,char**av){
  P={{"N",150},{"nr",256},{"nt",16},{"gam",5./3},{"cone",0},{"Rw",500},{"Lj",10},{"fr",0.3},{"rj",-1},{"v0",5.5},{"M",40},{"mass",18.19},
     {"rrec",4.5},{"cfl",0.35},{"vexp",4},{"smooth",0},{"tmax",-1},{"vac",1e-7},{"ox_open",0},{"ix1",0},{"rsplot",0},{"hub",0},{"shell",0},{"stopfrac",0.97},
     // target mode
     {"RT",3.5},{"rhoT",6e-5},{"TTeV",100},{"pmagf",1.1},{"LL",1},{"n1",48},{"rin",0.08},{"am",0},{"av",0},{"ashape",0},{"tlim",1.3},{"TLeV",1.5},{"mbarL",60},{"reflect",0},{"stopr",1.6},{"dth",1.0},{"half",0},{"a",-1},
     {"target",0},{"marg",0.06},{"h0",0.03},{"Mcap",0},{"chirp",0},{"rs",2},{"ent",1}};
  S={{"load",""},{"dump",""},{"out","out"},{"snap",""},{"pat",""}};
  for(int i=1;i<ac;i++){string s=av[i];size_t e=s.find('=');string k=s.substr(0,e),v=s.substr(e+1);if(S.count(k))S[k]=v;else if(P.count(k))P[k]=atof(v.c_str());else{fprintf(stderr,"unknown %s\n",k.c_str());return 2;}}
  g_ent=g("ent");bool target=g("target")>0;cone=g("cone")>0;gam=g("gam");nr=g("nr");nt=g("nt");np=cone?1:nt;R N=g("N");n1=g("n1");if(g("shell")>0&&!target)nt=np=1,cone=true;
  R a;if(cone)a=acos(1-2/N);else{a=sqrt(PI/N);for(int q=0;q<50;q++)a=PI/N/sin(a);} if(g("a")>0)a=g("a");
  sx=nr+2*G;sy=nt+2*G;ntot=sx*sy*(cone?1:np+2*G);
  rf.resize(nr+1);th.resize(nt+2*G+1);ph.resize(np+1);
  R t0=cone?0:PI/2-a;for(int j=-G;j<=nt+G;j++)th[j+G]=t0+a*j/nt;for(int k=0;k<=np;k++)ph[k]=cone?0:a*k/np;
  auto TF=[&](int j){return th[j+G];};
  vector<R> dO(nt),sf(nt+1),Tc(nt);R dphi=cone?2*PI:a/np;for(int j=0;j<nt;j++){dO[j]=(cos(TF(j))-cos(TF(j+1)))*dphi;Tc[j]=.5*(TF(j)+TF(j+1));}
  for(int j=0;j<=nt;j++)sf[j]=fabs(sin(TF(j)));
  Fld W,W0;W.init();R v0=g("v0"),cs0=v0/g("M"),Rw=g("Rw"),Lj=g("Lj"),rj=g("rj")>0?g("rj"):g("fr")*Rw*(cone?sin(a):a);
  R ve=g("vexp")*cs0,rrec=g("rrec");ix1=target?1:0;R ccap=g("Mcap")>0?v0/g("Mcap"):0,chirp=g("chirp"),Pin=0,Pinpk=0,tpk=0;
  vector<R> wf(nr+1);R tlim;R cellOm=0;for(int j=0;j<nt;j++)cellOm+=dO[j]*np;
  if(!target){ // ---------------------------------------------------------------- jets
    R marg=.05*Lj+2;R lo=Rw-marg,hi=Rw+Lj+marg;if(g("smooth")>0){lo=Rw-Lj;hi=Rw+2*Lj;}
    for(int i=0;i<=nr;i++)rf[i]=lo+(hi-lo)*i/nr;
    R rho0=g("shell")>0?1:g("mass")/N/(PI*rj*rj*Lj),m=0;int ss=4;
    for(int pass=0;pass<2;pass++){m=0;
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){R s=0;
      for(int p=0;p<ss;p++)for(int q=0;q<ss;q++)for(int c=0;c<(cone?1:ss);c++){R r=rf[i]+(rf[i+1]-rf[i])*(p+.5)/ss,t=TF(j)+a/nt*(q+.5)/ss,f=cone?0:ph[k]+a/np*(c+.5)/ss;
        R x,per;if(cone){x=r*cos(t);per=r*sin(t);}else{x=r*sin(t)*cos(f);R y=r*sin(t)*sin(f),z=r*cos(t);per=sqrt(y*y+z*z);}
        if(g("shell")>0)s+=(r>Rw&&r<Rw+Lj);
        else if(g("smooth")>0){R X=(x-Rw-Lj/2)/(Lj/2);s+=exp(-X*X*log(2.)-per*per/rj/rj);}
        else s+=(x>Rw&&x<Rw+Lj&&per<rj);}
      s/=ss*ss*(cone?1:ss);R rr=rho0*s;R V=(pow(rf[i+1],3)-pow(rf[i],3))/3*dO[j];m+=rr*V;
      R*w=W.c(I(i,j,k));R t=Tc[j],f=cone?0:.5*(ph[k]+ph[k+1]);w[D]=max(rr,rho0*g("vac"));w[FF]=0;
      if(g("shell")>0){w[VR]=-v0;w[VT]=w[VP]=0;}else if(cone){w[VR]=-v0*cos(t);w[VT]=v0*sin(t);w[VP]=0;}else{w[VR]=-v0*sin(t)*cos(f);w[VT]=-v0*cos(t)*cos(f);w[VP]=v0*sin(f);}
      {R f=1+chirp*(.5*(rf[i]+rf[i+1])-Rw-.5*Lj)/Lj;w[VR]*=f;w[VT]*=f;w[VP]*=f;}
      w[PR]=w[D]*cs0*cs0/gam;w[KS]=w[PR]/pow(w[D],gam);}
      rho0*=g("mass")*cellOm/(4*PI)/m;} // normalise the mass in the sector exactly
    dfl=rho0*g("vac")*1e-4;pfl=dfl*cs0*cs0/gam*1e-3;tlim=g("tmax")>0?g("tmax"):(Rw+2*Lj)/v0*1.6;
    fprintf(stderr,"a=%.4f rj=%.3f rho0=%.4e g/cc M=%.1f cells %dx%dx%d\n",a,rj,rho0,g("M"),nr,nt,np);
  }else{ // ---------------------------------------------------------------------- target
    R RT=g("RT"),LL=g("LL"),pT=g("rhoT")*2*g("TTeV")*1.602177e-19/(2.5141*1.66054e-24)*1e-5*g("pmagf"); // J/cc -> Mbar
    vector<R> dr;vector<R> dw;int dn=0;R hi0=RT+LL*1.02;
    if(S["load"].size()){FILE*f=fopen(S["load"].c_str(),"rb");R h[6];if(!f||fread(h,8,6,f)!=6||(int)h[1]!=nt||(int)h[2]!=np){fprintf(stderr,"bad dump\n");return 2;}dn=h[0];dr.resize(dn+1);dw.resize((size_t)dn*nt*np*NV);
      if(fread(&dr[0],8,dn+1,f)!=(size_t)dn+1||fread(&dw[0],8,dw.size(),f)!=dw.size())return 2;fclose(f);hi0=dr[dn];}
    for(int i=0;i<=n1;i++)rf[i]=RT*(g("rin")+(1-g("rin"))*i/n1);geomesh(RT,hi0,nr-n1,g("h0")*RT,&rf[n1]);
    R mL=g("mass"),V=4*PI/3*(pow(RT+LL,3)-pow(RT,3)),rhoL=mL/V;vector<R> pm(nt*np,0),pv(nt*np,0);
    if(S["pat"].size()){FILE*f=fopen(S["pat"].c_str(),"r");for(int q=0;q<nt*np;q++)if(fscanf(f,"%lf %lf",&pm[q],&pv[q])!=2){fprintf(stderr,"bad pattern\n");return 2;}fclose(f);}
    R cL=sqrt(gam*g("TLeV")*1.602177e-12/(g("mbarL")*1.66054e-24))*1e-6; // cm/us
    if(g("TLeV")<0)cL=v0/g("M");
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){R*w=W.c(I(i,j,k));R c=.5*(rf[i]+rf[i+1]);w[VT]=w[VP]=0;
      if(i<n1){w[D]=g("rhoT");w[VR]=0;w[PR]=pT;w[FF]=1;}
      else{bool in=c<RT+LL;w[D]=in?rhoL*(1+g("am")*pm[j+nt*k]):rhoL*1e-5;w[VR]=-v0*(1+g("av")*pv[j+nt*k]);w[PR]=w[D]*cL*cL/gam;w[FF]=0;}
      w[KS]=w[PR]/pow(w[D],gam);
      if(dn&&i>=n1){R m=0,e=0,p[3]={0,0,0},V=0;for(int q=0;q<dn;q++){R lo=max(dr[q],rf[i]),hi=min(dr[q+1],rf[i+1]);if(i==n1&&q==0)lo=rf[i];if(hi<=lo)continue;R v=pow(hi,3)-pow(lo,3);R*s=&dw[(size_t)NV*(q+dn*(j+(size_t)nt*k))];
          V+=v;m+=v*s[D];e+=v*s[PR];for(int c=0;c<3;c++)p[c]+=v*s[D]*s[VR+c];}
        w[D]=m/V;for(int c=0;c<3;c++)w[VR+c]=p[c]/m;w[PR]=e/V;w[KS]=w[PR]/pow(w[D],gam);}}
    dfl=1e-9;pfl=1e-14;tlim=g("tlim");}
  W0=W;vector<R> Q0(ntot*7),Q1(ntot*7),RHS(ntot*7);
  recM.assign(nt*np,0);recI=recMt=recMt2=recK=recM;
  string out=S["out"];FILE*ts=fopen((out+"_ts.txt").c_str(),"w");
  if(target)fprintf(ts,"# t_us Yn Rmean_cm rms_dR_over_R Tmass_eV Pmean_Mbar Pmax Ekin_fuel Etot_1e5J\n");
  else fprintf(ts,"# t_us Mflux_mean Pram_mean Pram_rms_rel Pram_min Pram_max cum_mass_frac r_mass_mean r_mass_rms Pin_Mbar\n");
  R t=0,Mthru=0,Mtot0=0,E0=0,Yn=0,Rmin=1e9,rmsAt=0,PmeanMax=0,nextts=0,Tstag=0,tst=0,rmsMaxR=0;long step=0;bool snapd=false;
  auto toQ=[&](Fld&W,vector<R>&Q,vector<R>&r){
    #pragma omp parallel for collapse(2) schedule(static)
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){R V=(pow(r[i+1],3)-pow(r[i],3))/3*dO[j];size_t q=I(i,j,k);R*w=W.c(q),*u=&Q[7*q];
      u[0]=w[D]*V;u[1]=u[0]*w[VR];u[2]=u[0]*w[VT];u[3]=u[0]*w[VP];u[4]=V*w[PR]/(gam-1)+.5*u[0]*(w[VR]*w[VR]+w[VT]*w[VT]+w[VP]*w[VP]);u[5]=u[0]*w[KS];u[6]=u[0]*w[FF];}};
  vector<char> shock(ntot,0);vector<R> sm(nr),sv(nr);
  // radii and velocities of the outer/inner mass edges (fraction 1e-4 of the mass on the mesh)
  auto edges=[&](int i0,R&ri,R&vi,R&ro,R&vo){
    #pragma omp parallel for schedule(static)
    for(int i=i0;i<nr;i++){R m=0,u=0;for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R*w=W.c(I(i,j,k));R d=w[D]*(1-w[FF])*dO[j];m+=d;u+=d*w[VR];}sm[i]=m*(pow(rf[i+1],3)-pow(rf[i],3));sv[i]=u/max(m,1e-300);}
    R tot=0;for(int i=i0;i<nr;i++)tot+=sm[i];R c=0;int i=i0;for(;i<nr-1;i++){c+=sm[i];if(c>1e-4*tot)break;}ri=rf[i];vi=sv[i];
    c=0;for(i=nr-1;i>i0;i--){c+=sm[i];if(c>1e-4*tot)break;}ro=rf[i+1];vo=sv[i];};
  while(t<tlim){
    bc(W); // ---- grid velocity
    R ri,vi,ro,vo;edges(target?n1:0,ri,vi,ro,vo);vector<R> rstar;
    if(!target){R lo=rf[0],hi=rf[nr],sp=max(ro-ri,1.),tau=.1*sp/v0,mg=g("marg")*sp+.3;
      R wl=vi+(ri-mg-lo)/tau,wh=vo+(ro+mg-hi)/tau;wl=min(max(wl,-2*v0),v0);wh=min(max(wh,-2*v0),2*v0);
      if(lo<=rrec*1.0000001)wl=0;if(hi<rrec+10)wh=max(wh,0.);
      for(int i=0;i<=nr;i++)wf[i]=wl+(wh-wl)*(rf[i]-lo)/(hi-lo);}
    else{ // interface face follows the mean fuel-liner boundary; outer face follows the liner edge
      R wi=0,A=0;for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R*l=W.c(I(n1-1,j,k)),*q=W.c(I(n1,j,k));wi+=dO[j]*(sqrt(l[D])*l[VR]+sqrt(q[D])*q[VR])/(sqrt(l[D])+sqrt(q[D]));A+=dO[j];}
      wi/=A;R fv=0,fm=0;for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){R*w=W.c(I(i,j,k));fv+=w[FF]*(pow(rf[i+1],3)-pow(rf[i],3))*dO[j];}
      fm=cbrt(fv/A+pow(rf[0],3));wi+=.3*(fm-rf[n1])/(0.02*rf[n1])*min(1.,.05*fabs(wi)+.02);
      R sp=max(ro-rf[n1],.05*rf[n1]),wo=vo+(ro+g("marg")*sp-rf[nr])/(.1*sp/v0);wo=min(max(wo,-2*v0),2*v0);if(rf[nr]-rf[n1]<.25*rf[n1])wo=max(wo,wi);
      R ee=1e-3*rf[n1]/(fabs(wi)+v0);rstar.resize(nr-n1+1);geomesh(rf[n1]+wi*ee,rf[nr]+wo*ee,nr-n1,g("h0")*(rf[n1]+wi*ee),&rstar[0]);
      for(int i=0;i<=nr;i++)wf[i]=i<=n1?wi*rf[i]/rf[n1]:(rstar[i-n1]-rf[i])/ee;}
    R dti=0;
    #pragma omp parallel for collapse(2) schedule(static) reduction(max:dti)
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){size_t q=I(i,j,k);R*w=W.c(q);R c=sqrt(gam*w[PR]/w[D]),r=.5*(rf[i]+rf[i+1]);
      R s=(fabs(w[VR]-.5*(wf[i]+wf[i+1]))+c)/(rf[i+1]-rf[i]);if(nt>1)s+=(fabs(w[VT])+c)/(r*a/nt);if(!cone)s+=(fabs(w[VP])+c)/(r*sin(Tc[j])*a/np);dti=max(dti,s);}
    R dt=g("cfl")/dti;dt=min(dt,tlim-t);if(!target){R lo=rf[0];if(lo>rrec&&lo+wf[0]*dt<rrec)dt=(rrec-lo)/wf[0];}
    else dt=min(dt,.004);
    dt=max(dt,1e-12); rfn=rf;for(int i=0;i<=nr;i++)rfn[i]=rf[i]+dt*wf[i]; if(!target&&fabs(rfn[0]-rrec)<1e-9)rfn[0]=rrec;
    // shock flag: converging flow with a pressure jump
    #pragma omp parallel for collapse(2) schedule(static)
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){size_t q=I(i,j,k);size_t st[3]={1,sx,sx*sy};bool s=false;
      for(int d=0;d<(cone?(nt>1?2:1):3);d++){R*l=W.c(q-st[d]),*r=W.c(q+st[d]);R jump=fabs(r[PR]-l[PR])/min(r[PR],l[PR]);if(jump>.33&&r[VR+d]-l[VR+d]<0&&fabs(r[VR+d]-l[VR+d])>.1*sqrt(gam*W.c(q)[PR]/W.c(q)[D]))s=true;}
      shock[q]=s;}
    toQ(W,Q0,rf);Q1=Q0;R massrate=0;vector<R> FM(nt*np,0);
    for(int stage=0;stage<2;stage++){ if(stage)bc(W);
      vector<R>&r=rf; // geometry at mid-step; swept volume exact
      fill(RHS.begin(),RHS.end(),0);
      #pragma omp parallel for collapse(2) schedule(static)
      for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R L[NV],Q[NV],F[7],pf;
        for(int i=0;i<=nr;i++){size_t q=I(i,j,k);R*m2=W.c(q-2),*m1=W.c(q-1),*c=W.c(q),*p1=W.c(q+1);
          for(int v=0;v<NV;v++){L[v]=m1[v]+.5*lim(m1[v]-m2[v],c[v]-m1[v]);Q[v]=c[v]-.5*lim(c[v]-m1[v],p1[v]-c[v]);}
          L[D]=max(L[D],dfl);Q[D]=max(Q[D],dfl);L[PR]=max(L[PR],pfl);Q[PR]=max(Q[PR],pfl);
          R rm=.5*(r[i]+rfn[i]),A=rm*rm,w=(pow(rfn[i],3)-pow(r[i],3))/(3*dt*A);hllc(L,Q,VR,w,F,pf);A*=dO[j];
          R*qa=&RHS[7*(q-1)],*qb=&RHS[7*q];
          if(i>0){for(int v=0;v<7;v++)qa[v]-=F[v]*A;qa[1]-=A*(pf-W.c(q-1)[PR]);} // p minus cell p: geometric source cancels exactly
          if(i<nr){for(int v=0;v<7;v++)qb[v]+=F[v]*A;qb[1]+=A*(pf-c[PR]);}
          if(i==0&&!ix1){FM[j+nt*k]+=.5*(-F[0]);}
        }}
      if(nt>1){
      #pragma omp parallel for schedule(static)
      for(int k=0;k<np;k++){R L[NV],Q[NV],F[7],pf;for(int j=0;j<=nt;j++)for(int i=0;i<nr;i++){size_t q=I(i,j,k);R*m2=W.c(q-2*sx),*m1=W.c(q-sx),*c=W.c(q),*p1=W.c(q+sx);
          for(int v=0;v<NV;v++){L[v]=m1[v]+.5*lim(m1[v]-m2[v],c[v]-m1[v]);Q[v]=c[v]-.5*lim(c[v]-m1[v],p1[v]-c[v]);}
          L[D]=max(L[D],dfl);Q[D]=max(Q[D],dfl);L[PR]=max(L[PR],pfl);Q[PR]=max(Q[PR],pfl);
          hllc(L,Q,VT,0,F,pf);R ra=.5*(r[i]+rfn[i]),rb=.5*(r[i+1]+rfn[i+1]),A=.5*(rb*rb-ra*ra)*sf[j]*dphi;
          if(j>0){R*u=&RHS[7*(q-sx)];for(int v=0;v<7;v++)u[v]-=F[v]*A;u[2]-=A*(pf-m1[PR]);}
          if(j<nt){R*u=&RHS[7*q];for(int v=0;v<7;v++)u[v]+=F[v]*A;u[2]+=A*(pf-c[PR]);}}}}
      if(!cone){size_t sz=sx*sy;
      #pragma omp parallel for schedule(static)
      for(int j=0;j<nt;j++){R L[NV],Q[NV],F[7],pf;R dth=a/nt;for(int k=0;k<=np;k++)for(int i=0;i<nr;i++){size_t q=I(i,j,k);R*m2=W.c(q-2*sz),*m1=W.c(q-sz),*c=W.c(q),*p1=W.c(q+sz);
          for(int v=0;v<NV;v++){L[v]=m1[v]+.5*lim(m1[v]-m2[v],c[v]-m1[v]);Q[v]=c[v]-.5*lim(c[v]-m1[v],p1[v]-c[v]);}
          L[D]=max(L[D],dfl);Q[D]=max(Q[D],dfl);L[PR]=max(L[PR],pfl);Q[PR]=max(Q[PR],pfl);
          hllc(L,Q,VP,0,F,pf);R ra=.5*(r[i]+rfn[i]),rb=.5*(r[i+1]+rfn[i+1]),A=.5*(rb*rb-ra*ra)*dth;
          if(k>0){R*u=&RHS[7*(q-sz)];for(int v=0;v<7;v++)u[v]-=F[v]*A;u[3]-=A*(pf-m1[PR]);}
          if(k<np){R*u=&RHS[7*q];for(int v=0;v<7;v++)u[v]+=F[v]*A;u[3]+=A*(pf-c[PR]);}}}}
      // geometric sources (pressure part already cancelled) and the update
      #pragma omp parallel for collapse(2) schedule(static) reduction(+:nfloor)
      for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){size_t q=I(i,j,k);R*w=W.c(q),*u=&RHS[7*q];R ra=.5*(r[i]+rfn[i]),rb=.5*(r[i+1]+rfn[i+1]);
          R V=(pow(rb,3)-pow(ra,3))/3*dO[j],ir=1.5*(rb*rb-ra*ra)/(pow(rb,3)-pow(ra,3)),ct=cos(Tc[j])/sin(Tc[j]);
          u[1]+=V*w[D]*(w[VT]*w[VT]+w[VP]*w[VP])*ir;u[2]+=V*w[D]*(-w[VR]*w[VT]+w[VP]*w[VP]*ct)*ir;u[3]+=V*w[D]*(-w[VR]*w[VP]-w[VT]*w[VP]*ct)*ir;
          R*b=&Q1[7*q],*z=&Q0[7*q];if(stage==0)for(int v=0;v<7;v++)b[v]=z[v]+dt*u[v];else for(int v=0;v<7;v++)b[v]=.5*(z[v]+b[v]+dt*u[v]);
          R Vn=(pow(rfn[i+1],3)-pow(rfn[i],3))/3*dO[j];
          R d=b[0]/Vn;if(!(d>dfl)){d=dfl;b[0]=d*Vn;b[1]=b[2]=b[3]=0;b[4]=pfl/(gam-1)*Vn;b[5]=b[0]*pfl/pow(d,gam);b[6]=0;nfloor++;}
          w[D]=d;w[VR]=b[1]/b[0];w[VT]=b[2]/b[0];w[VP]=b[3]/b[0];R ke=.5*b[0]*(w[VR]*w[VR]+w[VT]*w[VT]+w[VP]*w[VP]);
          R pE=(b[4]-ke)/Vn*(gam-1),pK=b[5]/b[0]*pow(d,gam);R p=g_ent<1?(pE>0?pE:pK):shock[q]?max(pE,pK):((pE>0&&ke<5*(b[4]-ke))?pE:pK);p=max(p,pfl);
          if(ccap>0&&!target)p=min(p,max(pfl,d*ccap*ccap));w[PR]=p;w[KS]=p/pow(d,gam);w[FF]=min(1.,max(0.,b[6]/b[0]));b[4]=ke+p*Vn/(gam-1);b[5]=b[0]*w[KS];}
    }
    rf=rfn;t+=dt;step++;
    if(!target&&g("ix1")>0&&rf[0]<=rrec*1.0000001){ix1=1;R a=0,b=0,rs=g("rs");for(int i=0;i<nr&&rf[i]<rs;i++){R dv=pow(min(rf[i+1],rs),3)-pow(rf[i],3);for(int k=0;k<np;k++)for(int j=0;j<nt;j++){a+=dv*dO[j]*W.c(I(i,j,k))[PR];b+=dv*dO[j];}}Pin=a/b;if(Pin>Pinpk)Pinpk=Pin,tpk=t;if(t>tpk+1&&Pin<.5*Pinpk)break;}
    if(!target){ // ---- recorder at r_lo == rrec
      R m=0,pm=0,p2=0,pmn=1e99,pmx=0,O=0;for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R*w=W.c(I(0,j,k));R f=FM[j+nt*k];if(rf[0]>rrec*1.0000001||ix1)f=0;R v=-w[VR],pr=w[D]*v*v;int q=j+nt*k;
          recM[q]+=f*dt;recI[q]+=f*v*dt;recMt[q]+=f*dt*t;recMt2[q]+=f*dt*t*t;recK[q]+=.5*f*v*v*dt;
          m+=f*dO[j];pm+=pr*dO[j];p2+=pr*pr*dO[j];O+=dO[j];pmn=min(pmn,pr);pmx=max(pmx,pr);}
      pm/=O;p2/=O;Mthru+=m*dt*rrec*rrec;
      if(S["dump"].size()&&rf[0]<=rrec*1.0000001){FILE*f=fopen(S["dump"].c_str(),"wb");R h[6]={(R)nr,(R)nt,(R)np,a,gam,t};fwrite(h,8,6,f);fwrite(&rf[0],8,nr+1,f);for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++)fwrite(W.c(I(i,j,k)),8,NV,f);fclose(f);S["dump"]="";}
      R ms=0,mr=0,mr2=0;if(t>=nextts){for(int k=0;k<np;k++)for(int j=0;j<nt;j++)for(int i=0;i<nr;i++){R V=(pow(rf[i+1],3)-pow(rf[i],3))/3*dO[j],c=.5*(rf[i]+rf[i+1]),d=W.c(I(i,j,k))[D]*V;ms+=d;mr+=d*c;mr2+=d*c*c;}
        if(Mtot0==0)Mtot0=ms;fprintf(ts,"%.5f %.5e %.5e %.4f %.4e %.4e %.5f %.4f %.4f %.4e\n",t,m/O,pm,sqrt(max(p2/pm/pm-1,0.)),pmn,pmx,Mthru/Mtot0,mr/ms,sqrt(max(mr2/ms-mr*mr/ms/ms,0.)),Pin);nextts=t+tlim/1500;}
      // snapshot of the angle-averaged liner when its front (0.5% of mass) is at rrec
      if(!snapd&&Mthru>.005*Mtot0){snapd=true;FILE*f=fopen((out+"_prof.txt").c_str(),"w");fprintf(f,"# r_in r_out mass_in_4pi_g u_cm_us csound_cm_us rms_rho_rel t=%.5f\n",t);
        for(int i=0;i<nr;i++){R mm=0,mu=0,mp=0,d2=0,dd=0;for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R*w=W.c(I(i,j,k));dd+=w[D]*dO[j];d2+=w[D]*w[D]*dO[j];mu+=w[D]*w[VR]*dO[j];mp+=w[PR]*dO[j];}
          mm=dd/O*4*PI/3*(pow(rf[i+1],3)-pow(rf[i],3));fprintf(f,"%.5f %.5f %.6e %.5f %.5f %.4f\n",rf[i],rf[i+1],mm,mu/dd,sqrt(gam*mp/dd),sqrt(max(d2/O/(dd*dd/O/O)-1,0.)));}fclose(f);
        // line-integrated density over the liner, per angle (areal uniformity before convergence onto the target)
        f=fopen((out+"_areal.txt").c_str(),"w");for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R s=0;for(int i=0;i<nr;i++)s+=W.c(I(i,j,k))[D]*(rf[i+1]-rf[i]);fprintf(f,"%.5f %.5f %.6e\n",Tc[j],cone?0:.5*(ph[k]+ph[k+1]),s);}fclose(f);}
      if(Mthru>g("stopfrac")*Mtot0&&Mtot0>0)break;
      

    }else{ // ---- fuel diagnostics
      R m=0,pT=0,V=0,pmx=0,y=0,ke=0,Et=0,O=0,Rm=0,R2=0;
      #pragma omp parallel for collapse(2) schedule(static) reduction(+:m,pT,V,y,ke,Et,O,Rm,R2) reduction(max:pmx)
      for(int k=0;k<np;k++)for(int j=0;j<nt;j++){R col=pow(rf[0],3);for(int i=0;i<nr;i++){R*w=W.c(I(i,j,k));R dv=(pow(rf[i+1],3)-pow(rf[i],3))/3*dO[j];
          Et+=dv*(w[PR]/(gam-1)+.5*w[D]*(w[VR]*w[VR]+w[VT]*w[VT]+w[VP]*w[VP]));R f=w[FF];if(f<1e-4)continue;col+=f*(pow(rf[i+1],3)-pow(rf[i],3));
          // fuel volume fraction ~ scalar for these diagnostics; T from total particle pressure (Ti=Te), magnetic share removed
          R d=w[D]*f,T=w[PR]/g("pmagf")*1e5*2.5141*1.66054e-24/(2*w[D]*1.602177e-19)*1e-3; // keV
          m+=d*dv;pT+=w[PR]*f*dv;V+=f*dv;ke+=.5*d*dv*(w[VR]*w[VR]+w[VT]*w[VT]+w[VP]*w[VP]);if(f>.5)pmx=max(pmx,w[PR]);
          if(T>.2){R TT=min(T,100.),th=TT/(1-TT*(1.51361e-2+TT*(4.60643e-3-1.0675e-4*TT))/(1+TT*(7.51886e-2+TT*(1.35e-2+1.366e-5*TT)))),xi=pow(34.3827*34.3827/(4*th),1./3);
            R sv=1.17302e-9*th*sqrt(xi/(1124656*TT*TT*TT))*exp(-3*xi),n=d/(2.5141*1.66054e-24);y+=.25*n*n*sv*dv*1e-6;}}
        R rr=cbrt(col);O+=dO[j];Rm+=rr*dO[j];R2+=rr*rr*dO[j];}
      Rm/=O;R2/=O;R rms=sqrt(max(R2-Rm*Rm,0.))/Rm,sc=4*PI/O;Yn+=y*dt*sc;R Tm=pT/m/g("pmagf")*1e5*2.5141*1.66054e-24/(2*1.602177e-19);
      if(E0==0)E0=Et;if(Rm<Rmin){Rmin=Rm;rmsAt=rms;Tstag=Tm;tst=t;}PmeanMax=max(PmeanMax,pT/V);rmsMaxR=max(rmsMaxR,rms);
      if(t>=nextts){fprintf(ts,"%.6f %.5e %.5f %.5f %.2f %.5e %.5e %.4e %.6f\n",t,Yn,Rm,rms,Tm,pT/V,pmx,ke*sc,Et*sc);nextts=t+(Rm<1?2e-4:2e-3);}
      if(Rm>g("stopr")*Rmin&&Rm<3&&t>tst+.005)break;}
    if(!(dt>1e-11)||t!=t){fprintf(stderr,"dt collapse t=%g step=%ld\n",t,step);return 1;}
    if(step%5000==0)fprintf(stderr,"step %ld t=%.4f dt=%.2e r=%.3f..%.3f floors %ld\n",step,t,dt,rf[0],rf[nr],nfloor);
  }
  fclose(ts);
  if(!target){FILE*f=fopen((out+"_rec.txt").c_str(),"w");R O=0,mM=0,mI=0,mK=0,m1=0,m2=0;
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++){int q=j+nt*k;O+=dO[j];mM+=recM[q]*dO[j];mI+=recI[q]*dO[j];mK+=recK[q]*dO[j];m1+=recMt[q]*dO[j];m2+=recMt2[q]*dO[j];}
    R tb=m1/mM,sg=sqrt(max(m2/mM-tb*tb,0.));mM/=O;mI/=O;mK/=O;R sM=0,sI=0,sT=0,xI=0,nI=1e99;
    fprintf(f,"# theta phi dOmega M I K tbar\n");
    for(int k=0;k<np;k++)for(int j=0;j<nt;j++){int q=j+nt*k;R tq=recM[q]>0?recMt[q]/recM[q]:tb;sM+=dO[j]*pow(recM[q]/mM-1,2);sI+=dO[j]*pow(recI[q]/mI-1,2);sT+=dO[j]*recM[q]/mM*pow(tq-tb,2);xI=max(xI,recI[q]/mI);nI=min(nI,recI[q]/mI);
      fprintf(f,"%.6f %.6f %.6e %.6e %.6e %.6e %.6f\n",Tc[j],cone?0:.5*(ph[k]+ph[k+1]),dO[j],recM[q],recI[q],recK[q],tq);}fclose(f);
    printf("N=%g a=%.4f rj=%.3f M0=%.1f gam=%.3f mass_rms=%.4f impulse_rms=%.4f impulse_max=%.3f impulse_min=%.3f vbar=%.3f KE_frac=%.4f thick_fwhm_cm=%.3f skew_rms_cm=%.3f mass_frac=%.4f Ppk_rs_Mbar=%.4e tpk=%.3f steps=%ld floors=%ld\n",
      N,a,rj,g("M"),gam,sqrt(sM/O),sqrt(sI/O),xI,nI,mI/mM,2*mK/mM/(v0*v0),2.3548*sg*v0,sqrt(sT/O)*v0,Mthru/Mtot0,Pinpk,tpk,step,nfloor);
  }else printf("a=%.4f Yn=%.5e Rmin=%.5f CR=%.3f rms_stag=%.4f rms_max=%.4f Tstag_eV=%.1f Pmean_max=%.2f tstag=%.5f steps=%ld floors=%ld\n",a,Yn,Rmin,g("RT")/Rmin,rmsAt,rmsMaxR,Tstag,PmeanMax,tst,step,nfloor);
}
