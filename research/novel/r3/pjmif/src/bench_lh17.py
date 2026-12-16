"""Score the LH17 re-implementation on LH17 Tables II and III (8 cases)."""
import subprocess,sys,os,math
X=os.environ.get("LH17_BIN") or os.path.join(os.environ.get("TMPDIR","/var/tmp"),"a8917-r3-pjmif","lh17")
def run(**k):
    o=subprocess.run([X]+[f"{a}={b}" for a,b in k.items()],capture_output=True,text=True,timeout=300).stdout
    d=dict(t.split("=") for t in o.split()); return {a:(float(b) if a!="error" else b) for a,b in d.items()}
PUB={ # name: (inputs, CRmax, Timax keV, Pmax Mbar, gain) as printed in LH17 Tables II/III
"2a":(dict(),12.5,20.8,1330,22.0),"2b no alphas":(dict(alpha=0),28.0,3.99,676,0.577),"2c Bohm-like":(dict(bohm=1),23.7,3.94,622,0.84),
"2d end loss x2":(dict(_f=2),14.5,4.98,725,2.41),"2e liner 2x thick":(dict(LL=2,rhoL=0.03517),17.9,2.88,107,0.100),
"2f 2x thick, half fuel":(dict(LL=2,rhoL=0.03517,rhoT=3e-5,B=7.64),20.7,4.55,158,0.276),
"2g liner 4x hotter":(dict(TL=6),12.0,4.31,330,0.867),"2h argon liner":(dict(muL=39.948,ZL=18),12.3,6.32,542,3.33)}
def score(show=False,fend=0.005,**base):
    tot=0;rows=[]
    for n,(k,cr,ti,p,G) in PUB.items():
        k=dict(k);f=k.pop("_f",1);r=run(fend=fend*f,**base,**k)
        rows.append(dict(case=n,CR_pub=cr,CR=r["CR"],Ti_pub=ti,Ti=r["Ti_max_keV"],P_pub=p,P=r["Pmax_Mbar"],gain_pub=G,gain=r["gain"]))
        tot+=math.log(r["gain"]/G)**2
    return math.sqrt(tot/len(PUB)),rows
if __name__=="__main__":
    for b in (dict(fend=.005),dict(fend=.0025),dict(fend=.005,bfx=1.9),dict(fend=.005,brx=.85),dict(fend=.0025,brx=.85),dict(fend=.0025,bfx=1.9),dict(fend=.0025,brx=.9),dict(fend=.0025,bfx=1.3),dict(fend=.003,brx=.85),dict(fend=.0035,brx=.8)):
        s,r=score(**b);print(b,"rms ln gain %.3f"%s,[ "%.3g/%.3g"%(x["gain"],x["gain_pub"]) for x in r])
