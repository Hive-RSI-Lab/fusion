"""Re-run the ledger with the simulated tube efficiency.

eta_k is the total tube efficiency at the run point from collector_run.py (P_out / (P_beam - P_rec),
cavity copper loss included through Q0).  Chain as in refute.py: eta_ps 0.95, line 0.76, auxiliaries 2 %
of the DC input (refute.q_with_aux; the critique's nominal, [extrapolated] there).  Own auxiliary estimate
reported as a sensitivity (solenoid from the long-solenoid formula, heater and pumps [invented]).
Run from the repo root:  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/ledger_deep.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import refute as rf  # noqa: E402
import kly1d as K  # noqa: E402
import collector_run as CR  # noqa: E402

ETA_PS, ETA_TR, F_AUX = 0.95, 0.76, 0.02


def solenoid_kw(B, L=0.8, r_bore=0.03, t=0.04, lam=0.7, rho=2.0e-8):
    """Long-solenoid ohmic power: B = mu0 J lam t  ->  P = rho B^2 2 pi r_m L / (mu0^2 lam t)
    (copper at ~60 C, rho 2.0e-8 Ohm m [measured, CRC handbook]; bore, build, packing lam and the
    ~0.8 m interaction length [invented]).  Gives the order of magnitude only."""
    mu0 = 4e-7 * math.pi
    rm = r_bore + t / 2
    return rho * B ** 2 * 2 * math.pi * rm * L / (mu0 ** 2 * lam * t) / 1e3


def main():
    cr = json.load(open(os.path.join(HERE, "collector_results.json")))
    rows = []
    for e in cr["chosen"]:
        for lab in ("sat", "out0.5", "out1.0", "drv-1", "drv-2"):
            if lab not in e["pts"]:
                continue
            p = e["pts"][lab]
            rows.append((e["K_uP"], e["n"], e["S"], lab, p["eta_out"], p["eta_tube"], p["eta_tube_ideal"],
                         p["f_back"], p["P_rec"], p["Pout"], bool(e.get("within_limit", True))))
    print("K_uP n S point   eta_out eta_tube(2-D) eta_tube(ideal) back  Q_eng(2-D, aux 2%)")
    for r in rows:
        eta, q = rf.q_with_aux(ETA_PS, r[5], ETA_TR, F_AUX)
        print(f"{r[0]:.1f}  {r[1]:2d} {r[2]} {r[3]:7s} {r[4]:.3f}   {r[5]:.3f}         {r[6]:.3f}        "
              f"{r[7]:.3f}  {q:.3f}")
    run = [r for r in rows if r[3] == "out1.0"]
    n_ok = sum(r[10] for r in run)
    print(f"\ncollectors within the 0.5 % back-streaming limit at every run point: {n_ok} of {len(run)}")
    # headline: best eta_tube at 1 dB output back-off, back-streaming reported next to it (no collector met
    # the limit, so the limit cannot be used as a filter); alternative: the lowest back-streaming collector.
    best = max(run, key=lambda r: r[5])
    eta, q = rf.q_with_aux(ETA_PS, best[5], ETA_TR, F_AUX)
    print(f"best at 1 dB output back-off: K={best[0]} n={best[1]} S={best[2]} eta_tube {best[5]:.4f}"
          f" (back-streaming {best[7]*100:.1f} %) -> eta_LH {eta:.4f}, Q_eng {q:.3f}")
    low = min(run, key=lambda r: (round(r[7], 6), -r[5]))
    eta_l, q_l = rf.q_with_aux(ETA_PS, low[5], ETA_TR, F_AUX)
    print(f"lowest back-streaming at 1 dB output back-off: K={low[0]} n={low[1]} S={low[2]} eta_tube {low[5]:.4f}"
          f" (back-streaming {low[7]*100:.1f} %) -> Q_eng {q_l:.3f}")
    worst = min(run, key=lambda r: r[5])
    print(f"worst chosen collector at 1 dB output back-off: K={worst[0]} n={worst[1]} S={worst[2]} eta_tube"
          f" {worst[5]:.4f} -> Q_eng {rf.q_with_aux(ETA_PS, worst[5], ETA_TR, F_AUX)[1]:.3f}")
    # no depressed collector at all: eta_k = eta_out
    nodep = max(run, key=lambda r: r[4])
    print(f"no depressed collector (eta_k = eta_out), best design: {nodep[4]:.4f} -> Q_eng "
          f"{rf.q_with_aux(ETA_PS, nodep[4], ETA_TR, F_AUX)[1]:.3f}")
    sat = [r for r in rows if r[3] == "sat"]
    bs = max(sat, key=lambda r: r[5])
    print(f"at saturation (no headroom), best: eta_tube {bs[5]:.4f} (back-streaming {bs[7]*100:.1f} %) -> Q_eng "
          f"{rf.q_with_aux(ETA_PS, bs[5], ETA_TR, F_AUX)[1]:.3f}")
    _, q_bar = rf.q_with_aux(ETA_PS, 0.61, ETA_TR, F_AUX)
    print(f"bar check: eta_k 0.61 -> Q_eng {q_bar:.3f}")
    # own auxiliary estimate for this tube
    tube = K.Tube(K_uP=best[0])
    B = 1.5 * CR.brillouin(tube)
    p_sol = solenoid_kw(B)
    P_dc = best[9] / best[5]
    f_own = (p_sol + 1.0 + 0.5 + 0.01 * (P_dc - best[9]) / 1e3) / (P_dc / 1e3)   # heater 1 kW, pumps 0.5 kW,
    #                                     collector-cooling pumps 1 % of the rejected heat  [invented]
    eta2, q2 = rf.q_with_aux(ETA_PS, best[5], ETA_TR, f_own)
    print(f"own aux estimate: solenoid {p_sol:.1f} kW at B = {B*1e3:.0f} mT, f_aux {f_own*100:.2f} %"
          f" -> Q_eng {q2:.3f}")
    for f_aux in (0.01, 0.03):
        print(f"  aux {f_aux*100:.0f} %: Q_eng {rf.q_with_aux(ETA_PS, best[5], ETA_TR, f_aux)[1]:.3f}")
    for tr in (0.70, 0.83):
        print(f"  line {tr}: Q_eng {rf.q_with_aux(ETA_PS, best[5], tr, F_AUX)[1]:.3f}")
    # 1-D optimism: 2-D/3-D codes read a few points below 1-D disk codes (deep.md).  The RF power lost goes
    # to the collector; counting none of it as recovered gives the conservative bound.
    for de in (0.03, 0.05):
        eta_low = (best[9] - de * tube.P_beam) / P_dc
        print(f"  eta_out -{de:.2f} (no extra recovery): eta_tube {eta_low:.3f}, Q_eng "
              f"{rf.q_with_aux(ETA_PS, eta_low, ETA_TR, F_AUX)[1]:.3f}")
    json.dump(dict(rows=rows, best=best, Q_eng=q, eta_LH=eta, f_aux_own=f_own, Q_eng_own_aux=q2,
                   lowest_back=low, Q_eng_lowest_back=q_l, Q_eng_bar=q_bar, n_within_limit=n_ok),
              open(os.path.join(HERE, "ledger_deep.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
