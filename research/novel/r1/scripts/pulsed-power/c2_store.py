"""Concept 2: HTS inductive store + XRAM + SiC commutation with recovering clamp. 0-D cost/loss numbers."""
import numpy as np
mu0=4e-7*np.pi
print("=== C2.a Energy density ===")
for B in (5,10,15,20): print(f"B={B} T: {B**2/(2*mu0)/1e6:.0f} MJ/m^3")
print("\n=== C2.b Conductor per joule: long solenoid E/(I*len) = B R/4 ===")
for B,R in [(5,0.5),(10,0.5),(10,1.0),(15,1.0),(20,1.5)]:
    jpam=B*R/4
    c50=50/(jpam*1e3); c150=150/(jpam*1e3)
    print(f"B={B} T R={R} m: {jpam*1e3:.0f} J/(kA m) -> ${c50:.3f}/J at $50/kA m, ${c150:.3f}/J at $150/kA m")
print("\n=== C2.c Virial minimum structure mass M >= rho E / sigma (solenoid ~x2) ===")
for mat,rho,sig,price in [('steel 316LN',7900,700e6,8),('Al 7075',2810,450e6,6),('CF/epoxy',1600,1500e6,40)]:
    m=rho*1e6/sig
    print(f"{mat}: {m:.1f} kg/MJ ideal, ~{2*m:.0f} kg/MJ solenoid -> ${2*m*price/1e6:.5f}/J")
print("\n=== C2.d Store sized for the C1 2 MA pinch: per-shot E_p=2.4 MJ, store E_s=10*E_p ===")
Ep=2.4e6; Es=10*Ep; B=10; R=1.0
kAm=Es/(B*R/4)/1e3
print(f"E_s={Es/1e6:.0f} MJ; conductor {kAm:.0f} kA m; tape at Ic(20K,10T)=0.4 kA/4mm -> {kAm/0.4/1e3:.0f} km of tape")
for price_m in (15,30):
    print(f"   tape at ${price_m}/m -> ${kAm/0.4*price_m/1e6:.2f} M = ${kAm/0.4*price_m/Es:.3f}/J stored, ${kAm/0.4*price_m/Ep:.2f}/J per-shot")
# per-shot swing dE/E = 2 dI/I ; field swing
f=Ep/Es; dI=1-np.sqrt(1-f)
print(f"swing: dE/E={f:.2f} -> dI/I={dI:.3f}, dB={dI*B:.2f} T")
print("\n=== C2.e AC (hysteresis) loss per shot, order-of-magnitude Q ~ Ic*w*dB/2 per metre (perp, Brandt high-field limit), x d/w for parallel ===")
L_tape=kAm/0.4; Ic=400; w=4e-3; d_sc=2e-6
dB=dI*B
for f_perp in (0.02,0.1,0.3):
    Q=L_tape*(f_perp*Ic*w*dB/2 + (1-f_perp)*Ic*d_sc*dB/2)
    for spw in (30,60):
        print(f"perp fraction {f_perp}: Q={Q/1e3:.1f} kJ/shot at 20 K, wall {Q*spw/1e3:.0f} kJ at {spw} W/W  = {Q*spw/Ep*100:.1f}% of per-shot energy")
print("\n=== C2.f Solid-state switch cost per joule of per-shot energy ===")
# device: 3.3 kV SiC MOSFET, 100 A pulsed (Kelp et al.), used at 2/3 V
V=2.2e3; Ip=100.
for tau in (0.1e-6,1e-6,5e-6,20e-6,50e-6):
    Edev=V*Ip*tau
    for cost in (20,60):
        print(f"tau={tau*1e6:5.1f} us: {Edev:.2f} J/device-shot; ${cost}/device -> ${cost/Edev:.1f}/J (x2 for bidirectional/recovery path)")
print("\n=== C2.g Capacitor bank lifetime derating (Pacific Fusion AMPS: 1e9 shots needs ~9x less J per capacitor than 1e5) ===")
for cap_cost in (0.3,0.6,1.0):   # $/J for capacitor alone at rated, new assumption
    print(f"cap ${cap_cost}/J rated -> ${cap_cost*9:.1f}/J derated for 1e9 shots")
for hz in (0.1,1,10):
    print(f"{hz} Hz: shots/yr {hz*3.156e7:.2e}; 30-yr life {30*hz*3.156e7:.1e} shots")
print("\n=== C2.h Transfer efficiency: inductive transfer through an opening switch ===")
# L_s >> L_l: switch absorbs ~1/2 L_l I^2 (same as load); with energy-recovering clamp capacitor, recovered at eta_clamp
for eta_c in (0,0.8,0.9):
    eff=1/(1+(1-eta_c))
    print(f"clamp recovery {eta_c}: transfer efficiency {eff:.2f}")
print("\n=== C2.i Garage LN2 coil ===")
# 200 m of 4 mm tape, Ic(77K self-field)=100 A assumed op 70 A; pancake stack ~ L estimate
for L_tape_m,L_H in [(200,4e-3),(500,25e-3)]:
    I=70.
    print(f"{L_tape_m} m tape, L~{L_H*1e3:.0f} mH at {I:.0f} A: E={0.5*L_H*I**2:.0f} J; tape cost CAD {L_tape_m*30*1.38:.0f}")
print("\n=== C2.j Eddy loss upper bound (strong-shielding limit: field energy in conductor cross-section) ===")
dB=0.51; Atape=4e-3*0.1e-3
qmax=dB**2/(2*mu0)*Atape
print(f"<= {qmax:.3f} J/m per swing; whole 24 km tape all-perp worst case {qmax*24000/1e3:.1f} kJ -> wall {qmax*24000*60/1e3:.0f} kJ at 60 W/W")
print("\n=== C2.k Switch count, 2 MA x 40 kV gun at 30 us ===")
I=2e6; V=40e3; n_par=I/100; n_ser=V/2.2e3
print(f"parallel {n_par:.0f} x series {n_ser:.0f} = {n_par*n_ser:.2e} devices (x2 recovery path)")
