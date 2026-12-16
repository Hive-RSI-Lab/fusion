"""Design parameterisation for the 1-D klystron optimiser.

Vector x = [log10 P_in(W), psi_in, df_2 .. df_{n-1}, psi_out, log10 Qext_out, l_1 .. l_{n-1}]
  psi   : cavity detuning angle, Z = R_sh/(1 + i tan psi) (psi < 0: tuned above the drive frequency)
  df    : idler resonance minus drive frequency [MHz]; tan psi = -2 Q0 df / f (idlers are unloaded)
  l_k   : centre-to-centre drift k in units of the reduced plasma wavelength lam_q
Optional h2 = index of one idler run at the 2nd harmonic (core-stabilisation-type bunching).
"""
import math

import numpy as np


def layout(n, h2=None):
    return dict(n=n, h2=h2)


def bounds(tube, n):
    zG, _ = tube.gap_profile(1)
    lmin = 1.05 * (zG[-1] - zG[0]) / tube.lam_q
    b = [(-4.0, 3.0), (-0.3, 0.3)] + [(-60.0, 400.0)] * (n - 2) + [(-0.6, 0.6), (0.8, 3.0)] + [(lmin, 0.55)] * (n - 1)
    return b


def unpack(tube, x, n, h2=None):
    x = np.asarray(x, float)
    Pin = 10 ** x[0]
    cavs = [dict(h=1, psi=x[1], Qext=tube.Qext_in)]
    for k in range(n - 2):
        h = 2 if (h2 is not None and k + 1 == h2) else 1
        Q0 = tube.Q0 / math.sqrt(h)
        psi = -math.atan(2 * Q0 * x[2 + k] * 1e6 / (h * tube.f))
        cavs.append(dict(h=h, psi=psi, Qext=None, df_MHz=x[2 + k]))
    cavs.append(dict(h=1, psi=x[n], Qext=10 ** x[n + 1]))
    drifts = list(x[n + 2:] * tube.lam_q)
    return cavs, drifts, Pin


def x_default(tube, n):
    """A conventional stagger-tuned start: idlers tuned progressively above f, penultimate high."""
    psi = list(np.linspace(60.0, 200.0, n - 2))
    ell = [0.12] * (n - 1)
    Rload = 0.8 * tube.V0 / (1.5 * tube.I0)          # output load line for V ~ 0.8 V0 at I1 ~ 1.5 I0
    Qext = Rload / tube.RQ
    return np.array([-1.0, 0.0] + psi + [0.0, math.log10(max(Qext, 8))] + ell)


def default_design(tube, n):
    return unpack(tube, x_default(tube, n), n)
