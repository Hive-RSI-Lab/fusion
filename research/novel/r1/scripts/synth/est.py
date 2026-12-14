import math
# SFS Z-pinch at Shumlak 2 MA point: alpha axial drift vs column length
va=math.sqrt(2*3.5e6*1.602e-19/6.64e-27)
print("v_alpha m/s",va)
tau_s=0.78e-6
for frac in (0.3,0.5,0.7):
    vz=frac*va
    print("drift frac",frac,"L for transit=tau_s:",vz*tau_s,"m; transit at L=0.75:",0.75/vz*1e6,"us")
# flow end loss: v=0.1 vA, vA from crit (2.21e6 m/s) -> 2.2e5 m/s
for L in (0.75,3,5):
    print("L",L,"tau_flow at 0.1vA (us):",L/2.21e5*1e6)
# field energy per length L=(mu0/2pi) ln(b/a): b/a 400
mu0=4e-7*math.pi
for L in (0.75,3,5):
    Lind=mu0/(2*math.pi)*math.log(400)*L
    print("L",L,"Lind nH",Lind*1e9,"Emag MJ at 2MA",0.5*Lind*4e12/1e6, "Pfus TW",3.12*L/0.75, "ramp V over 1us (MV)", Lind*2e6/1e-6/1e6)
# centrifugal garage bench CIV
mD=3.344e-27
civ=math.sqrt(2*13.6*1.602e-19*1/ (mD/2) /2) # per-atom? use crit value
print("CIV D (critic) 3.6e4 m/s; E_rot per D at CIV eV", 0.5*mD*3.6e4**2/1.602e-19)
