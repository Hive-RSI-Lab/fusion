"""Parametric OpenMC model of a compact D-T tokamak with a FLiBe blanket.

Geometry: axisymmetric (2D revolved) radial build. The plasma boundary is a
Miller D shape (R0, a, kappa, delta). Every layer outside it is the normal
offset of that curve, with its own inboard and outboard thickness, blended
smoothly with poloidal angle. Each closed curve becomes an
`openmc.model.Polygon` in the RZ basis (a revolved polygon), so the layers
follow the D shape instead of an ellipse.

Simplifications (each is written up in reactor/neutronics.md):
- No ports, divertor cassettes or penetrations: blanket coverage is 100 %.
- TF coils are smeared toroidally into a continuous shell. The inboard legs are
  nearly continuous in a compact tokamak, so inboard coil numbers are fair;
  outboard coil heating is scaled by the outboard toroidal fill fraction.
- One source of neutrons: a D-T ring source with a peaked emission profile.

Units: cm, MeV-per-source-neutron tallies, unless stated.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field

import numpy as np
import openmc

E_DT_NEUTRON_MEV = 14.06
E_DT_TOTAL_MEV = 17.59
MEV_J = 1.602176634e-13


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------

def flibe(li6_enrichment_at_pct: float = 7.5, temperature_k: float = 900.0,
          name: str = "flibe") -> openmc.Material:
    """Li2BeF4. Density from Janz correlation rho = 2.413 - 4.884e-4 T(K) g/cm3
    (as used in ORNL/MSRE FLiBe property compilations)."""
    m = openmc.Material(name=name, temperature=temperature_k)
    m.add_element("Li", 2.0, "ao", enrichment=li6_enrichment_at_pct,
                  enrichment_target="Li6", enrichment_type="ao")
    m.add_element("Be", 1.0, "ao")
    m.add_element("F", 4.0, "ao")
    m.set_density("g/cm3", 2.413 - 4.884e-4 * temperature_k)
    return m


def inconel718(temperature_k: float = 900.0) -> openmc.Material:
    """Inconel 718 nominal composition (wt %), density 8.19 g/cm3 (Special
    Metals data sheet)."""
    m = openmc.Material(name="inconel718", temperature=temperature_k)
    for el, wt in [("Ni", 52.5), ("Cr", 19.0), ("Fe", 18.5), ("Nb", 5.13),
                   ("Mo", 3.05), ("Ti", 0.90), ("Al", 0.50), ("Co", 0.30),
                   ("Si", 0.20), ("Mn", 0.20), ("C", 0.04)]:
        m.add_element(el, wt, "wo")
    m.set_density("g/cm3", 8.19)
    return m


def tungsten(temperature_k: float = 900.0) -> openmc.Material:
    m = openmc.Material(name="tungsten", temperature=temperature_k)
    m.add_element("W", 1.0)
    m.set_density("g/cm3", 19.3)
    return m


def beryllium(temperature_k: float = 900.0) -> openmc.Material:
    m = openmc.Material(name="beryllium", temperature=temperature_k)
    m.add_element("Be", 1.0)
    m.set_density("g/cm3", 1.85)
    return m


def ss316(temperature_k: float = 300.0, name="ss316") -> openmc.Material:
    m = openmc.Material(name=name, temperature=temperature_k)
    for el, wt in [("Fe", 65.4), ("Cr", 17.0), ("Ni", 12.0), ("Mo", 2.5),
                   ("Mn", 2.0), ("Si", 0.75), ("N", 0.15), ("C", 0.03)]:
        m.add_element(el, wt, "wo")
    m.set_density("g/cm3", 7.99)
    return m


def shield_material(kind: str, temperature_k: float = 600.0,
                    packing: float = 1.0) -> openmc.Material:
    """Shield fill. `packing` scales density (pebble beds, cooling voids)."""
    kind = kind.lower()
    if kind == "tih2":
        m = openmc.Material(name="TiH2", temperature=temperature_k)
        m.add_element("Ti", 1.0)
        m.add_element("H", 2.0)
        m.set_density("g/cm3", 3.75 * packing)
    elif kind == "zrh2":
        m = openmc.Material(name="ZrH2", temperature=temperature_k)
        m.add_element("Zr", 1.0)
        m.add_element("H", 2.0)
        m.set_density("g/cm3", 5.61 * packing)
    elif kind == "wc":
        m = openmc.Material(name="WC", temperature=temperature_k)
        m.add_element("W", 1.0)
        m.add_element("C", 1.0)
        m.set_density("g/cm3", 15.63 * packing)
    elif kind == "b4c":
        m = openmc.Material(name="B4C", temperature=temperature_k)
        m.add_element("B", 4.0)
        m.add_element("C", 1.0)
        m.set_density("g/cm3", 2.52 * packing)
    elif kind == "wc_b4c":
        # "Borated WC": 80 vol % WC, 20 vol % B4C, natural boron.
        m = openmc.Material.mix_materials(
            [shield_material("wc", temperature_k, packing),
             shield_material("b4c", temperature_k, packing)],
            [0.8, 0.2], "vo", name="WC-B4C")
        m.temperature = temperature_k
    elif kind == "wc_water":
        # WC pebbles/plates cooled by borated water: 70 vol % WC, 30 vol % water
        # with boron at B/H2O = 0.0047 atoms (0.28 wt % B), at the liquid
        # density of cold water (the shield coolant is assumed below 100 C).
        water = openmc.Material(name="borated_water", temperature=temperature_k)
        water.add_element("H", 2.0)
        water.add_element("O", 1.0)
        water.add_element("B", 0.0047)  # 0.28 wt % B
        water.set_density("g/cm3", 1.0)
        m = openmc.Material.mix_materials(
            [shield_material("wc", temperature_k, packing), water],
            [0.7, 0.3], "vo", name="WC-water")
        m.temperature = temperature_k
    elif kind == "flibe":
        m = flibe(7.5, temperature_k, name="flibe_shield")
    else:
        raise ValueError(f"unknown shield material {kind}")
    return m


def bae_tf_coil(temperature_k: float = 20.0) -> openmc.Material:
    """TF coil fill of Bae, Peterson & Shimwell 2022 (Table 2): 50 vol % copper,
    50 vol % SS316L at 8.48 g/cm3. Used only by the benchmark cases."""
    cu = openmc.Material(name="cu", temperature=temperature_k)
    cu.add_element("Cu", 1.0)
    cu.set_density("g/cm3", 8.96)
    m = openmc.Material.mix_materials([ss316(temperature_k), cu], [0.5, 0.5], "vo",
                                      name="tf_bae2022")
    m.set_density("g/cm3", 8.48)
    m.temperature = temperature_k
    return m


def hts_winding_pack(temperature_k: float = 20.0) -> openmc.Material:
    """Smeared REBCO TF winding pack + case: 50 % SS316 (case/plates),
    35 % Cu (stabiliser, tape Cu), 10 % Hastelloy C-276 (tape substrate),
    5 % void/helium (vol %). The REBCO layer itself (~1 % of the tape) is left
    out; its mass is negligible for transport."""
    hast = openmc.Material(name="hastelloy_c276", temperature=temperature_k)
    for el, wt in [("Ni", 57.0), ("Mo", 16.0), ("Cr", 15.5), ("Fe", 5.5),
                   ("W", 3.75), ("Co", 1.25), ("Mn", 0.5), ("V", 0.35)]:
        hast.add_element(el, wt, "wo")
    hast.set_density("g/cm3", 8.89)
    cu = openmc.Material(name="cu", temperature=temperature_k)
    cu.add_element("Cu", 1.0)
    cu.set_density("g/cm3", 8.96)
    he = openmc.Material(name="he", temperature=temperature_k)
    he.add_element("He", 1.0)
    he.set_density("g/cm3", 0.0001)
    m = openmc.Material.mix_materials(
        [ss316(temperature_k), cu, hast, he], [0.50, 0.35, 0.10, 0.05], "vo",
        name="tf_winding_pack")
    m.temperature = temperature_k
    return m


# --------------------------------------------------------------------------
# Geometry description
# --------------------------------------------------------------------------

@dataclass
class Layer:
    name: str
    material: str          # key into the material factory below
    t_in: float            # inboard midplane thickness, cm
    t_out: float           # outboard midplane thickness, cm
    t_top: float | None = None  # top/bottom thickness; None = mean(t_in, t_out)
    role: str = ""         # 'blanket', 'shield', 'coil', 'vv', 'fw', ...


@dataclass
class Design:
    name: str = "arc-like"
    R0: float = 330.0        # cm
    a: float = 113.0         # cm
    kappa: float = 1.84
    delta: float = 0.33
    p_fusion_mw: float = 525.0
    sol_gap_in: float = 2.0   # cm, plasma edge to first wall
    sol_gap_out: float = 5.0
    sol_gap_top: float = 15.0  # room for the divertor region (left void)
    li6_pct: float = 7.5
    shield_kind: str = "tih2"
    shield_packing: float = 1.0
    flibe_temp_k: float = 900.0
    coil_outboard_fill: float = 0.35  # toroidal fraction of outboard TF legs
    emission_peaking: float = 2.0  # S(rho) ~ (1-rho^2)^p
    ion_temp_kev: float = 14.0
    source: str = "profile"      # 'profile' (peaked rings) or 'ring' (Bae 2022)
    ring_r_cm: float = 325.0     # ring radius for source='ring'
    mono_energy: bool = False    # 14.06 MeV line instead of the D-T spectrum
    flibe_density: float | None = None  # g/cm3 override (Bae 2022: 1.924)
    temp_all_k: float | None = None     # set every material temperature
    coil_mix: str = "rebco"      # 'rebco' (winding pack below) or 'bae2022' (Cu/SS316L)
    layers: list[Layer] = field(default_factory=list)

    def replace(self, **kw) -> "Design":
        return dataclasses.replace(self, **kw)


def arc_like_layers(blanket_in: float = 18.87, blanket_out: float = 116.32,
                    shield_in: float = 51.0, shield_out: float = 25.0,
                    coil_in: float = 64.0, coil_out: float = 64.0,
                    multiplier_cm: float = 1.0,
                    multiplier_in_cm: float | None = None) -> list[Layer]:
    """ARC radial build after Bae, Peterson & Shimwell, Nucl. Fusion 62 (2022)
    066016, Table 1 (itself after Sorbom 2015): 0.1 cm W armour, 1 cm Inconel
    inner VV, 2 cm FLiBe channel, 1 cm Be multiplier, 3 cm Inconel outer VV,
    FLiBe tank (18.87 cm inboard / 116.32 cm outboard), 3 cm tank wall, 3 cm
    gap, TiH2 TF shield (51 cm inboard), 1 cm gap, TF coil. The inboard TF leg
    (64 cm) is read off Sorbom 2015 Fig. 2 (70-134 cm from the axis).

    multiplier_in_cm, if given, sets the inboard Be thickness on its own (the
    top takes the mean), so a thick outboard multiplier can leave the inboard
    build, and with it the coil position, unchanged."""
    m_in = multiplier_cm if multiplier_in_cm is None else multiplier_in_cm
    return [
        Layer("fw", "tungsten", 0.1, 0.1, role="fw"),
        Layer("vv_inner", "inconel718", 1.0, 1.0, role="vv"),
        Layer("cool_channel", "flibe", 2.0, 2.0, role="blanket"),
        Layer("multiplier", "beryllium", m_in, multiplier_cm, role="multiplier"),
        Layer("vv_outer", "inconel718", 3.0, 3.0, role="vv"),
        Layer("tank", "flibe", blanket_in, blanket_out, role="blanket"),
        Layer("tank_wall", "inconel718", 3.0, 3.0, role="vv"),
        Layer("shield_gap", "void", 3.0, 3.0, role="gap"),
        Layer("shield", "shield", shield_in, shield_out, role="shield"),
        Layer("coil_gap", "void", 1.0, 1.0, role="gap"),
        Layer("coil_front", "coil", 3.0, 3.0, role="coil"),
        Layer("coil", "coil", coil_in - 3.0, coil_out - 3.0, role="coil"),
    ]


def miller_boundary(R0, a, kappa, delta, n=181):
    th = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    R = R0 + a * np.cos(th + np.arcsin(delta) * np.sin(th))
    Z = kappa * a * np.sin(th)
    return th, R, Z


def _outward_normals(R, Z):
    dR = np.roll(R, -1) - np.roll(R, 1)
    dZ = np.roll(Z, -1) - np.roll(Z, 1)
    # boundary runs counter-clockwise in (R, Z); outward normal = (dZ, -dR)
    nR, nZ = dZ, -dR
    norm = np.hypot(nR, nZ)
    return nR / norm, nZ / norm


def layer_curves(d: Design, n=181):
    """Return list of (R, Z) closed curves: index 0 = first-wall inner surface,
    k = outer surface of layer k-1. Thickness blends with the normal angle phi:
    t(phi) = t_mid(phi) where outboard (phi=0) -> t_out, inboard (pi) -> t_in,
    top/bottom (pi/2) -> t_top, cosine-blended."""
    _, R, Z = miller_boundary(d.R0, d.a, d.kappa, d.delta, n)
    nR, nZ = _outward_normals(R, Z)
    phi = np.arctan2(nZ, nR)
    c = np.cos(phi)
    s2 = np.sin(phi) ** 2

    def blend(t_in, t_out, t_top):
        if t_top is None:
            t_top = 0.5 * (t_in + t_out)
        side = np.where(c >= 0, t_out, t_in)
        return (c ** 2) * side + s2 * t_top

    dist = blend(d.sol_gap_in, d.sol_gap_out, d.sol_gap_top)
    curves = [(R + dist * nR, Z + dist * nZ)]
    for L in d.layers:
        dist = dist + blend(L.t_in, L.t_out, L.t_top)
        curves.append((R + dist * nR, Z + dist * nZ))
    return curves, (R, Z)


def _decimate(R, Z, n_keep=64):
    idx = np.linspace(0, len(R), n_keep, endpoint=False).astype(int)
    return R[idx], Z[idx]


def polygon_area_centroid_R(R, Z):
    """Signed area and area-weighted R centroid of a closed polygon in RZ."""
    R1, Z1 = np.roll(R, -1), np.roll(Z, -1)
    cross = R * Z1 - R1 * Z
    A = 0.5 * cross.sum()
    Rc = ((R + R1) * cross).sum() / (6 * A)
    return A, Rc


def revolved_volume(R, Z):
    A, Rc = polygon_area_centroid_R(R, Z)
    return abs(2 * np.pi * Rc * A)


def clip_halfplane(P, nx, nz, c):
    """Sutherland-Hodgman clip of polygon P (list of (R,Z)) to nx*R+nz*Z <= c."""
    out = []
    n = len(P)
    for i in range(n):
        cur, nxt = P[i], P[(i + 1) % n]
        fc = nx * cur[0] + nz * cur[1] - c
        fn = nx * nxt[0] + nz * nxt[1] - c
        if fc <= 0:
            out.append(cur)
        if fc * fn < 0:
            t = fc / (fc - fn)
            out.append((cur[0] + t * (nxt[0] - cur[0]), cur[1] + t * (nxt[1] - cur[1])))
    return out


def clipped_volume(R, Z, r_max, z_half):
    P = list(zip(R, Z))
    for nx, nz, c in [(1, 0, r_max), (0, 1, z_half), (0, -1, z_half)]:
        P = clip_halfplane(P, nx, nz, c)
        if not P:
            return 0.0
    P = np.array(P)
    return revolved_volume(P[:, 0], P[:, 1])


# --------------------------------------------------------------------------
# Source
# --------------------------------------------------------------------------

def plasma_source(d: Design, n_rho=16, n_theta=32) -> list[openmc.IndependentSource]:
    if d.mono_energy:
        energy = openmc.stats.Discrete([E_DT_NEUTRON_MEV * 1e6], [1.0])
    else:
        energy = openmc.stats.fusion_neutron_spectrum(d.ion_temp_kev * 1e3, "DT")
    if d.source == "ring":
        sp = openmc.stats.CylindricalIndependent(
            r=openmc.stats.Discrete([d.ring_r_cm], [1.0]),
            phi=openmc.stats.Uniform(0.0, 2 * np.pi),
            z=openmc.stats.Discrete([0.0], [1.0]))
        return [openmc.IndependentSource(space=sp, angle=openmc.stats.Isotropic(),
                                         energy=energy, particle="neutron")]
    return _profile_source(d, energy, n_rho, n_theta)


def _profile_source(d: Design, energy, n_rho, n_theta) -> list[openmc.IndependentSource]:
    """Axisymmetric D-T source: rings on a (rho, theta) grid of the Miller
    shape, weighted by (1-rho^2)^p * Jacobian * R (emission per unit volume
    times volume element)."""
    rho = (np.arange(n_rho) + 0.5) / n_rho
    th = (np.arange(n_theta) + 0.5) / n_theta * 2 * np.pi
    RHO, TH = np.meshgrid(rho, th, indexing="ij")
    dd = np.arcsin(d.delta)
    ang = TH + dd * np.sin(TH)
    R = d.R0 + d.a * RHO * np.cos(ang)
    Z = d.kappa * d.a * RHO * np.sin(TH)
    # Jacobian |d(R,Z)/d(rho,theta)|
    dR_drho = d.a * np.cos(ang)
    dR_dth = -d.a * RHO * np.sin(ang) * (1 + dd * np.cos(TH))
    dZ_drho = d.kappa * d.a * np.sin(TH)
    dZ_dth = d.kappa * d.a * RHO * np.cos(TH)
    J = np.abs(dR_drho * dZ_dth - dR_dth * dZ_drho)
    w = (1 - RHO ** 2) ** d.emission_peaking * J * R
    w = w / w.sum()
    sources = []
    for Ri, Zi, wi in zip(R.ravel(), Z.ravel(), w.ravel()):
        sp = openmc.stats.CylindricalIndependent(
            r=openmc.stats.Discrete([Ri], [1.0]),
            phi=openmc.stats.Uniform(0.0, 2 * np.pi),
            z=openmc.stats.Discrete([Zi], [1.0]))
        sources.append(openmc.IndependentSource(
            space=sp, angle=openmc.stats.Isotropic(), energy=energy,
            strength=float(wi), particle="neutron"))
    return sources


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------

def build_model(d: Design, particles: int = 100_000, batches: int = 10,
                mesh_res_cm: float = 5.0, photons: bool = True,
                n_poly: int = 72) -> tuple[openmc.Model, dict]:
    mats = {
        "tungsten": tungsten(),
        "inconel718": inconel718(),
        "flibe": flibe(d.li6_pct, d.flibe_temp_k),
        "beryllium": beryllium(),
        "shield": shield_material(d.shield_kind, packing=d.shield_packing),
        "coil": bae_tf_coil() if d.coil_mix == "bae2022" else hts_winding_pack(),
    }
    if d.coil_mix not in ("rebco", "bae2022"):
        raise ValueError(f"unknown coil_mix {d.coil_mix}")
    if d.flibe_density:
        mats["flibe"].set_density("g/cm3", d.flibe_density)
    if d.temp_all_k:
        for m in mats.values():
            m.temperature = d.temp_all_k
    curves, plasma = layer_curves(d)
    polys = []
    vols = []
    for R, Z in curves:
        Rd, Zd = _decimate(R, Z, n_poly)
        polys.append(openmc.model.Polygon(np.column_stack([Rd, Zd]), basis="rz"))
        vols.append(revolved_volume(Rd, Zd))

    cells, info = [], {"layers": [], "volumes_cm3": {}}
    plasma_cell = openmc.Cell(name="plasma_chamber", region=-polys[0])
    cells.append(plasma_cell)
    layer_cells = {}
    for k, L in enumerate(d.layers):
        region = +polys[k] & -polys[k + 1]
        fill = None if L.material == "void" else mats[L.material]
        c = openmc.Cell(name=L.name, fill=fill, region=region)
        cells.append(c)
        layer_cells[L.name] = c
        info["volumes_cm3"][L.name] = vols[k + 1] - vols[k]
        info["layers"].append(dataclasses.asdict(L))

    # Coil splits: the inboard-midplane band of the coil front face (the
    # fluence hot spot) and the inboard legs (R < R0) for heating.
    names = [L.name for L in d.layers]
    cyl = openmc.ZCylinder(r=d.R0)
    z_band = 50.0
    zp = openmc.ZPlane(z0=z_band)
    zm = openmc.ZPlane(z0=-z_band)
    big = 1e5
    for lname in ("coil_front", "coil"):
        k = names.index(lname)
        base = layer_cells[lname]
        Ro, Zo = _decimate(*curves[k + 1], n_poly)
        Ri, Zi = _decimate(*curves[k], n_poly)
        v_in = clipped_volume(Ro, Zo, d.R0, big) - clipped_volume(Ri, Zi, d.R0, big)
        v_tot = info["volumes_cm3"][lname]
        if lname == "coil_front":
            v_hot = (clipped_volume(Ro, Zo, d.R0, z_band)
                     - clipped_volume(Ri, Zi, d.R0, z_band))
            hot = openmc.Cell(name="coil_front_inboard_mid", fill=mats["coil"],
                              region=base.region & -cyl & -zp & +zm)
            rest_in = openmc.Cell(name="coil_front_inboard_rest", fill=mats["coil"],
                                  region=base.region & -cyl & (+zp | -zm))
            cells += [hot, rest_in]
            info["volumes_cm3"]["coil_front_inboard_mid"] = v_hot
            info["volumes_cm3"]["coil_front_inboard_rest"] = v_in - v_hot
        else:
            c_in = openmc.Cell(name="coil_inboard", fill=mats["coil"],
                               region=base.region & -cyl)
            cells.append(c_in)
            info["volumes_cm3"]["coil_inboard"] = v_in
        base.region = base.region & +cyl
        base.name = lname + "_outboard"
        info["volumes_cm3"][lname + "_outboard"] = v_tot - v_in
        del info["volumes_cm3"][lname]

    # whole inboard coil (R < R0) for inboard-leg heating
    # (tallied with a cell filter on both coil cells and a mesh; split below)
    Rout = max(curves[-1][0]) + 50.0
    Zout = max(abs(curves[-1][1])) + 50.0
    bound = openmc.model.RectangularParallelepiped(
        -Rout, Rout, -Rout, Rout, -Zout, Zout, boundary_type="vacuum")
    outside = openmc.Cell(name="outside_void", region=-bound & +polys[-1])
    cells.append(outside)

    # merge_surfaces: OpenMC 0.16's Polygon builds separate surfaces for each
    # convex sub-piece, so a facet shared by two pieces (or by two curves)
    # exists twice with coefficients that differ at 1e-14. A particle that
    # crosses one copy is then mis-located by the other: in the 140 cm
    # blanket case, ~5/6 of the tank-wall flux was scored deep inside the
    # tank and TBR fell by 0.02 ("Overlapping cells 7, 8" under openmc -g).
    # Merging coincident surfaces (10 significant digits) removes it.
    geom = openmc.Geometry(openmc.Universe(cells=cells), merge_surfaces=True)
    model = openmc.Model(geometry=geom,
                         materials=openmc.Materials(list(mats.values())))

    s = openmc.Settings()
    s.run_mode = "fixed source"
    s.particles = particles
    s.batches = batches
    s.source = plasma_source(d)
    s.photon_transport = photons
    s.temperature = {"method": "nearest", "tolerance": 400.0, "default": 600.0}
    s.output = {"tallies": False}
    model.settings = s

    # tallies
    tl = openmc.Tallies()
    cell_list = [c for c in cells if c.fill is not None]
    cf_filter = openmc.CellFilter(cell_list)
    t = openmc.Tally(name="cells")
    t.filters = [cf_filter]
    t.scores = ["H3-production", "heating", "flux"]
    tl.append(t)

    efilt = openmc.EnergyFilter([0.0, 0.1e6, 20e6])
    pfilt = openmc.ParticleFilter(["neutron"])
    t = openmc.Tally(name="cells_flux_e")
    t.filters = [cf_filter, efilt, pfilt]
    t.scores = ["flux"]
    tl.append(t)

    # inboard / outboard split of heating and TBR via an R mesh
    # OpenMC 0.16.0 mis-bins the track length of a particle born exactly on a
    # cylindrical-mesh r boundary (checked with a void test: the bin inside
    # the ring got ~10x its flux, the bins outside too little). A ring source
    # on a 5 cm multiple (Bae's R = 325 cm) would hit that, so the r grid is
    # shifted to put the ring at a bin centre. Cell tallies are not affected.
    r_grid = np.arange(0.0, Rout + 1e-6, mesh_res_cm)
    if d.source == "ring":
        shift = (d.ring_r_cm + 0.5 * mesh_res_cm) % mesh_res_cm
        if shift > 1e-6:
            r_grid = np.concatenate(([0.0], np.arange(shift, Rout + 1e-6, mesh_res_cm)))
    mesh = openmc.CylindricalMesh(
        r_grid=r_grid,
        z_grid=np.arange(-Zout, Zout + 1e-6, mesh_res_cm),
        phi_grid=[0.0, 2 * np.pi])
    t = openmc.Tally(name="mesh_fast_flux")
    t.filters = [openmc.MeshFilter(mesh), efilt, pfilt]
    t.scores = ["flux"]
    tl.append(t)
    t = openmc.Tally(name="mesh_heating")
    t.filters = [openmc.MeshFilter(mesh)]
    t.scores = ["heating"]
    tl.append(t)
    model.tallies = tl

    info["design"] = {k: v for k, v in dataclasses.asdict(d).items() if k != "layers"}
    info["cell_ids"] = {c.name: c.id for c in cell_list}
    info["curves"] = [(c[0].tolist(), c[1].tolist()) for c in curves]
    info["plasma"] = (plasma[0].tolist(), plasma[1].tolist())
    info["first_wall_area_cm2"] = first_wall_area(curves[0])
    info["mesh"] = {"r_grid": mesh.r_grid.tolist(), "z_grid": mesh.z_grid.tolist()}
    return model, info


def first_wall_area(curve):
    R, Z = curve
    R1, Z1 = np.roll(R, -1), np.roll(Z, -1)
    ds = np.hypot(R1 - R, Z1 - Z)
    return float((2 * np.pi * 0.5 * (R + R1) * ds).sum())


def neutron_rate(p_fusion_mw: float) -> float:
    return p_fusion_mw * 1e6 / (E_DT_TOTAL_MEV * MEV_J)
