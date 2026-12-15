"""The pancake coil's numbers from its geometry: inductance, field, energy,
the NI coil's turn-to-turn resistance and charging time, and the dump.

Every number in DESIGN.md section 1 comes from here; tests/test_coil.py checks
the table against this file. Standard library only.

  python -m hts_host coil            prints the table for both tape thicknesses
"""

import math
from dataclasses import dataclass

MU0 = 4e-7 * math.pi


def _agm_ke(m):
    """Complete elliptic integrals K(m) and E(m), parameter m = k^2 < 1, by
    the arithmetic-geometric mean."""
    a, b = 1.0, math.sqrt(1.0 - m)
    c_sum, power = m / 2.0, 0.5
    while abs(a - b) > 1e-15 * a:
        c = (a - b) / 2.0
        a, b = (a + b) / 2.0, math.sqrt(a * b)
        power *= 2.0
        c_sum += power * c * c
    k = math.pi / (2.0 * a)
    return k, k * (1.0 - c_sum)


def mutual(r1, r2, dz):
    """Mutual inductance (H) of two coaxial circular filaments, radii r1 and
    r2 (m), axial separation dz (m). Maxwell's formula."""
    m = 4.0 * r1 * r2 / ((r1 + r2) ** 2 + dz * dz)
    k = math.sqrt(m)
    kk, ee = _agm_ke(m)
    return MU0 * math.sqrt(r1 * r2) * ((2.0 / k - k) * kk - 2.0 / k * ee)


def loop_self(r, w, t):
    """Self-inductance (H) of one ring of radius r with a w x t rectangular
    section (Rosa's formula with the section's geometric mean distance)."""
    gmd = 0.2235 * (w + t)
    return MU0 * r * (math.log(8.0 * r / gmd) - 2.0)


def loop_bz(r, z):
    """Axial field (T per A) on the axis of a ring of radius r, at height z."""
    return MU0 * r * r / (2.0 * (r * r + z * z) ** 1.5)


