"""c1-velocity-matched-channeling: p-B11 alphas are born at almost exactly the speed of the held 0.6-0.7 MeV proton
beam, so the wave that holds the beam (an RF bucket with phase velocity v_b) could be driven by the alphas
themselves (alpha channeling, Fisch & Rax 1992) instead of from the wall plug. Multiplier on c1-held-resonant-beam.

Run from the repo root:  .envs/sys/bin/python research/invent/c1-velocity-matched-channeling/model.py  (~10 s)

Chain:
  1. speed match: alpha mean energy 8.68/3 MeV -> v_alpha; proton energy with the same speed; M2's p-B11 optimum
     beam energy (near the 0.6 MeV CM resonance) -> ratio;
  2. a fraction f_ch of alpha power is moved into the bucket wave (channeling: alphas diffuse down in energy and out
     in radius; Fisch & Rax, Phys. Rev. Lett. 69 (1992) 612), a fraction eps_par of that wave power is lost on
     electrons and background ions (parasitic Landau/cyclotron damping); the rest replaces wall-plug drive;
  3. Liouville/Gardner ceiling: a Hamiltonian wave can at most take the alpha free energy, f_ch <= 1
     (Gardner, Phys. Fluids 6 (1963) 839; Hay, Schiff & Fisch, Phys. Plasmas 22 (2015) 102108);
  4. the multiplier on the drive is 1/(1 - f_ch (1-eps_par) Q_sci): it cannot exceed 1/(1-Q_sci), so a
     held beam with Q_sci << 1 cannot be rescued by recycling its own fusion output;
  5. alpha confinement: gyroradius and slowing-down time against the device and the channeling time.
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph                                    # noqa: E402
from ledger import Concept, evaluate                     # noqa: E402
from reactor.plant import Assumptions                    # noqa: E402

_spec = importlib.util.spec_from_file_location("hrb", os.path.join(HERE, "..", "c1-held-resonant-beam", "model.py"))
hrb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hrb)

E_CH, AMU, MEV = ph.E_CH, ph.AMU, ph.MEV
M_A, M_P = 4.0026 * AMU, 1.007 * AMU

CH = {   # channeling inputs: fraction of alpha power into the bucket wave; parasitic loss of that wave power
    "pessimistic": dict(f_ch=0.03, eps_par=0.5),
    "nominal": dict(f_ch=0.10, eps_par=0.3),
    "optimistic": dict(f_ch=0.30, eps_par=0.1),
}


def ledger_ch(fuel, Eb, Te, x_b, ne, p, f_ch, eps_par, name):
    """c1-held-resonant-beam ledger with a fraction f_ch(1-eps_par) of charged-product power fed to the beam."""
    q = hrb.point(fuel, Eb, Te, x_b, ne, p)
    V = q["V"]
    W = lambda k: q[k] * V * 1e-6               # noqa: E731
    P_into_beam = f_ch * (1 - eps_par) * W("P_ch")
    P_drive = max(0.0, W("P_abs") - P_into_beam)            # what the wall plug still has to deliver
    P_lost_wave = f_ch * eps_par * W("P_ch")                  # heats electrons/ions -> leaves via end loss / ORC
    P_dc_el = (p["eta_p"] * (1 - f_ch) * W("P_ch") + p["eta_i"] * (W("P_bi") + W("P_sc"))
               + p["eta_e"] * (W("P_end") + P_lost_wave))
    nonneutron = W("P_ch") + P_drive    # energy conservation: (1-f_ch)P_ch + P_abs + f_ch eps P_ch = P_ch + P_drive
    P_coil = hrb.coil_power(q["B"], hrb.GEOM["a"] + 0.05, 0.10, 1.0) * 1e-6
    extra = {k: v * 1e-3 for k, v in hrb.BOP_KW.items()}
    extra["coil cooling water (3 % of coil heat)"] = 0.03 * P_coil
    extra["channeling wave launcher idle"] = 0.5e-3             # [invented] 0.5 kW
    # ledger: drive power enters as P_heat/eta_heat; its non-neutron sum is P_ch + P_heat, which matches the
    # converter inputs above (beam drag P_abs is fed by P_drive plus the channeled alpha power)
    c = Concept(P_fus=W("P_fus"), f_n=0.0, M_n=1.0, f_dc=1.0, eta_dc=P_dc_el / nonneutron, dc_waste_to_turbine=1.0,
                P_heat=P_drive, eta_heat=p["eta_rf"], superconducting=False, P_coil_resistive=P_coil, R_eq=1.0,
                eta_th=p["eta_th"], extra_recirc=extra, name=name)
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    return q, r, P_coil, P_into_beam


def main():
    print("== c1-velocity-matched-channeling (multiplier on the c1-held-resonant-beam p-B11 point) ==")
    E_a = 8.68 / 3 * MEV
    v_a = np.sqrt(2 * E_a / M_A)
    E_p_match = 0.5 * M_P * v_a ** 2 / (1e3 * E_CH)
    print(f"-- 1. speed match: mean alpha {E_a/MEV:.2f} MeV, v {v_a:.4g} m/s; proton at the same speed {E_p_match:.0f} keV (lab)")
    tau_s_rows = []
    res = {}
    for pname, p in hrb.POINTS.items():
        Qs, Eb, Te, x_b = hrb.best_ratios("pB", p)
        ne = hrb.best_density("pB", Eb, Te, x_b, p)
        v_b = np.sqrt(2 * Eb * 1e3 * E_CH / M_P)
        q0, r0, _ = hrb.ledger_point("pB", Eb, Te, x_b, ne, p, "base")
        c = CH[pname]
        q, r, P_coil, P_in = ledger_ch("pB", Eb, Te, x_b, ne, p, c["f_ch"], c["eps_par"], f"pB + channeling ({pname})")
        _, r_ceil, _, _ = ledger_ch("pB", Eb, Te, x_b, ne, p, 1.0, 0.0, "Gardner ceiling")
        mult = 1 / (1 - c["f_ch"] * (1 - c["eps_par"]) * q["Q_sci"])
        # alpha gyroradius and slowing-down on electrons (Stix 1972), alpha A=4, Z=2
        rho_a = M_A * v_a / (2 * E_CH * q["B"])
        lnLe = ph.lnlambda_e(ne, Te)
        tau_sa = 6.27e8 * 4 * (Te * 1e3) ** 1.5 / (4 * ne * 1e-6 * lnLe)
        res[pname] = (q, r0, r, r_ceil, mult)
        print(f"\n-- {pname}: base p-B11 E_beam {Eb:.0f} keV (v_b/v_alpha {v_b/v_a:.3f}), Te {Te:.0f} keV, n_e {ne:.3g}, "
              f"B {q['B']:.2f} T, Q_sci {q['Q_sci']:.3f}")
        print(f"   alpha gyroradius {rho_a*100:.1f} cm vs plasma radius {hrb.GEOM['a']*100:.0f} cm; alpha slowing on electrons "
              f"{tau_sa*1e3:.3g} ms (channeling must act faster)")
        print(f"   f_ch {c['f_ch']}, eps_par {c['eps_par']}: alpha power into beam {P_in*1e3:.4g} kW of P_abs {q['P_abs']*q['V']*1e-3:.4g} kW; "
              f"drive multiplier {mult:.4f} (ceiling 1/(1-Q_sci) = {1/(1-q['Q_sci']):.4f})")
        print(f"   Q_eng: base {r0['Q_eng']:.4g} -> with channeling {r['Q_eng']:.4g}; Gardner ceiling (f_ch 1, no loss) "
              f"{r_ceil['Q_eng']:.4g}")
        p_dc, p_dr = p["eta_p"] - c["eps_par"] * p["eta_e"], (1 - c["eps_par"]) / p["eta_rf"]
        print(f"   per W of alpha power channeled: drive saved {p_dr:.3f} W(e) of recirc, direct-conversion electric lost "
              f"{p_dc:.3f} W(e) of gross -> channeling raises Q_eng only if Q_eng > {p_dc/p_dr:.3f} (thermal recovery aside)")
        print(f"   Q_sci counted on wall-plug drive: {q['Q_sci']:.4f} -> {q['Q_sci']*mult:.4f}")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1])[:4]:
            print(f"      {k:42s} {v*1e3:10.4g} kW")

    print("\n-- 2. the best p-B11 held beam anywhere in c1-held-resonant-beam (tau_e -> infinity, other inputs optimistic)")
    p = dict(hrb.POINTS["optimistic"], tau_e=1e6)
    Qs, Eb, Te, x_b = hrb.best_ratios("pB", p)
    ne = hrb.best_density("pB", Eb, Te, x_b, p)
    q0, r0, _ = hrb.ledger_point("pB", Eb, Te, x_b, ne, p, "base")
    _, r_ceil, _, _ = ledger_ch("pB", Eb, Te, x_b, ne, p, 1.0, 0.0, "Gardner ceiling")
    print(f"   Q_sci {q0['Q_sci']:.3f} (E_beam {Eb:.0f} keV, Te {Te:.0f} keV): drive multiplier ceiling {1/(1-q0['Q_sci']):.3f}; "
          f"Q_eng {r0['Q_eng']:.4g} -> {r_ceil['Q_eng']:.4g} at the Gardner ceiling")
    print("   self-sustained holding (no wall-plug drive) needs f_ch (1-eps_par) >= 1/Q_sci = "
          f"{1/q0['Q_sci']:.2f} > 1: forbidden")

    print("\n-- summary")
    for pname in hrb.POINTS:
        q, r0, r, r_ceil, mult = res[pname]
        print(f"   {pname:12s} p-B11 Q_sci {q['Q_sci']:.3f}  Q_eng base {r0['Q_eng']:.4g} -> {r['Q_eng']:.4g} "
              f"(x{r['Q_eng']/r0['Q_eng']:.3f}); ceiling {r_ceil['Q_eng']:.4g}")
    return res


if __name__ == "__main__":
    main()
