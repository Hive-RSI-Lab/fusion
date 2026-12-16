"""On-axis field of the two ring magnets (DESIGN section 1).

An axially magnetised ring (outer radius b, inner radius a, length L, remanence
Br) has on its axis, at distance x from one face,

    B(x) = Br/2 * [f(x, b) - f(x, a)],
    f(x, R) = (x + L) / sqrt((x + L)^2 + R^2) - x / sqrt(x^2 + R^2).

Two rings sit outside the plasma ends, their near faces 28 mm and 15 mm from
the two ends of the 300 mm glass tube. z is measured from the glass end at the
grounded plate (3 mm inside the plate's inner face, past the gasket); the two
fields add on the axis.
"""

import math

BR_T = 1.30
RING_OD_MM = 50.8
RING_ID_MM = 6.35
RING_L_MM = 50.8
OFFSET_GROUND_MM = 28.0     # grounded-end magnet face outside the plasma end
OFFSET_CATHODE_MM = 15.0
GAP_MM = 300.0
BORE_MM = 47.0
R_MID_MM = 23.5             # half the bore: the flux tube at the mid-plane
PROBE_R_MM = 0.125           # 0.25 mm tungsten tip


def _f(x, r):
    return (x + RING_L_MM) / math.sqrt((x + RING_L_MM) ** 2 + r * r) \
        - x / math.sqrt(x * x + r * r)


def ring_t(x_mm, br=BR_T):
    """Field in tesla at x_mm from the face of one ring, on its axis."""
    b = RING_OD_MM / 2.0
    a = RING_ID_MM / 2.0
    return br / 2.0 * (_f(x_mm, b) - _f(x_mm, a))


def b_t(z_mm, br=BR_T, magnets=True):
    """Field in tesla at z_mm from the glass end at the grounded plate."""
    if not magnets:
        return 0.0
    return (ring_t(OFFSET_GROUND_MM + z_mm, br)
            + ring_t(OFFSET_CATHODE_MM + (GAP_MM - z_mm), br))


def b_mt(z_mm, **kw):
    return 1e3 * b_t(z_mm, **kw)


def b_min_mt(step=0.5):
    """(z, B) of the field minimum between the magnets."""
    best = (0.0, b_mt(0.0))
    z = 0.0
    while z <= GAP_MM:
        v = b_mt(z)
        if v < best[1]:
            best = (z, v)
        z += step
    return best


def mirror_ratios():
    """(ratio at the grounded end, ratio at the cathode end) against Bmin."""
    _, bmin = b_min_mt()
    return b_mt(0.0) / bmin, b_mt(GAP_MM) / bmin


def flux_radius_mm(z_mm, r_mid_mm=R_MID_MM):
    """Radius at z of the flux tube that is r_mid_mm at the field minimum."""
    zmin, bmin = b_min_mt()
    return r_mid_mm * math.sqrt(bmin / b_mt(z_mm))


def gyro_radius_mm(te_ev, b_mt_value):
    """Electron gyroradius at v = sqrt(2 kTe / me): 1.05 mm at 3 eV, 5.54 mT."""
    me = 9.1093837e-31
    e = 1.602176634e-19
    v = math.sqrt(2.0 * te_ev * e / me)
    return 1e3 * me * v / (e * b_mt_value * 1e-3)


def omega_ce_tau(b_t_value, p_pa, sigma_m2=1.5e-19, te_ev=3.0, t_gas_k=300.0):
    """Electron magnetisation parameter: gyro frequency over collision frequency."""
    me = 9.1093837e-31
    e = 1.602176634e-19
    kb = 1.380649e-23
    ng = p_pa / (kb * t_gas_k)
    v = math.sqrt(2.0 * te_ev * e / me)
    nu = ng * sigma_m2 * v
    return (e * b_t_value / me) / nu


def probe_magnetised(te_ev, b_mt_value):
    """True where the gyroradius is below the tip radius: the I-V is distorted."""
    return gyro_radius_mm(te_ev, b_mt_value) <= PROBE_R_MM


TE_USABLE_RATIO = 5.0       # review: at 1-5 the knee is already bent by the field


def te_usable(te_ev, b_mt_value):
    """DESIGN: Te is reported only where r_ce / r_probe > 5 (z about 85 to
    200 mm at 3 eV with the magnets on)."""
    return gyro_radius_mm(te_ev, b_mt_value) / PROBE_R_MM > TE_USABLE_RATIO


TABLE_Z_MM = (0, 30, 60, 90, 120, 140, 180, 210, 240, 270, 300)


def table(r_mid_mm=R_MID_MM, zs=TABLE_Z_MM):
    """Rows of (z, B in mT, flux tube radius in mm)."""
    return [(z, b_mt(z), flux_radius_mm(z, r_mid_mm)) for z in zs]
