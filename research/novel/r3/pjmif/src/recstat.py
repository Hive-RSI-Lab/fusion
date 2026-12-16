"""Post-process a jet3d *_rec.txt (mass, impulse, energy arriving per angular cell at r = rrec).
Metrics that converge with angular resolution:
  rms_cell   : cell-level impulse rms (grows with nt if the flow focuses into a filament)
  rms_q      : rms of impulse per solid angle coarse-grained to the 2x2 quadrants of the sector
               (= amplitude of the lowest jet-scale modes, l ~ sqrt(N)); converges if the filament holds a fixed share
  f_far      : impulse share arriving in the quadrant farthest from the jet axis (solid-angle share ~0.25)
  t_rms_us   : rms spread of impulse-weighted arrival time across cells (us)
"""
import sys, json, numpy as np
def stat(f):
    t = np.loadtxt(f); th, ph, dO, M, I, K, tb = t.T
    a_th = th.max() - th.min(); a_ph = ph.max() - ph.min()
    u = (th.max() - th) / a_th; w = (ph - ph.min()) / a_ph      # u=0,w=0: jet axis corner; u=1,w=1: far corner
    Ib = (I * dO).sum() / dO.sum(); rel = I / Ib
    rms_cell = float(np.sqrt((dO * (rel - 1) ** 2).sum() / dO.sum()))
    q = []; wq = []
    for uu in (0, 1):
        for ww in (0, 1):
            m = ((u >= .5) == bool(uu)) & ((w >= .5) == bool(ww))
            q.append((I[m] * dO[m]).sum() / dO[m].sum()); wq.append(dO[m].sum())
    q = np.array(q) / Ib; wq = np.array(wq) / sum(wq)
    rms_q = float(np.sqrt((wq * (q - 1) ** 2).sum()))
    m = (u >= .5) & (w >= .5); f_far = float((I[m] * dO[m]).sum() / (I * dO).sum())
    ok = I > 0; tbar = (tb[ok] * I[ok] * dO[ok]).sum() / (I[ok] * dO[ok]).sum()
    t_rms = float(np.sqrt((I[ok] * dO[ok] * (tb[ok] - tbar) ** 2).sum() / (I[ok] * dO[ok]).sum()))
    return dict(rms_cell=rms_cell, rms_q=rms_q, f_far=f_far, area_far=float(wq[3]), t_rms_us=t_rms, tbar_us=float(tbar))
if __name__ == "__main__":
    for f in sys.argv[1:]: print(f, json.dumps({k: round(v, 4) for k, v in stat(f).items()}))
