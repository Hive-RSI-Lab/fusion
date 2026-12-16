"""What the experiments say about the plug inputs the design leans on. Writes results/anomaly.json.

(a) Benchmark: this code's electron Pastukhov energy loss over the barrier (plug.past_tau) against the GAMMA-10 consolidated
    formula (Cho et al., IAEA FEC 2004 EX/9-6Rd, sec. 7):  P_e = 2.01e4 n_c^2 lnL T_e^-1/2 / f(x),  x = phi_b/T_e,
    f(x) = x e^x / ((2/3) x + I(1/x)),  I(y) = (1 + y/2)/(1 + y^2/4);  n_c in 1e18 m^-3, T_e in keV, P_e in W/m^3.
(b) GAMMA-10 measured barrier: phi_b = 260 V, phi_b/T_e = 5-6 (Saito et al., JPFR Series 4 (2001) 61) -> the central-electron
    power the barrier holds back, against the 130-190 kW of plug ECH injected for phi_c 0.7-0.8 kV.
(c) TMX-U hot electrons (UCRL-89286, OSTI 5808168): stored 360-540 J, decay 20 ms (= the authors' classical 0.35 tau_ee log R),
    15-22 % of ECRH power goes into the RATE OF RISE of hot-electron stored energy during build-up (13-20 J/ms of 90 kW);
    hot-electron losses are a further 18-27 kW, so absorption into hot electrons (storage + losses, Table III) is 33-49 kW of
    90 kW = 37-54 %, a lower bound because one-third to one-half of the horn power is not accounted for. (Attempt 6: the
    earlier version used 15-22 % as the absorbed fraction; REVIEW.md issue 3.)
(d) Radial against axial confinement, measured: TMX-U and GAMMA-10.
Units keV, m^-3, W."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plug as PL
from plug import past_tau, tau_e, lnL, KEV, save


def I(y):
    return (1 + y / 2) / (1 + y * y / 4)


def f_g10(x):
    return x * math.exp(x) / (2 / 3 * x + I(1 / x))


def Pe_g10(nc18, Te, x, lnl):
    return 2.01e4 * nc18 ** 2 * lnl / math.sqrt(Te) / f_g10(x)


def Pe_ours(n, Te, x, R):
    """central electrons lost over the barrier: each carries phi_b + T_e (Pastukhov), times n/tau_P"""
    tau = past_tau(float(tau_e(n, Te)), x, R)
    return n * (x * Te + Te) * KEV / tau


def main():
    out = {}
    # (a) formula benchmark over the measured range of x, GAMMA-10 barrier mirror ratio 6.2
    rows = []
    for x in (3.0, 4.0, 5.0, 5.5, 6.0, 7.0):
        for Te, n in ((0.05, 2e18), (20.0, 3.8e20)):
            l = float(lnL(n, Te))
            g, o = Pe_g10(n / 1e18, Te, x, l), Pe_ours(n, Te, x, 6.2)
            rows.append(dict(x=x, Te=Te, n=n, P_e_g10_W_m3=g, P_e_ours_W_m3=o, ours_over_g10=o / g))
    out["pastukhov_benchmark"] = rows
    r = [q["ours_over_g10"] for q in rows]
    out["pastukhov_benchmark_ratio_range"] = [min(r), max(r)]
    # (b) GAMMA-10: required central-electron power vs injected plug ECH
    g = []
    for Te in (0.26 / 6, 0.26 / 5):
        for nc in (1e18, 2e18):
            x = 0.26 / Te
            pe = Pe_g10(nc / 1e18, Te, x, float(lnL(nc, Te)))
            for rad in (0.07, 0.18):          # potential-forming core r < 7 cm (Saito 2001) .. limiter radius 0.18 m
                V = math.pi * rad ** 2 * 6.0      # central cell 6 m
                for Pinj, phic in ((190e3, 0.80), (130e3, 0.70)):
                    g.append(dict(Te=Te, n_c=nc, x=x, P_e_W_m3=pe, V_m3=V, P_req_W=pe * V, P_inj_W=Pinj, phi_c=phic,
                                  injected_over_required=Pinj / (pe * V)))
    out["gamma10_injected_over_required"] = g
    v = [q["injected_over_required"] for q in g]
    out["gamma10_injected_over_required_range"] = [min(v), max(v)]
    out["gamma10_barrier_depth_RB_measured"] = [5.0, 6.0]
    # (c) TMX-U
    E = (360., 540.); tau_m = 20e-3
    T_hot = 32.0; n = 1e18; R = 4.0          # authors: (3/2) T_e = 48 keV, n 1e12 cm^-3, R 4
    tau_cl = 0.35 * float(tau_e(n, T_hot)) * math.log(R)      # authors' estimate form with our NRL tau_e
    out["tmxu"] = dict(stored_J=E, decay_ms=20.0, loss_kW=[e / tau_m / 1e3 for e in E], T_hot_keV=T_hot, n_m3=n,
                       tau_class_ours_ms=tau_cl * 1e3, tau_class_authors_ms=20.0, F_hot=[tau_m / tau_cl, 1.0],
                       P_inc_kW=90.0, storage_rate_kW=[15.0, 22.0], hot_loss_kW=[18.0, 27.0],
                       buildup_storage_fraction=[0.15, 0.22],
                       ecrh_to_hot_fraction=[(15.0 + 18.0) / 90.0, (22.0 + 27.0) / 90.0],
                       ecrh_to_hot_fraction_is_lower_bound=True,
                       injected_over_absorbed_hot=[90.0 / 49.0, 90.0 / 33.0],
                       accounted_fraction=[0.5, 2 / 3])
    # (d) radial over axial confinement (k_perp in the design = axial/radial particle loss = tau_par/tau_perp)
    out["radial"] = [
        dict(src="GAMMA-10 EX/9-6Rd, 180 kW plug ECH, strong shear", tau_par_ms=95, tau_perp_over_par=">4", k_perp="<0.25"),
        dict(src="GAMMA-10 EX/9-6Rd, 120 kW, weak shear", tau_par_ms=45, tau_perp_ms=90, k_perp=0.5),
        dict(src="TMX-U OSTI 6441174, strong plugging", tau_par_ms=[50, 100], tau_perp_ms=14, k_perp=[3.6, 7.1]),
        dict(src="TMX-U OSTI 5808168, strong plugging", tau_par_ms=[20, 80], tau_perp_ms=[4, 8], k_perp=[2.5, 20]),
        dict(src="TMX-U OSTI 6441174, floating end walls doubled tau_perp", k_perp=[1.8, 3.6]),
    ]
    out["note"] = ("TMX-U F_hot ~ 1: hot-electron loss is classical. Injected/absorbed for hot electrons at most 1.8-2.7 in TMX-U "
                   "(storage + losses; lower-bound absorption 37-54%); "
                   "MINIMARS assumed ~1.05. GAMMA-10 injected plug ECH is far above the central-electron power the barrier "
                   "holds back. Radial loss measured from k_perp < 0.25 (sheared, GAMMA-10) to 2-20 (TMX-U).")
    save("anomaly.json", out)
    print(json.dumps({k: out[k] for k in ("pastukhov_benchmark_ratio_range", "gamma10_injected_over_required_range")}),
          json.dumps(out["tmxu"]))


if __name__ == "__main__":
    main()
