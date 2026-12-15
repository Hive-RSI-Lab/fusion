"""Garage D-D theta-pinch FRC formation bench with shot-by-shot energy
recovery measurement. D-D (deuterium gas) only; no tritium.

Computes: coil inductance, bank ring-back (vacuum and plasma-loaded), the
plasma energy sink at formation, how well the recovery difference can be
resolved shot by shot, a 0-D estimate of the formed FRC (Slough scaling),
the D-D neutron yield, and a CAD cost table. Writes results/garage.json."""
import numpy as np
from _common import dump
from frc.constants import mu0, e, keV
from frc.circuit import ringback_analytic, ringback_ode
from frc import physics as ph
from frc.reactivity import sv

kB = 1.380649e-23

# ---------------- design (all [N] choices; ranges in the README) ------------
r_c, l_c = 0.05, 0.30          # single-turn coil radius and length [m]
r_tube = 0.045                 # quartz tube inner radius [m]
C, V0 = 20e-6, 15e3            # main bank
L_ext = 30e-9                  # caps + spark gap + collector plates [N, 20-40 nH]
R_RANGE = (3e-3, 5e-3, 8e-3)   # circuit resistance [N]: gap arc + ESR + joints
p_fill_mTorr, T_gas = 20.0, 293.0
f_N = (0.3, 0.5, 0.8)          # fraction of fill ions trapped in the FRC [N]
x_s_form = (0.4, 0.5, 0.6)     # separatrix/coil radius ratio after formation [N]
E_ion_eV = 31.0                # dissociation 4.5/2 + ionisation 13.6 + radiation ~15 [N]
sigma_V = 0.003                # 1-sigma relative error of V_C at t_1/2 [N]


def nagaoka(two_r_over_l):
    """Nagaoka coefficient (Wheeler-type fit, good to ~1% for 2r/l < 3)."""
    x = two_r_over_l
    return 1/(1 + 0.4502*x)


L_coil = mu0*np.pi*r_c**2/l_c*nagaoka(2*r_c/l_c)
L = L_coil + L_ext
E0 = 0.5*C*V0**2
w0 = 1/np.sqrt(L*C)
I_pk_ideal = V0*np.sqrt(C/L)
B_pk = mu0*I_pk_ideal/l_c*nagaoka(2*r_c/l_c)   # mid-coil field, finite-length
didt = V0/L

vac = []
for R in R_RANGE:
    a = ringback_analytic(L, C, R)
    o = ringback_ode(L, C, R, V0)
    vac.append(dict(R_mohm=R*1e3, Q=a['Q'], eta_analytic=a['eta'], eta_ode=o['eta'],
                    I_peak_kA=o['I_peak']/1e3, t_half_us=o['t_half']*1e6))

# ---------------- plasma: formation sink and FRC state ----------------------
n_D = 2*(p_fill_mTorr*0.133322)/(kB*T_gas)    # deuterons per m^3
N_fill = n_D*np.pi*r_tube**2*l_c
plasma = []
for fN in f_N:
    for xs in x_s_form:
        B = B_pk
        r_s = xs*r_c
        l_s = 0.5*l_c                      # [N] FRC fills ~half the coil
        V_s = np.pi*r_s**2*l_s*0.8         # prolate-ellipsoid-ish volume factor [N]
        beta = ph.beta_avg(xs)
        p = B**2/(2*mu0)
        N = fN*N_fill
        n = N/V_s
        T_tot_keV = beta*p/(n*e*1e3)       # Ti + Te, keV
        W_p = 1.5*beta*p*V_s               # thermal energy
        E_sink = W_p + N_fill*E_ion_eV*e   # all fill gas is ionised
        tauN = ph.tau_N_slough(l_s/(2*r_s), xs, r_s, n)
        Ti = T_tot_keV*0.7                 # [N] Ti/Te ~2-3 in theta-pinch FRCs
        # D-D neutrons over the field-on time (~ half period), (1/2) n^2 <sv> V t
        t_on = np.pi/w0
        Yn = 0.5*n**2*sv('DDn', Ti)*V_s*min(t_on, tauN)
        plasma.append(dict(f_N=fN, x_s=xs, n_m3=n, T_tot_keV=T_tot_keV, Ti_keV=Ti,
                           W_p_J=W_p, E_sink_J=E_sink, tauN_us=tauN*1e6,
                           t_field_on_us=t_on*1e6, neutrons_per_shot=Yn))
mid = [p for p in plasma if p['f_N'] == 0.5 and p['x_s'] == 0.5][0]

# ---------------- what the bench resolves -----------------------------------
# Case A: plasma energy is all lost (resistive sink during formation)
# Case B: a fraction f_ret of W_p returns to the bank as the FRC decompresses
R_mid = R_RANGE[1]
eta_vac = ringback_ode(L, C, R_mid, V0)['eta']
t_form = (0.0, 0.5*np.pi/w0)                  # formation during first quarter
loaded = {}
for f_ret in (0.0, 0.5, 0.9):
    Es = mid['E_sink_J'] - f_ret*mid['W_p_J']
    o = ringback_ode(L, C, R_mid, V0, E_sink=Es, t_sink=t_form)
    loaded[f'f_ret={f_ret}'] = dict(E_sink_J=Es, eta=o['eta'], R_p_mohm=o['R_p']*1e3,
                                    delta_eta_vs_vac=eta_vac-o['eta'])
