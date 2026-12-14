import numpy as np
exec(open('c13.py').read().split('print("=== Concept 3')[0])
B=4.30; Rw=0.9
for tr in [1.0,0.7,0.5]:
    # keep total pressure fixed (beta 0.3 at B=4.3): scale ne0
    base=plasma(ne0=2e20,Ti0=100,tr=1.0,B=B,Rw=Rw); p_target=base['beta']
    lo,hi=1e20,6e20
    for _ in range(50):
        m=(lo+hi)/2
        if plasma(ne0=m,Ti0=100,tr=tr,B=B,Rw=Rw)['beta']<p_target: lo=m
        else: hi=m
    p=plasma(ne0=m,Ti0=100,tr=tr,B=B,Rw=Rw)
    net=p['Pch']-p['Pbr']-p['Psyn']
    print(f"Te/Ti={tr}: ne0={m:.2e} Pf={p['Pf']/1e6:.0f} Pbr={p['Pbr']/1e6:.0f} Psyn={p['Psyn']/1e6:.0f} Pie={p['Pie']/1e6:.0f} (Pie/Pch={p['Pie']/p['Pch']:.2f}) net={net/1e6:.0f} MW tauE_need={p['W']/net:.1f}s")
