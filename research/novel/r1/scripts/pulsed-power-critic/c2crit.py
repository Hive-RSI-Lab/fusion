"""Critic: C2 HTS store + SiC opening switch. Conduction loss of a warm switch carrying store current."""
import numpy as np
mu0=4e-7*np.pi
I=2e6; Vl=40e3; Es=24e6; Ep=2.4e6; B=10.; R=1.0
# store geometry at 10 T, R=1 m
u=B**2/(2*mu0); vol=Es/u; h=vol/(np.pi*R**2); NI=B*h/mu0; turns=NI/I
Ls=2*Es/I**2
print(f"u={u/1e6:.1f} MJ/m3 vol={vol:.2f} m3 h={h:.2f} m NI={NI/1e6:.2f} MA-t -> {turns:.2f} turns at 2 MA; Ls={Ls*1e6:.1f} uH; aspect h/2R={h/2/R:.2f}")
print(f"parallel 4 mm tapes at Ic=0.4 kA to carry 2 MA: {I/400:.0f}")
# SiC bank (proposer: 20000 par x 18 ser, G2R120MT33J 3.3 kV, 120 mOhm [M Kelp ref.21 title])
for Rds in (0.12,0.20):   # 25 C nominal; hot-die value assumed [N]
    npar=I/100; nser=Vl/2.2e3; Rsw=nser*Rds/npar
    P=I**2*Rsw
    print(f"Rds={Rds}: ndev={npar*nser:.2e} Rsw={Rsw*1e6:.1f} uOhm P_cond={P/1e6:.0f} MW  store L/R={Ls/Rsw*1e3:.0f} ms")
    for f in (1,10):
        print(f"   at {f} Hz average throughput {Ep*f/1e6:.1f} MW -> conduction/throughput = {P/(Ep*f):.0f}x (if the switch carries the store current continuously)")
    for win in (1e-4,1e-3,1e-2):
        print(f"   only during a {win*1e3:.1f} ms commutation window: {P*win/1e6:.3f} MJ/shot = {P*win/Ep*100:.1f}% of shot")
print("general: P_cond/P_peak = V_drop/V_block =", f"{100*0.12/2200:.2f}-{100*0.20/2200:.2f}% of {I*Vl/1e9:.0f} GW")
# current leads 2 MA, assumed 2-5 W/kA heat at the cold stage (HTS leads, assumption [N]) and 30-60 W/W
for wpk in (2,5):
    for cop in (30,60):
        print(f"leads {wpk} W/kA x {cop} W/W: {I/1e3*wpk*cop/1e6:.2f} MW wall-plug")
# AC loss cross-check: strip in perpendicular field, Q/len ~ Ic*w*dB per cycle (full penetration, order unity)
Ltape=24e3; Ic=400; w=4e-3; dB=0.51
for fperp in (0.02,0.1,0.3,1.0):
    Q=Ic*w*dB*Ltape*fperp
    print(f"AC loss fperp={fperp}: {Q/1e3:.1f} kJ at 20 K -> {Q*30/Ep*100:.1f}-{Q*60/Ep*100:.1f}% of shot wall-plug")
# switch cost vs capacitor
ndev=3.6e5
for c in (20,60):
    print(f"switch capex {ndev*c/1e6:.1f} M$ = {ndev*c/Ep:.1f} $/J per shot (x2 with recovery path)")
# bench: 4 mH, 70 A through one G2R120MT33J
Lb=4e-3; Ib=70
print(f"bench: P_cond={Ib**2*0.12:.0f} W, L/R={Lb/0.12*1e3:.0f} ms, stored {0.5*Lb*Ib**2:.1f} J")
