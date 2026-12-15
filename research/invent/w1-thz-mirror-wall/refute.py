"""Refutation of the THz-mirror first wall (W1, round r1).

Re-derives the effective wall reflectivity R_eff the mirror can reach with the losses the proposal
left out, and applies the SAME wall bookkeeping to the unmodified ARC vessel, so baseline and mirror
are compared on one model. Imports the proposer's model.py (unchanged).
Run from repo root:  .envs/sys/bin/python research/invent/w1-thz-mirror-wall/refute.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m  # noqa: E402
from ledger import BAR_Q_ENG  # noqa: E402

MU0, EPS0 = 4e-7 * np.pi, 8.854e-12
FCE = 28e9 * m.B0                       # 258 GHz on axis


def skin_um(f, rho):
    return np.sqrt(rho / (np.pi * f * MU0)) * 1e6


def band_absorptance(rho, harmonics=np.arange(2, 11)):
    """Normal-incidence Hagen-Rubens absorptance averaged over harmonics 2..10 of f_ce,
    weighted toward the low harmonics that carry the net loss (weight 1/l) [invented weighting]."""
    a = np.array([1 - m.hagen_rubens(l * FCE, rho) for l in harmonics])
    w = 1.0 / harmonics
    return float(np.sum(a * w) / np.sum(w))


def hammerstad(rough_over_skin):
    """Surface-roughness loss factor, Hammerstad & Jensen, IEEE MTT-S Int. Microwave Symp. Digest
    (1980) 407: K = 1 + (2/pi) arctan(1.4 (Delta/delta)^2), saturating at 2 [measured at GHz;
    extrapolated to THz]."""
    return 1 + 2 / np.pi * np.arctan(1.4 * rough_over_skin ** 2)


def r_eff(R_metal, f_open, f_abs):
    return R_metal * (1 - f_open) - f_abs


def q_of(Rb, Rn):
    return m.plant(m.p_syn(Rb) - m.p_syn(Rn), "")[0]["Q_eng"]


if __name__ == "__main__":
    print(f"ARC bar Q_eng (ledger): {m.evaluate(m.arc_reference())['Q_eng']:.3f}; bar {BAR_Q_ENG}")

    # ---- flaw 1: the metal is not 0.99 at the operating point
    # W resistivity at 900 K (FLiBe-cooled vessel runs ~800-900 K): ~2.9e-7 ohm m (CRC Handbook,
    # interpolated) [measured]. Transmutation (Re, Os) and displacement damage raise it further
    # [extrapolated; factor 1.3-2 is invented, no fluence-resolved W resistivity at ARC dose found].
    rho900 = 2.9e-7
    print("\nflaw 1: metal absorptance")
    for f_mult, lab in ((1.0, "fresh W, 900 K"), (1.5, "after transmutation/damage x1.5 [invented]"),
                        (2.0, "x2 [invented]")):
        a = band_absorptance(rho900 * f_mult)
        print(f"    {lab}: band-avg normal absorptance {a:.4f}, skin depth at 3 f_ce "
              f"{skin_um(3 * FCE, rho900 * f_mult):.2f} um")
    # hemispherical / normal absorptance for metals ~1.2-1.3 (Siegel & Howell, Thermal Radiation
    # Heat Transfer, ch. on metal emissivity: TM-polarisation 1/cos rise) [measured, IR]; use 1.25
    HEMI = 1.25
    # PFC roughness after erosion/redeposition is microns >> 0.3 um skin depth (He bubbles, fuzz,
    # grain etching) [measured in devices: e.g. Kajita et al., NF 49 (2009) 095005 for fuzz]
    for d in (0.3, 1.0, 3.0):
        print(f"    roughness/skin {d}: Hammerstad factor {hammerstad(d):.2f}")
    cases = {  # transmutation factor, roughness/skin
        "optimistic": (1.0, 0.5),
        "nominal": (1.5, 2.0),
        "pessimistic": (2.0, 5.0),
    }
    Rm = {}
    for k, (fm, rs) in cases.items():
        a = band_absorptance(rho900 * fm) * HEMI * hammerstad(rs)
        Rm[k] = 1 - a
        print(f"    R_metal {k}: 1 - {a:.4f} = {Rm[k]:.4f}  (proposer: 0.990 nom, 0.993 opt)")

    # ---- flaw 2: openings the proposal cannot close
    # divertor throat: a cut-off channel for 0.5-2.6 THz must be < lambda/2 = 0.06-0.3 mm wide,
    # which closes the pumping and plasma path; and the detached divertor plasma behind it absorbs.
    ne, Te = 1e21, 3.0                        # detached divertor volume [extrapolated, ITER/SOLPS class]
    lnL = 10.0
    nu_ei = 2.91e-12 * ne * lnL * Te ** -1.5   # s^-1, NRL formulary (2019) p.28 electron collision rate
    wpe2 = ne * (1.602e-19) ** 2 / (9.109e-31 * EPS0)
    print(f"\nflaw 2: detached divertor plasma n {ne:.0e} m^-3, T {Te} eV: f_pe "
          f"{np.sqrt(wpe2) / 2 / np.pi / 1e9:.0f} GHz, nu_ei {nu_ei:.2e} s^-1")
    for f in (0.5e12, 1.0e12, 2.0e12):
        w = 2 * np.pi * f
        alpha = nu_ei * wpe2 / w ** 2 / 3e8   # collisional (inverse-brems) power absorption, m^-1
        print(f"    {f / 1e12:.1f} THz: alpha {alpha:.2f} m^-1, one pass through 1 m leg absorbs "
              f"{1 - np.exp(-alpha):.2f} (two passes {1 - np.exp(-2 * alpha):.2f})")
    S_wall = 4 * np.pi ** 2 * m.R0 * m.A * np.sqrt((1 + m.KAPPA ** 2) / 2)
    # ARC double-null long-leg divertor (Kuang et al., FED 137 (2018) 221): two throats, width
    # 0.10-0.20 m each, around R ~ 2.8-3.3 m [extrapolated from the published geometry, not measured off CAD]
    for wth in (0.10, 0.15, 0.20):
        A_th = 2 * wth * 2 * np.pi * 3.0
        print(f"    divertor throats width {wth:.2f} m: {A_th:.1f} m^2 = {A_th / S_wall:.3f} of {S_wall:.0f} m^2 wall")
    # LHCD grill: 25 MW at ~30-50 MW/m^2 launcher density -> 0.5-0.8 m^2; a THz-blocking mesh plug in
    # a 5-8 GHz MW waveguide array is an arc and heat-load risk; count it open. [extrapolated]
    print(f"    LHCD grill 0.5-0.8 m^2 = {0.5 / S_wall:.4f}-{0.8 / S_wall:.4f} of wall")
    opens = {"optimistic": 0.025, "nominal": 0.040, "pessimistic": 0.060}
    absorbers = {"optimistic": 0.005, "nominal": 0.010, "pessimistic": 0.020}
    # nominal leaves 6.9 MW of ICRF -> the ICRF antenna and its Faraday screen stay; diagnostics, fuelling
    # and pumping ducts stay. [invented split]
    Reff = {k: r_eff(Rm[k], opens[k], absorbers[k]) for k in Rm}
    for k in Reff:
        print(f"    R_eff {k}: {Rm[k]:.4f} x (1 - {opens[k]}) - {absorbers[k]} = {Reff[k]:.3f}")

    # ---- flaw 3: the baseline must be computed on the same wall model
    # Unmodified ARC: same W vessel, same metal, open ports, unplugged divertor, LHCD + full ICRF
    # antennas, no THz chokes: open + absorbers higher by the amount the mirror claims to remove.
    print("\nflaw 3: consistent baseline (same metal, no chokes/plugs)")
    base_same_model = {k: r_eff(Rm[k], opens[k] + 0.02, absorbers[k] + 0.01) for k in Rm}
    for k in base_same_model:
        print(f"    unmodified-ARC R_w {k} on the proposer's own formula: {base_same_model[k]:.3f}")
    print("    Branch A: formula is right -> ARC's baseline is ~0.88-0.93, not 0.8; the mirror only gains the plug delta.")
    print("    Branch B: conventional R_w 0.8 is right -> the formula misses ~0.1 of per-bounce loss, which the")
    print("    mirror also carries unless it removes it; assume it removes half [invented].")

    print("\ncorrected points (Q_eng):")
    out = {}
    for k in ("pessimistic", "nominal", "optimistic"):
        Rn = Reff[k]
        qA = q_of(base_same_model[k], Rn)
        miss = 0.8 - base_same_model[k] if k != "optimistic" else 0.7 - base_same_model[k]
        Rb_B = 0.8 if k != "optimistic" else 0.7
        Rn_B = Rn + 0.5 * miss          # miss < 0: half the unmodelled loss stays
        qB = q_of(Rb_B, Rn_B) if Rn_B > Rb_B else q_of(Rb_B, Rb_B)
        out[k] = (qA, qB)
        print(f"    {k:11s}: A (base {base_same_model[k]:.3f} -> {Rn:.3f}) "
              f"saves {m.p_syn(base_same_model[k]) - m.p_syn(Rn):.1f} MW, Q {qA:.3f}; "
              f"B (base {Rb_B:.2f} -> {Rn_B:.3f}) saves {m.p_syn(Rb_B) - m.p_syn(Rn_B):.1f} MW, Q {qB:.3f}")
    nom = 0.5 * sum(out["nominal"])
    q_arc = m.evaluate(m.arc_reference())["Q_eng"]
    lo = q_arc                         # chokes/plugs buy nothing in service (fuzz, deposits, throat)
    # best consistent case: ARC really carries R_w 0.6 (ITER practice) and the mirror removes half of
    # the unmodelled per-bounce loss (branch B) with optimistic metal and openings
    Rn_hi = Reff["optimistic"] + 0.5 * (0.6 - base_same_model["optimistic"])
    hi = q_of(0.6, Rn_hi)
    print(f"    best consistent case: base 0.60 -> {Rn_hi:.3f}, saves {m.p_syn(0.6) - m.p_syn(Rn_hi):.1f} MW, Q {hi:.3f}")
    # proposer optimistic (base 0.6, f_open 0.008) with only the metal corrected: needs a divertor
    # throat that is closed to THz, which flaw 2 rules out; printed for reference, not used
    hi2 = q_of(0.6, r_eff(Rm["optimistic"], 0.008, 0.004))
    print(f"    (reference only) proposer optimistic with corrected metal, throat closed: Q {hi2:.3f}")
    print(f"\nwall reflectivity needed for the bar from base 0.8: ", end="")
    for Rn in np.arange(0.80, 0.999, 0.001):
        if q_of(0.8, Rn) >= BAR_Q_ENG:
            print(f"{Rn:.3f}")
            break
    else:
        print("not reachable")
    print(f"\nSUMMARY corrected Q_eng nominal {nom:.3f} low {lo:.3f} high {hi:.3f} (ARC {q_arc:.3f}, bar {BAR_Q_ENG})")