sig_eta = 2*sigma_V                             # eta = (V/V0)^2
# shots for a 3-sigma separation of f_ret 0 vs 0.5 (eta noise only)
d = loaded['f_ret=0.0']['delta_eta_vs_vac'] - loaded['f_ret=0.5']['delta_eta_vs_vac']
n_shots_3sig = int(np.ceil((3*sig_eta*np.sqrt(2)/abs(d))**2))
# W_p from excluded-flux loops is ~20% uncertain [N]; this limits f_ret to
# about +-0.2*W_p/W_p -> report the systematic floor
f_ret_sys = 0.2

out = dict(
    design=dict(r_coil_m=r_c, l_coil_m=l_c, r_tube_m=r_tube, C_uF=C*1e6, V0_kV=V0/1e3,
                E0_J=E0, L_coil_nH=L_coil*1e9, L_ext_nH=L_ext*1e9, L_total_nH=L*1e9,
                I_peak_ideal_kA=I_pk_ideal/1e3, B_peak_T=B_pk, dIdt_kA_per_us=didt/1e9,
                T_half_us=np.pi/w0*1e6, fill_mTorr=p_fill_mTorr, N_fill=N_fill,
                n_D_fill_m3=n_D, fuel='D2 only (no tritium)'),
    vacuum_ringback=vac,
    Q_needed=dict((f'{eta}', np.pi/np.log(1/eta)) for eta in (0.8, 0.9, 0.95, 0.98)),
    plasma_estimates=plasma, plasma_mid=mid,
    sink_fraction_of_bank=mid['E_sink_J']/E0,
    eta_vac_at_R_mid=eta_vac, loaded_ringback=loaded,
    sigma_eta_per_shot=sig_eta, shots_for_3sigma_fret_0_vs_0p5=n_shots_3sig,
    f_ret_systematic_from_Wp=f_ret_sys,
)

# ---------------- CAD cost table (ranges are assumptions [N]) ---------------
COST = [
    ('energy-storage capacitors, 20 uF total at >=15 kV (surplus, low-inductance)', 1000, 3200),
    ('HV charger 15-20 kV, ~1 kJ/s, with dump relay and bleeder', 1500, 4000),
    ('triggered spark gap + trigger generator (no mercury ignitrons)', 500, 1500),
    ('single-turn coil (Cu sheet, r 5 cm, l 30 cm) + parallel-plate collector', 200, 600),
    ('quartz tube 90 mm ID x 0.5 m, end flanges, O-rings', 300, 900),
    ('vacuum: rotary + small turbo (used), valves, KF fittings', 2000, 5000),
    ('gauges (Pirani + capacitance manometer for the D2 fill)', 300, 800),
    ('D2 cylinder (lecture bottle) + regulator + needle valve', 400, 900),
    ('bias bank (~100 J, 5 kV) + preionisation (RF or ringing theta)', 800, 2500),
    ('HV probes (2), Rogowski coil, integrators', 400, 1200),
    ('DIY flux loops / B-dot probes, excluded-flux array', 150, 500),
    ('4-channel 12-bit scope >=200 MHz', 1500, 4000),
    ('optional: He-3 / BF3 neutron monitor (used)', 1000, 3000),
    ('safety: interlocked enclosure, dump stick, grounding, H2/D2 detector, PPE', 800, 2000),
]
lo = sum(c[1] for c in COST); hi = sum(c[2] for c in COST)
lo_core = sum(c[1] for c in COST if not c[0].startswith('optional'))
hi_core = sum(c[2] for c in COST if not c[0].startswith('optional'))
out['cost_CAD'] = dict(items=[dict(item=a, lo=b, hi=c) for a, b, c in COST],
                       total_lo=lo, total_hi=hi, total_no_neutron_lo=lo_core,
                       total_no_neutron_hi=hi_core)
dump('garage.json', out)
print('L %.1f nH  I_pk %.0f kA  B %.2f T  T_half %.2f us  E0 %.0f J' %
      (L*1e9, I_pk_ideal/1e3, B_pk, np.pi/w0*1e6, E0))
for v in vac:
    print('vac R %.0f mOhm Q %.1f eta %.3f' % (v['R_mohm'], v['Q'], v['eta_ode']))
print('mid plasma', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in mid.items()})
print('sink/E0 %.3f  eta_vac %.4f' % (mid['E_sink_J']/E0, eta_vac), loaded)
print('sigma_eta %.4f  shots(3sig) %d  cost CAD %d-%d' % (sig_eta, n_shots_3sig, lo, hi))
