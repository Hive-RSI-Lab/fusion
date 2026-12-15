"""Refutation of w7-hot-zone-topping (W7, round r1).

Recomputes the proposer's mixed-efficiency ledger with four corrections:
 1. Double count: the nominal hot share g = (33 + 81)/503.9 includes ARC's 33 MW FLiBe coolant channel,
    but the proposer's own design puts the hot zone BETWEEN that channel and the tank, so the channel
    stays cold.  What lies there in ARC is the 1 cm Be multiplier (81 MW) and the 3 cm structural outer
    vacuum vessel (18 MW) (Sorbom et al. 2015, sec. 5.4.3 and Table 6).
 2. Basis: Table 6 is ARC's own MCNP heating at P_fus 525 MW with ARC's P_th 708 MW (Table 1), i.e.
    neutron heat 708 - 105 - 38.6 = 564 MW (M = 1.344).  The proposer divides by the ledger's 503.9 MW
    (M = 1.2), inflating g by 12 %.  The share is g = MW / 564.
 3. Gap emissivity: the proposer's 0.10 nominal needs multi-foil shields that sit in the neutron field
    and at 1150 K [invented by the proposer].  Bare CVD-SiC (~0.85-0.9) facing oxidised Ni alloy
    (~0.6-0.8) gives eps_eff = 1/(1/e1 + 1/e2 - 1) ~ 0.5-0.7 [extrapolated, handbook-range emissivities,
    not checked for these exact surfaces].  Conduction through supports, manifolds and helium
    penetrations adds 10-30 % of the radiative leak [invented].
 4. What the hot zone holds: keeping 81 MW needs the Be multiplier itself at ~1150 K inside the insulated
    zone.  Be in fusion blankets is held below ~920 K for swelling and tritium retention (HCPB pebble-bed
    practice) [extrapolated, not re-read here], so the pessimistic case replaces Be with SiC/graphite:
    heat roughly halves and TBR drops [invented 50 %; the coupled neutronics has not been run].
    The optimistic case also counts the outer VV, which then has to be rebuilt as a hot SiC part with a
    new cold structural boundary outside it.
The cold cycle is ARC's 0.40, or the refuted w7-sco2-flibe nominal (0.4583, see that folder's refute.py).
Run from the repo root:  .envs/sys/bin/python research/invent/w7-hot-zone-topping/refute.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg   # noqa: E402

_spec = importlib.util.spec_from_file_location("hz_model", os.path.join(HERE, "model.py"))
hz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hz)   # the proposer's model, unchanged (imports helium_brayton from w7-sco2-flibe)
helium_brayton = hz.helium_brayton

SIGMA = 5.670374419e-8
T6 = hz.ARC_TABLE6_MW                 # inner_VV 26, coolant_channel 33, multiplier 81, outer_VV 18
P_N_ARC = 708.0 - 105.0 - 38.6        # ARC Table 1 P_th minus alphas minus aux heating = 564.4 MW
ETA_SCO2_CORR = 0.4583                # w7-sco2-flibe refute.py corrected nominal


def leak_MW(T_hot, e, A_fw, cond_frac):
    rad = e * SIGMA * ((T_hot - 50.0) ** 4 - 850.0 ** 4) * 2 * A_fw * 1.15 * 1e-6
    return rad * (1 + cond_frac)


def mix(P_hot, leak, eta_hot, eta_cold, P_th):
    P_hot_net = max(P_hot - leak, 0.0)
    return (P_hot_net * eta_hot + (P_th - P_hot_net) * eta_cold) / P_th


def main():
    base_c = lg.arc_reference()
    base = lg.evaluate(base_c)
    asm = lg.Assumptions()
    P_n_ledger = asm.M_n * base_c.f_n * base_c.P_fus
    P_th = base["P_th"]
    A_fw = 2 * 3.1416 ** 2 * 3.3 * 1.13 * (1 + 1.84 ** 2) ** 0.5
    print(f"ARC V0 ledger: P_th {P_th:.1f} MW, neutron heat {P_n_ledger:.1f} MW (M 1.2), Q_eng {base['Q_eng']:.3f}")
    print(f"ARC 2015 basis of Table 6: neutron heat {P_N_ARC:.1f} MW (M {P_N_ARC / 420.0:.3f})")
    g_prop = (T6["coolant_channel"] + T6["multiplier"]) / P_n_ledger
    print(f"\n1-2. Hot share g: proposer nominal {g_prop:.3f} = (33 + 81)/{P_n_ledger:.1f}")
    g_be = T6["multiplier"] / P_N_ARC
    g_be_vv = (T6["multiplier"] + T6["outer_VV"]) / P_N_ARC
    print(f"     corrected: Be multiplier only {g_be:.3f}; Be + outer VV {g_be_vv:.3f}; "
          f"SiC replacing Be (half the heat) {0.5 * g_be:.3f}")
    print("     (the coolant channel stays cold in the proposer's own layout: 33 MW double counted)")

    e_pair = 1 / (1 / 0.88 + 1 / 0.70 - 1)
    print(f"\n3. Gap emissivity bare SiC (0.88) vs oxidised Ni alloy (0.70): eps_eff {e_pair:.2f}")

    cases = {
        #               g,              T_hot, eps_eff, conduction, dp
        "pessimistic": (0.5 * g_be,     1100.0, 0.55, 0.30, 0.06),
        "nominal":     (g_be,           1200.0, 0.30, 0.20, 0.04),
        "optimistic":  (g_be_vv,        1200.0, 0.10, 0.10, 0.03),
        "proposer nominal (for check)": (g_prop, 1200.0, 0.10, 0.00, 0.04),
    }
    print("\n4. Ledger")
    out = {}
    for name, (g, T_hot, e, cf, dp) in cases.items():
        P_hot = g * P_n_ledger   # share of the ledger's neutron heat
        leak = leak_MW(T_hot, e, A_fw, cf)
        eta_hot = helium_brayton(T_hot - 20.0, eps=0.87, dp=dp)[0]
        for cname, ec in (("ARC 0.40", 0.40), ("sCO2 corrected 0.4583", ETA_SCO2_CORR)):
            em = mix(P_hot, leak, eta_hot, ec, P_th)
            c = lg.arc_reference(); c.eta_th = em
            r = lg.evaluate(c)
            c0 = lg.arc_reference(); c0.eta_th = ec
            q0 = lg.evaluate(c0)["Q_eng"]
            out[(name, cname)] = r["Q_eng"]
            print(f"   {name:28s} on {cname:22s}: g {g:.3f}, hot {P_hot:5.1f} MW at {T_hot:.0f} K, leak {leak:4.1f} MW, "
                  f"eta_hot {eta_hot:.3f} -> eta_mix {em:.4f}, Q_eng {r['Q_eng']:.3f} (cold cycle alone {q0:.3f}, "
                  f"gain {r['Q_eng'] - q0:+.3f})")
    eta_hot = helium_brayton(1180.0, eps=0.87, dp=0.04)[0]
    g_need = (0.4358 - 0.40) * P_th / (eta_hot - 0.40) / P_n_ledger
    print(f"\nBar on ARC's cycle needs g {g_need:.2f} before leaks; available (Be + outer VV, ARC basis) {g_be_vv:.2f}: "
          f"short by x{g_need / g_be_vv:.1f}")
    return out


if __name__ == "__main__":
    main()
