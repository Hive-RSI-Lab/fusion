"""Reference values for the validation tests, computed here rather than copied from tables."""
import cmath, math
import numpy as np
from scipy.special import wofz


def Zfun(z):
    """Plasma dispersion function Z(z) = i sqrt(pi) w(z) (Fried & Conte)."""
    return 1j * math.sqrt(math.pi) * wofz(z)


def landau_root(klam, guess=None):
    """Least-damped Langmuir root of 1 - Z'(zeta)/(2 k^2 lD^2) = 0, zeta = omega/(sqrt2 k vth).
    Returns (omega/wp, gamma/wp)."""
    def D(w):
        z = w / (math.sqrt(2) * klam)
        Zp = -2 * (1 + z * Zfun(z))
        return 1 - Zp / (2 * klam**2)
    w = guess if guess is not None else complex(math.sqrt(1 + 3 * klam**2), -0.01)
    for _ in range(100):                      # secant/Newton on complex omega
        h = 1e-7
        f = D(w); d = (D(w + h) - f) / h
        dw = f / d
        w -= dw
        if abs(dw) < 1e-13:
            break
    return w.real, w.imag


def two_stream_root(x):
    """Symmetric cold two-stream, beams +-v0 each with half the density, x = k v0/wp.
    omega^2 = [(2x^2+1) - sqrt(8x^2+1)]/2; returns (Re omega, gamma) in wp units."""
    w2 = ((2 * x * x + 1) - math.sqrt(8 * x * x + 1)) / 2
    r = cmath.sqrt(w2)
    return abs(r.real), abs(r.imag)


def bosch_hale_dt_sigma(E_keV):
    """D-T fusion cross section (mb -> m^2), Bosch & Hale 1992, E = CM energy in keV, valid 0.5-550 keV."""
    BG = 34.3827
    A = [6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0]
    B = [6.38e1, -9.95e-1, 6.981e-5, 1.728e-4]
    E = np.asarray(E_keV, float)
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * np.exp(BG / np.sqrt(E))) * 1e-31   # mb -> m^2


def bosch_hale_dt_reactivity(T_keV):
    """Maxwellian D-T <sigma v> (cm^3/s -> m^3/s), Bosch & Hale 1992, T in keV, valid 0.2-100 keV."""
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    T = np.asarray(T_keV, float)
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG**2 / (4 * th)) ** (1 / 3)
    return C1 * th * np.sqrt(xi / (mrc2 * T**3)) * np.exp(-3 * xi) * 1e-6


def bosch_hale_ddn_sigma(E_keV):
    """D(d,n)He-3 cross section (mb -> m^2), Bosch & Hale 1992 Table IV, E = CM energy in keV, valid 0.5-4900 keV.
    Same coefficients as WarpX's BoschHaleFusionCrossSection.H (B_G there comes from the masses, 31.397)."""
    BG = 31.3970
    A = [5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9]
    E = np.asarray(E_keV, float)
    S = A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))
    return S / (E * np.exp(BG / np.sqrt(E))) * 1e-31


def bosch_hale_ddp_sigma(E_keV):
    """D(d,p)T cross section (mb -> m^2), Bosch & Hale 1992 Table IV, E = CM energy in keV, valid 0.5-5000 keV."""
    BG = 31.3970
    A = [5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10]
    E = np.asarray(E_keV, float)
    S = A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))
    return S / (E * np.exp(BG / np.sqrt(E))) * 1e-31


def mirror_loss_fraction(R):
    """Fraction of an isotropic population inside the loss cone of a mirror with ratio R."""
    return 1 - math.sqrt(1 - 1 / R)


if __name__ == "__main__":
    for kl in (0.3, 0.4, 0.5):
        print("landau", kl, landau_root(kl))
    print("two-stream max", two_stream_root(math.sqrt(3 / 8)))
    print("BH sigma_DT(64 keV) [b]", bosch_hale_dt_sigma(64.0) * 1e28)
    print("BH sigma_DDn(20 keV cm) [mb]", bosch_hale_ddn_sigma(20.0) * 1e31)
    print("loss frac R=4", mirror_loss_fraction(4))
