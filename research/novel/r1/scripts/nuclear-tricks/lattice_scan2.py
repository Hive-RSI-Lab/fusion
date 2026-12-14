import lattice_mc as m
print(" L_um  w_um  delta S_au |  N    inj  wall  stuck  freed")
for S_au in [700,6241]:
  for delta in [0.2,1.0]:
    for L in [100,200,400]:
      for w in [0.1,0.3,1.0]:
        N,li,lw,ls,fr=m.run(L,w,delta,S_au,1500)
        print(f"{L:5.0f} {w:5.2f} {delta:5.1f} {S_au:5d} | {N:6.1f} {li:5.3f} {lw:5.3f} {ls:5.3f} {fr:5.2f}",flush=True)
# idealised: no injection loss, no diffusion loss: upper bound on stripping benefit
m_run=m.run
import numpy as np
for S_au in [700,6241]:
  for L in [50,100,200]:
    for w in [0.3,1.0]:
      # emulate: delta tiny, injection disabled by monkeypatching f_inj via w scaling not possible -> run with delta=1e-3 and report N/(1-f_inj)
      N,li,lw,ls,fr=m.run(L,w,1e-3,S_au,1500)
      print(f"ideal(no diffusion) L={L} w={w} S={S_au}: N={N:.1f}  N/(1-inj)={N/(1-li):.1f} stuck={ls:.3f} freed={fr:.2f}",flush=True)
