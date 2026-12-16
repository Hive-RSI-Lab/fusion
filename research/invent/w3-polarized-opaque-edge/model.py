"""W3 mechanism: spin-polarized D-T fuel behind an opaque edge.

The D-T reaction goes through the 3/2+ state of 5He. With deuteron and triton vector
polarizations P_D and P_T aligned along B, sigma -> sigma0 (1 + P_D P_T / 2)
(Kulsrud et al. 1982 PRL 49, 1248; Sandorfi et al. arXiv:1703.06165, eq. 2).

r1 (research/novel/r1/nuclear-tricks*.md, concept C) priced this at x1.04-1.08, because
recycled wall fuel is unpolarized. This model asks what actually sets the recycled share f_r in an
ARC-class plasma, and whether an absorbing (low-recycling, flowing-lithium) edge can push it
near zero so the polarized pellets are the core fuel. It then adds every cost the scheme brings
(polarizer refrigeration of tritium decay heat, DNP microwaves, polarizer magnet, the larger
pellet and processing throughput of an absorbing edge, the lithium loop) and scores the plant
with the ledger.

Run from the repo root:  .envs/sys/bin/python research/invent/w3-polarized-opaque-edge/model.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import physics as ph   # noqa: E402
import ledger as lg    # noqa: E402

P_FUS_ARC = 525.0
T_DECAY_W_PER_G = 0.324          # tritium decay heat, W/g [measured, standard value]
M_T_G = 3.016                    # g/mol


def recycled_share(R, eta_core):
    """Steady 0-D particle balance [invented model, standard two-chamber form].
    An ion leaving the core reaches the wall/divertor. Each wall hit returns a neutral with
    probability R (else it is absorbed or pumped). A returned neutral is ionized inside the
    separatrix with probability eta_core; otherwise it is ionized in the SOL and goes back to the
    wall. So a lost core ion comes back to the core through the wall with probability
        f_r = eta R / (1 - R (1 - eta))
    and is removed (pumped/absorbed, then reprocessed) with probability 1 - f_r. In steady state
    pellets replace exactly the removed share, so f_r is also the share of core ions that came
    from the wall (unpolarized)."""
    return eta_core * R / (1 - R * (1 - eta_core))


def polarized_gain(P_D0, P_T0, d_abl, d_pl, f_r):
    """sigma gain 1 + P_D P_T / 2 with each spin diluted by ablation/edge loss, in-plasma
    depolarization and unpolarized recycled fuel (both species see the same f_r)."""
    PD = P_D0 * (1 - d_abl) * (1 - d_pl) * (1 - f_r)
    PT = P_T0 * (1 - d_abl) * (1 - d_pl) * (1 - f_r)
    return 1 + 0.5 * PD * PT, PD, PT


def evaluate(pt, li=False, verbose=True):
    R = pt["R_li"] if li else pt["R_wall"]
    f_r = recycled_share(R, pt["eta_core"])
    G, PD, PT = polarized_gain(pt["P_D0"], pt["P_T0"], pt["d_abl"], pt["d_pl"], f_r)
    P_fus = P_FUS_ARC * G         # fixed beta: same fuel pressure, reactivity scaled by G
    # fuel flow and polarizer loads
    burn = P_fus * 1e6 / (17.59 * ph.MEV)             # T burned per s
    # TBE is given for the ordinary wall; pellet throughput = Gamma_core (1 - f_r), so an
    # absorbing edge raises the throughput (and lowers TBE) by (1 - f_r) / (1 - f_r_wall)
    f_r_wall = recycled_share(pt["R_wall"], pt["eta_core"])
    proc_ratio = (1 - f_r) / (1 - f_r_wall)
    TBE = pt["TBE"] / proc_ratio
    T_feed_g_s = burn / TBE * M_T_G / 6.022e23
    T_hold_g = T_feed_g_s * pt["dwell_s"]
    q_cold_W = T_hold_g * T_DECAY_W_PER_G + pt["q_static_W"]
    P_cryo = q_cold_W * pt["W_per_W_1K"] / 1e6          # MW electric
    P_dnp = pt["P_dnp_kW"] / 1e3 / 0.3                   # gyrotron wall-plug 0.3 [invented]
    extra = {"polarizer refrigeration": P_cryo, "DNP microwaves + magnet": P_dnp + 0.1}
    asm_fuel = 15.2 / 2000 * P_fus                      # plant.py fuel-cycle load at this P_fus
    if li:
        extra["extra fuel processing (Li)"] = asm_fuel * (proc_ratio - 1) * pt["proc_share"]
        extra["Li loop pumps + extraction"] = pt["P_li_MW"]
    arc = lg.arc_reference()
    c = lg.Concept(P_fus=P_fus, P_heat=arc.P_heat, eta_heat=arc.eta_heat, R_eq=arc.R_eq,
                   extra_recirc=extra, name="ARC + polarized fuel" + (" + Li divertor" if li else ""))
    r = lg.evaluate(c)
    if verbose:
        print(f"   wall R {R:.3f}, eta_core {pt['eta_core']:.2f} -> recycled share f_r {f_r:.3f}")
        print(f"   core polarization P_D {PD:.3f}, P_T {PT:.3f} -> sigma gain {G:.3f}, P_fus {P_fus:.0f} MW")
        print(f"   pellet throughput x{proc_ratio:.2f} of ordinary-wall case")
        print(f"   T feed {T_feed_g_s*1e3:.1f} mg/s at TBE {TBE:.4f}, T in polarizer {T_hold_g:.1f} g, "
              f"cold load {q_cold_W:.1f} W -> {P_cryo*1e3:.0f} kW electric")
        print("   " + lg.report(r).replace("\n", "\n   "))
    return r, G, f_r


POINTS = {
    # P_D0: HD frozen-spin best ~0.4 (Sandorfi 1703.06165); DT under radiolysis unmeasured.
    # eta_core: share of recycled neutrals ionized inside the separatrix; small in a dense,
    # opaque reactor SOL [invented, order set by ITER-class edge modelling, not checked here].
    # proc_share: share of the fuel-cycle load that scales with throughput [invented].
    "pessimistic": dict(P_D0=0.2, P_T0=0.4, d_abl=0.3, d_pl=0.07, eta_core=0.10, R_wall=0.995, R_li=0.8,
                        TBE=0.01, dwell_s=1800, q_static_W=5, W_per_W_1K=3000, P_dnp_kW=200,
                        proc_share=1.0, P_li_MW=5.0),
    "nominal": dict(P_D0=0.4, P_T0=0.6, d_abl=0.1, d_pl=0.05, eta_core=0.05, R_wall=0.99, R_li=0.5,
                    TBE=0.02, dwell_s=900, q_static_W=3, W_per_W_1K=2000, P_dnp_kW=100,
                    proc_share=0.5, P_li_MW=3.0),
    "optimistic": dict(P_D0=0.6, P_T0=0.8, d_abl=0.0, d_pl=0.02, eta_core=0.02, R_wall=0.98, R_li=0.2,
                       TBE=0.05, dwell_s=600, q_static_W=2, W_per_W_1K=1000, P_dnp_kW=50,
                       proc_share=0.3, P_li_MW=1.5),
}


def main():
    print("ARC bar:", lg.report(lg.evaluate(lg.arc_reference())))
    print()
    print("r1 reference: gain 1 + P_D P_T (1-f_r)^2 / 2 at P_D 0.4, P_T 0.8:",
          ", ".join(f"f_r {f}: {1 + 0.5*0.4*0.8*(1-f)**2:.3f}" for f in (0.0, 0.3, 0.5)))
    print()
    best = {}
    for name, pt in POINTS.items():
        for li in (False, True):
            print(f"== {name}, {'low-recycling Li divertor' if li else 'pellets only, ordinary wall'}")
            r, G, f_r = evaluate(pt, li)
            best[(name, li)] = (r["Q_eng"], G)
            print()
    print("Gain needed to reach Q_eng 2.0 on ARC (pellets only):")
    lo, hi = 1.0, 1.5
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        arc = lg.arc_reference()
        r = lg.evaluate(lg.Concept(P_fus=P_FUS_ARC * mid, P_heat=arc.P_heat, eta_heat=arc.eta_heat, R_eq=arc.R_eq))
        lo, hi = (mid, hi) if r["Q_eng"] < 2.0 else (lo, mid)
    print(f"   sigma gain {mid:.3f}, i.e. P_D P_T (core) >= {2*(mid-1):.3f}")
    print()
    print("Single-assumption sensitivity around nominal (Li divertor) -> Q_eng")
    nom = POINTS["nominal"]
    for label, ch in (("P_D0 0.6", dict(P_D0=0.6)), ("P_T0 0.8", dict(P_T0=0.8)),
                      ("P_D0 0.6, P_T0 0.8", dict(P_D0=0.6, P_T0=0.8)),
                      ("P_D0 0.8, P_T0 0.9", dict(P_D0=0.8, P_T0=0.9)),
                      ("d_abl 0.0, d_pl 0.0", dict(d_abl=0.0, d_pl=0.0)),
                      ("R_li 0.2", dict(R_li=0.2)), ("R_li 0.8", dict(R_li=0.8)),
                      ("proc_share 0", dict(proc_share=0.0)), ("proc_share 1", dict(proc_share=1.0)),
                      ("eta_core 0.02", dict(eta_core=0.02))):
        r, G, f_r = evaluate({**nom, **ch}, True, verbose=False)
        print(f"   {label:22s} f_r {f_r:.3f} gain {G:.3f}  Q_eng {r['Q_eng']:.2f}")
    print()
    print("Kill line: Q_eng (nominal, Li edge, free processing) against source polarization product")
    for pd, pt_ in ((0.4, 0.6), (0.5, 0.8), (0.6, 0.8)):
        r, G, f_r = evaluate({**nom, "P_D0": pd, "P_T0": pt_, "proc_share": 0.0}, True, verbose=False)
        print(f"   P_D0 P_T0 {pd*pt_:.2f}: gain {G:.3f}  Q_eng {r['Q_eng']:.2f}")
    print()
    for li in (True, False):
        print(("SUMMARY (mechanism: polarized pellets + Li edge) Q_eng " if li else
               "SUMMARY (polarized pellets, ordinary wall)       Q_eng ") +
              "  ".join(f"{k} {best[(k, li)][0]:.2f} (gain {best[(k, li)][1]:.3f})" for k in POINTS))


if __name__ == "__main__":
    main()
