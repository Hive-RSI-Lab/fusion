import numpy as np
exec(open('c1_mirror.py').read().split('# Step 1')[0])
from rootf import brentq
exec('\n'.join(l for l in open('c1_mirror.py').read().split('# Step 2')[1].split('\n') if l.startswith(('def ','    ','        '))))
print("R=8, dXp=2, eta_dc=0.6: scan target tau_p (s)")
for tgt in (0.3,0.65,1.0,2.0,4.0):
    d=Qeng(8,2,0.6,tgt=tgt); print(f" tau_p={tgt}: X={d['X']:.2f} M={d['M']:.2f} V~{d['V']/1e6:.2f}MV tau_p/tau_ii={tgt/tii:.0f} Pend={d['Pend']:.0f} Qpl={d['Qpl']:.1f} Qeng={d['Qeng']:.2f}")
print("R=8, dXp=0 (centrifugal only), eta_dc=0.6:")
for tgt in (0.65,2.0,4.0):
    d=Qeng(8,0,0.6,tgt=tgt); print(f" tau_p={tgt}: X={d['X']:.2f} M={d['M']:.2f} V~{d['V']/1e6:.2f}MV Qpl={d['Qpl']:.1f} Qeng={d['Qeng']:.2f}")
# break-even direct-conversion efficiency
for dXp in (0,2):
    e=brentq(lambda x: Qeng(8,dXp,x)['Qeng']-1.0,0,1)
    print(f"dXp={dXp}: eta_dc for Qeng=1 at tau_p=0.65 s: {e:.2f}")
