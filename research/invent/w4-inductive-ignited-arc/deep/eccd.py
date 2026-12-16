"""Reduced ECCD model for the W4 island-control study: deposition width and current per MW at 258 GHz, 9.2 T.

This is NOT a TORBEAM-class beam tracer. No beam tracer (TORBEAM, GRAY, TORAY) is installed here and none
could be built inside the compute budget, so the width and efficiency come from a reduced model:

  width   Gaussian-beam optics for a focused launcher (Goldsmith, "Quasioptical Systems", IEEE Press 1998,
          Ch. 2: waist w0 = lambda d / (pi w_m) for a mirror of beam radius w_m focusing over distance d)
          [measured physics, invented launcher numbers], projected onto the flux-surface normal at an angle
          theta [invented], plus an absorption-layer width delta_abs added in quadrature for relativistic and
          Doppler broadening [invented, 1-3 cm, chosen to bracket the few-cm design widths of ITER-class
          upper launchers; no ray tracing behind it].
  current Luce et al., Phys. Rev. Lett. 83, 4550 (1999): dimensionless efficiency
          zeta = 3.27 I[A] R[m] n_e[1e19 m^-3] / (P[W] T_e[keV]). Measured DIII-D values 0.15-0.30 for
          off-axis ECCD (Prater, Phys. Plasmas 11, 2349 (2004), review) [extrapolated to ARC; trapping at the
          ARC rational surfaces (eps 0.03-0.10) is weaker than at the DIII-D ones, relativistic effects at
          20-25 keV are stronger and are not modelled].
  profile j_EC(x) = j0 exp(-4 ln2 x^2 / delta^2), delta the FWHM (the convention of the modified Rutherford
          equation used in mre.py: Nelson et al., Fusion Eng. Des. (2019), OSTI 1511826, Eqs. 1-2);
          I_EC = j0 2 pi kappa r delta sqrt(pi / (4 ln2)) for a thin elliptic shell of minor radius r.

Fundamental O-mode at 258 GHz: f_ce = 27.99 GHz/T * B, so 9.2 T on axis gives 257.5 GHz and the cold
resonance is a near-vertical layer through the magnetic axis; an upper launcher reaches the q = 3/2 and q = 2
surfaces where the (Doppler-shifted) layer cuts them above the axis. O-mode cutoff density
n_c = eps0 m_e (2 pi f)^2 / e^2 = 8.3e20 m^-3, far above the ARC 1.3-1.5e20 m^-3, so access is open.
"""
import numpy as np

C = 2.99792458e8
EPS0 = 8.8541878128e-12
ME = 9.1093837015e-31
QE = 1.602176634e-19


def f_ce(B):
    """Electron cyclotron frequency (Hz)."""
    return QE * B / (2 * np.pi * ME)


def o_cutoff(f):
    """O-mode cutoff density (m^-3)."""
    return EPS0 * ME * (2 * np.pi * f) ** 2 / QE ** 2


def waist(f, d, w_m):
    """Focused Gaussian-beam 1/e field radius at the focus (m): lambda d / (pi w_m)."""
    lam = C / f
    return lam * d / (np.pi * w_m)


def beam_radius_at(f, w0, z):
    """Gaussian-beam radius at distance z from the waist."""
    zR = np.pi * w0 ** 2 / (C / f)
    return w0 * np.sqrt(1 + (z / zR) ** 2)


def delta_ec(w_beam, theta_deg=20.0, delta_abs=0.02):
    """FWHM of j_EC across the flux surface (m), j_EC taken proportional to the absorbed power density.
    Power density exp(-2 x^2 / w^2) has FWHM w sqrt(2 ln2); projected at theta it is that / cos(theta)."""
    d_opt = np.sqrt(2 * np.log(2)) * w_beam / np.cos(np.radians(theta_deg))
    return float(np.hypot(d_opt, delta_abs))


def I_per_P(zeta, R, n19, T_keV):
    """Driven current per absorbed power (A/W), Luce 1999 definition inverted."""
    return zeta * T_keV / (3.27 * R * n19)


def j_peak(I, kappa, r, delta):
    """Peak ECCD current density (A/m^2) of a Gaussian shell of FWHM delta at minor radius r."""
    return I / (2 * np.pi * kappa * r * delta * np.sqrt(np.pi / (4 * np.log(2))))


def nominal(f=258e9, d=2.5, w_m=0.05, theta_deg=20.0, delta_abs=0.02):
    """Nominal launcher [invented]: 5 cm beam radius on the last mirror, focus 2.5 m away at the surface."""
    w0 = waist(f, d, w_m)
    return dict(w0=w0, delta=delta_ec(w0, theta_deg, delta_abs), lam=C / f)


if __name__ == "__main__":
    print(f"f_ce at 9.2 T: {f_ce(9.2)/1e9:.1f} GHz; O-mode cutoff at 258 GHz: {o_cutoff(258e9):.2e} m^-3")
    nm = nominal()
    print(f"lambda {nm['lam']*1e3:.2f} mm, waist {nm['w0']*100:.2f} cm, delta_EC {nm['delta']*100:.2f} cm")
    for wm in (0.03, 0.05, 0.08):
        for da in (0.01, 0.02, 0.03):
            w0 = waist(258e9, 2.5, wm)
            print(f"  w_m {wm*100:.0f} cm  delta_abs {da*100:.0f} cm -> w0 {w0*100:.2f} cm, delta_EC "
                  f"{delta_ec(w0, 20, da)*100:.2f} cm")
    for z in (0.15, 0.3):
        print(f"  beam radius {z*100:.0f} cm off focus: {beam_radius_at(258e9, nm['w0'], z)*100:.2f} cm")
    print(f"I/P at zeta 0.2, R 4.4 m, n 1.4e20, T 24 keV: {I_per_P(0.2, 4.4, 14.0, 24.0)*1e3:.1f} kA/MW")
