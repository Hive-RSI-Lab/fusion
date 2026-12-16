"""MCTrans++ checks: (1) eps unset / eps=0 gives the r2 binary's report, (2) arXiv 2304.01496 Table 5 reference point,
(3) eps>0 removes exactly eps of the alpha heating at fixed state definition."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mct
conf = mct.config(5e6, 3, 18, 0.6, 0.25)
t = time.time()
r0, t0 = mct.run(conf, None, 'r2'); dt = time.time() - t
r1, t1 = mct.run(conf, None, 'hyb')
r2, t2 = mct.run(conf, {'MCT_ALPHA_CHANNEL': 0}, 'hyb')
r3, t3 = mct.run(conf, {'MCT_ALPHA_CHANNEL': 0.39}, 'hyb')
rp, tp = mct.run(conf, None, 'pristine')
out = dict(seconds_per_run=dt, identical_eps_unset=(t0 == t1), identical_eps_zero=(t0 == t2),
           reference={k: rp.get(k) for k in ('Te_keV', 'Ti_keV', 'Mach', 'P_alpha_heat', 'P_alpha_fus', 'P_neutron', 'P_drive_code', 'Q_sci_code', 'beta_pct')},
           eps039={k: r3.get(k) for k in ('Te_keV', 'Ti_keV', 'Mach', 'P_alpha_heat', 'P_alpha_fus', 'P_drive_visc', 'P_drive_par_code')},
           eps0={k: r2.get(k) for k in ('Te_keV', 'Ti_keV', 'Mach', 'P_alpha_heat', 'P_alpha_fus', 'P_drive_visc', 'P_drive_par_code')},
           heat_ratio_per_fusion=(r3['P_alpha_heat'] / r3['P_alpha_fus']) / (r2['P_alpha_heat'] / r2['P_alpha_fus']))
json.dump(out, open(os.path.join(mct.TRACK, 'results', 'bench_mctrans.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
