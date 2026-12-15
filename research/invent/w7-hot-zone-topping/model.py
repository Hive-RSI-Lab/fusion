"""W7 multiplier on the ARC bar: a neutron-heated hot zone with its own high-temperature helium Brayton.

Idea: a helium-cooled SiC/SiC (or SiC-clad graphite) layer sits between ARC's FLiBe first-wall channel and
its FLiBe tank, behind thermal insulation gaps.  Neutrons deposit part of their energy there at ~1200 K
instead of 900 K, and a dedicated helium Brayton converts it at ARC's own 1200 K figure (~50 %).  The rest
of the plant stays as ARC.

Every channel the change creates:
  * the hot-zone share g of neutron heat (ARC's own Table 6: front structures take 114-158 MW of the
    neutron heat, Sorbom et al. 2015), the only heat that gains;
  * radiation leak across the two insulating gaps back into 800-900 K FLiBe (converted at the cold eta);
  * helium pressure drop in the hot-zone channels (raises the Brayton pressure-loss fraction);
  * a second turbine island (no extra electric load in the ledger beyond the site-variable term, which
    already scales with P_wall; capital, not Q_eng);
  * the surface heat (alphas, auxiliary heating, 144 MW) stays in the cold FLiBe loop: a W first wall
    at > 1200 K under 105 MW of alpha heat is not assumed.
Run from the repo root:  .envs/sys/bin/python research/invent/w7-hot-zone-topping/model.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "w7-sco2-flibe"))
import ledger as lg   # noqa: E402
from model import helium_brayton, sco2_eta  # noqa: E402  (same cycle model as w7-sco2-flibe)

SIGMA = 5.670374419e-8
ARC_TABLE6_MW = dict(inner_VV=26.0, coolant_channel=33.0, multiplier=81.0, outer_VV=18.0)  # Sorbom 2015 Table 6


def main():
    base_c = lg.arc_reference()
    base = lg.evaluate(base_c)
    asm = lg.Assumptions()
    P_n_heat = asm.M_n * base_c.f_n * base_c.P_fus
    P_th = base["P_th"]
    A_fw = 2 * 3.1416 ** 2 * 3.3 * 1.13 * (1 + 1.84 ** 2) ** 0.5  # torus surface, kappa 1.84 (ARC)
    print(f"ARC: P_th {P_th:.1f} MW, neutron heat {P_n_heat:.1f} MW, first-wall area ~{A_fw:.0f} m2")
    print(f"ARC Table 6 front structures: {sum(ARC_TABLE6_MW.values()):.0f} MW; channel+multiplier "
          f"{ARC_TABLE6_MW['coolant_channel'] + ARC_TABLE6_MW['multiplier']:.0f} MW")

    cases = {
        # g = hot share of neutron heat, T_hot outlet K, eps_eff gap emissivity, dp He pressure loss
        "pessimistic": dict(g=0.15, T_hot=1100.0, e=0.30, dp=0.06),
        "nominal":     dict(g=(33 + 81) / P_n_heat, T_hot=1200.0, e=0.10, dp=0.04),
        "optimistic":  dict(g=sum(ARC_TABLE6_MW.values()) / P_n_heat, T_hot=1300.0, e=0.05, dp=0.03),
    }
    res = {}
    for name, c in cases.items():
        P_hot = c["g"] * P_n_heat
        T_mean_hot = c["T_hot"] - 50.0
        leak = c["e"] * SIGMA * (T_mean_hot ** 4 - 850.0 ** 4) * 2 * A_fw * 1.15 * 1e-6  # two gaps, 15 % larger
        eta_hot = helium_brayton(c["T_hot"] - 20.0, eps=0.87, dp=c["dp"])[0]
        for cold_name, eta_cold in (("ARC helium 0.40", 0.40), ("sCO2 nominal", sco2_eta(875.0, 305.15, 0.985))):
            P_hot_net = P_hot - leak
            eta_mix = (P_hot_net * eta_hot + (P_th - P_hot_net) * eta_cold) / P_th
            con = lg.arc_reference()
            con.eta_th = eta_mix
            con.name = f"ARC + hot zone ({name}, cold cycle {cold_name})"
            r = lg.evaluate(con)
            res[(name, cold_name)] = r
            print(f"\n{name}: g {c['g']:.3f}, hot heat {P_hot:.1f} MW at {c['T_hot']:.0f} K, gap leak {leak:.1f} MW, "
                  f"eta_hot {eta_hot:.3f}, eta_cold {eta_cold:.4f} -> eta_mix {eta_mix:.4f}")
            print(lg.report(r))
    # bar needs eta 0.4358 on ARC; what hot share g would reach it (nominal temps, ARC cold cycle)?
    eta_hot = helium_brayton(1180.0, eps=0.87, dp=0.04)[0]
    g_need = (0.4358 - 0.40) * P_th / (eta_hot - 0.40) / P_n_heat
    print(f"\nTo reach the bar on ARC's helium cycle the hot zone must take g = {g_need:.2f} of neutron heat "
          f"({g_need * P_n_heat:.0f} MW) at 1200 K, before leaks.")
    eta_hot_1373 = helium_brayton(1373.0 - 20.0, eps=0.87, dp=0.04)[0]
    g_need2 = (0.4358 - 0.40) * P_th / (eta_hot_1373 - 0.40) / P_n_heat
    print(f"At an ARIES-AT-like 1373 K outlet (eta_hot {eta_hot_1373:.3f}) it needs g = {g_need2:.2f}.")
    return res


if __name__ == "__main__":
    main()
