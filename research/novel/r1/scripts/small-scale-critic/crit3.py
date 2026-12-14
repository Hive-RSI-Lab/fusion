import numpy as np
# exponent from FuZE points
Y1=1.25e5*25; I1=200   # 20% D -> pure D (Y ~ fD^2)
for Y2,I2 in [(4e7,370),(4e7,336)]:
    print(f"exponent pure-D 200->{I2} kA: {np.log(Y2/Y1)/np.log(I2/I1):.2f} ; raw (no fuel correction): {np.log(Y2/1.25e5)/np.log(I2/I1):.2f}")
print("garage yields (anchor 4e7 @370 kA):")
for I in [60,100,150]:
    print(f" I={I} kA: n=4.1 {4e7*(I/370)**4.1:.1e} ; n=4.9(336) {4e7*(I/336)**4.9:.1e} ; n=9.4 {4e7*(I/370)**9.4:.1e} ; n=11 {4e7*(I/370)**11:.1e}")
# detector counting: 5x5 cm x 5 cm plastic at 1 m, intrinsic eff ~0.15 for 2.45 MeV above threshold
A=0.05**2; d=1.0; eff=0.15
geo=A/(4*np.pi*d**2)
for Y in [1e3,1e4,1e5,2e5]:
    c=Y*geo*eff
    print(f" Y={Y:.0e}: counts/shot/detector {c:.2f}")
# isotropy test: energy shift; 2408.05171 used 433 shots at 4e7 -> pulses
c_zap=4e7*geo*eff*433
print(f" Zap-equivalent pulses per detector (same geometry assumption): {c_zap:.1e}")
for Y in [1e4,1e5,2e5]:
    print(f" shots needed to match Zap statistics at Y={Y:.0e}: {c_zap/(Y*geo*eff):.1e}")
# rough: detect mean-energy shift delta E of beam-target with E_b=5 keV: shift ~ few tens keV ; neutron energy spread (thermal 1 keV) ~ 82 sqrt(T) keV FWHM? use resolution 10% of 2.45 MeV
sig=0.245e3/2.355  # keV, detector res
for shift in [20,50]:
    N=(3*sig/shift)**2*2
    print(f" to resolve {shift} keV centroid shift at 3 sigma with 10% FWHM res: ~{N:.0f} counts per detector (time-integrated); x5 time windows -> {5*N:.0f}")
# bank energy and current
for C,V in [(100e-6,15e3),(200e-6,12e3)]:
    E=0.5*C*V**2; L=100e-9
    Ipk=V*np.sqrt(C/L)
    print(f" bank C={C*1e6:.0f} uF V={V/1e3} kV: E={E/1e3:.1f} kJ, I_pk (100 nH, no plasma) {Ipk/1e3:.0f} kA, quarter period {np.pi/2*np.sqrt(L*C)*1e6:.1f} us")