@dataclass
class Coil:
    turns: int = 50
    r_in: float = 15e-3        # m, hub radius
    width: float = 4e-3        # m, tape width
    thick: float = 0.10e-3     # m, tape thickness including stabiliser
    slices: int = 8            # filaments across the tape's width

    def radii(self):
        """Centre radius of each turn."""
        return [self.r_in + (i + 0.5) * self.thick for i in range(self.turns)]

    @property
    def r_out(self):
        return self.r_in + self.turns * self.thick

    def tape_length(self):
        """Wound length (m), without tails."""
        return sum(2.0 * math.pi * r for r in self.radii())

    def _filaments(self):
        m, w = self.slices, self.width
        zs = [(j + 0.5) * w / m - w / 2.0 for j in range(m)]
        return [(r, z) for r in self.radii() for z in zs]

    def inductance(self, half=None):
        """L (H), the current shared equally across each tape's width.
        half='inner' or 'outer' gives the self-inductance of that half of the
        turns alone (for the centre-tap bridge)."""
        turns = self.radii()
        n = len(turns)
        if half == "inner":
            turns = turns[: n // 2]
        elif half == "outer":
            turns = turns[n // 2:]
        return self._sum_m(turns, turns)

    def mutual_halves(self):
        n = self.turns
        r = self.radii()
        return self._sum_m(r[: n // 2], r[n // 2:])

    def _sum_m(self, ra, rb):
        m, w = self.slices, self.width
        zs = [(j + 0.5) * w / m - w / 2.0 for j in range(m)]
        total = 0.0
        for r1 in ra:
            for z1 in zs:
                for r2 in rb:
                    for z2 in zs:
                        if r1 == r2 and z1 == z2:
                            total += loop_self(r1, w / m, self.thick)
                        else:
                            total += mutual(r1, r2, z1 - z2)
        return total / (m * m)

    def bridge_k(self, half="outer"):
        """k that balances V_full - k V_half for a uniform dI/dt: a half's tap
        voltage is (L_half + M) dI/dt. The board reads the outer half
        (centre tap to coil -, DESIGN.md section 1)."""
        return self.inductance() / (self.inductance(half) + self.mutual_halves())

    def bz_axis(self, z):
        """Axial field (T per A) on the axis, z (m) from the coil mid-plane."""
        fil = self._filaments()
        return sum(loop_bz(r, z - zf) for r, zf in fil) / self.slices

    def energy(self, amps):
        return 0.5 * self.inductance() * amps * amps

    def contact_resistance(self, rho_ct):
        """NI coil's radial (turn-to-turn) resistance (ohm) for a contact
        resistivity rho_ct (ohm m^2): sum over the N-1 contacts."""
        r = self.radii()
        return sum(rho_ct / (2.0 * math.pi * (r[i] + self.thick / 2.0) * self.width)
                   for i in range(len(r) - 1))

    def tau(self, rho_ct):
        """NI charging time constant (s), L / Rc."""
        return self.inductance() / self.contact_resistance(rho_ct)


def dump_time(coil, amps, v_diode=0.4):
    """Seconds for the current to fall to zero through the freewheel diode."""
    return coil.inductance() * amps / v_diode


def dump_i2t(coil, amps, v_diode=0.4):
    """A^2 s of a linear decay from amps to zero: I^2 t / 3."""
    return amps * amps * dump_time(coil, amps, v_diode) / 3.0


def ic_criterion_v(coil, uv_per_cm=1.0):
    """The 1 uV/cm criterion over the wound length, in volts."""
    return uv_per_cm * 1e-6 * coil.tape_length() * 100.0


HALL_Z = 30.2e-3       # m, Hall element below the NI coil's mid-plane (DESIGN.md section 6)
HALL_Z_INS = 31.4e-3   # m, the same for the INS coil (wider former gap)
INS_PITCH = 0.13e-3 + 0.069e-3   # m, 0.13 mm tape + 3M 5413 polyimide tape (0.069 mm with adhesive)


def table(thick, hall_z=HALL_Z):
    c = Coil(thick=thick)
    l = c.inductance()
    b0 = c.bz_axis(0.0)
    bh = c.bz_axis(-hall_z)
    return {
        "thick_mm": thick * 1e3,
        "hall_mm": hall_z * 1e3,
        "r_out_mm": c.r_out * 1e3,
        "tape_m": c.tape_length(),
        "l_uh": l * 1e6,
        "k": c.bridge_k(),
        "k_inner": c.bridge_k("inner"),
        "b0_mt_per_a": b0 * 1e3,
        "b_hall_mt_per_a": bh * 1e3,
        "e60_j": c.energy(60.0),
        "e100_j": c.energy(100.0),
        "vc_mv": ic_criterion_v(c) * 1e3,
        "rc_70_mohm": c.contact_resistance(70e-10) * 1e3,
        "tau_70_s": c.tau(70e-10),
        "rc_700_mohm": c.contact_resistance(700e-10) * 1e3,
        "tau_700_s": c.tau(700e-10),
        "dump60_ms": dump_time(c, 60.0) * 1e3,
        "i2t60": dump_i2t(c, 60.0),
    }


def main():
    rows = [("NI", 0.10e-3, HALL_Z), ("NI", 0.135e-3, HALL_Z), ("INS", INS_PITCH, HALL_Z_INS)]
    for kind, thick, hall_z in rows:
        t = table(thick, hall_z)
        print(f"{kind} pitch {t['thick_mm']:.3f} mm: r_out {t['r_out_mm']:.2f} mm, "
              f"{t['tape_m']:.2f} m wound")
        print(f"  L {t['l_uh']:.1f} uH, bridge k {t['k']:.3f}, "
              f"Ic criterion {t['vc_mv']:.2f} mV")
        print(f"  field {t['b0_mt_per_a']:.3f} mT/A at the centre, "
              f"{t['b_hall_mt_per_a']:.3f} mT/A at the Hall sensor "
              f"({t['hall_mm']:.1f} mm)")
        print(f"  energy {t['e60_j']:.2f} J at 60 A, {t['e100_j']:.2f} J at 100 A")
        if kind == "NI":
            print(f"  NI: Rc {t['rc_70_mohm']:.2f} mOhm, tau {t['tau_70_s']:.3f} s at "
                  f"70 uOhm cm2; Rc {t['rc_700_mohm']:.1f} mOhm, tau "
                  f"{t['tau_700_s']:.4f} s at 700")
        print(f"  dump from 60 A: {t['dump60_ms']:.1f} ms, {t['i2t60']:.0f} A2s")
    return 0
