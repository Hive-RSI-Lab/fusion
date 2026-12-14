"""Write the ARC and ITER cfspopcon cases from the SPARC PRD case (cfspopcon example, MIT, (c) 2023 CFS).

Only the machine lines and the operating-point limits change; the physics chain is identical,
so differences between machines come from geometry, field, current and the confinement factor.
Run: python make_cases.py   (writes ARC/input.yaml and ITER_Q10/input.yaml)
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
base = (HERE / "SPARC_PRD/input.yaml").read_text()
base = re.sub(r"\nplots:\n(  .*\n)+", "\n", base)  # plot yaml files are not copied
(HERE / "SPARC_PRD/input.yaml").write_text(base)


def make(name, header, machine, grid, point, extra=None):
    txt = base.replace("# Primary Reference Discharge, see https://doi.org/10.1017/S0022377820001257", header)
    for key, val in machine.items():
        txt, n = re.subn(rf"(?m)^{key}: .*$", f"{key}: {val}", txt)
        assert n == 1, key
    txt = re.sub(r"(?ms)^grid:\n.*?\n\npoints:", "grid:\n" + grid + "\npoints:", txt)
    txt = re.sub(r"(?ms)^points:\n.*?\n\n# Major radius", "points:\n" + point + "\n# Major radius", txt)
    (HERE / name).mkdir(exist_ok=True)
    (HERE / name / "input.yaml").write_text(txt)


# ARC: Sorbom et al. 2015, Fusion Eng. Des. 100, 378, doi:10.1016/j.fusengdes.2015.07.008
# R0 3.3 m, a 1.13 m, kappa 1.84 (separatrix), B0 9.2 T, Ip 7.8 MA, P_fus ~525 MW, P_ICRF ~39 MW.
make(
    "ARC",
    "# ARC design point, Sorbom et al. 2015, doi:10.1016/j.fusengdes.2015.07.008",
    dict(
        major_radius=3.3,
        magnetic_field_on_axis=9.2,
        inverse_aspect_ratio=round(1.13 / 3.3, 4),
        areal_elongation=round(1.84 / 1.125, 3),
        triangularity_psi95=0.2,
        plasma_current="7.8e+6",
        confinement_time_scalar=1.8,
        parallel_connection_length=50.0,
        total_flux_available_from_CS=80,
    ),
    grid="""  average_electron_density:
    min: 5.0
    max: 30.0
    num: 50
    spacing: linear

  average_electron_temp:
    min: 5.0
    max: 25.0
    num: 40
    spacing: linear
""",
    point="""  ARC:
    maximize: Q
    where:
      P_auxiliary_launched:
        min: 0.0
        max: 40.0
        units: MW
      greenwald_fraction:
        max: 0.9
      ratio_of_P_SOL_to_P_LH:
        min: 1.0
      P_fusion:
        max: 525.0
        units: MW
""",
)

# ITER Q=10 inductive scenario: Shimada et al. 2007, Nucl. Fusion 47, S1, doi:10.1088/0029-5515/47/6/S01
# R0 6.2 m, a 2.0 m, kappa95 1.70, delta95 0.33, B0 5.3 T, Ip 15 MA, P_fus 500 MW, P_aux 50 MW, H98 1.0.
make(
    "ITER_Q10",
    "# ITER Q=10 inductive scenario, Shimada et al. 2007, doi:10.1088/0029-5515/47/6/S01",
    dict(
        major_radius=6.2,
        magnetic_field_on_axis=5.3,
        inverse_aspect_ratio=round(2.0 / 6.2, 4),
        areal_elongation=round(1.70 * 1.025, 3),
        triangularity_psi95=0.33,
        plasma_current="15.0e+6",
        confinement_time_scalar=1.0,
        parallel_connection_length=100.0,
        total_flux_available_from_CS=250,
    ),
    grid="""  average_electron_density:
    min: 2.0
    max: 15.0
    num: 53
    spacing: linear

  average_electron_temp:
    min: 4.0
    max: 20.0
    num: 33
    spacing: linear
""",
    point="""  ITER:
    maximize: Q
    where:
      P_auxiliary_launched:
        min: 0.0
        max: 50.0
        units: MW
      greenwald_fraction:
        max: 0.85
      ratio_of_P_SOL_to_P_LH:
        min: 1.0
      P_fusion:
        max: 500.0
        units: MW
""",
)
# ARC V3A (current CFS design): Hillesheim et al. 2026, J. Plasma Phys. 92, E69, doi:10.1017/S0022377826101706
# R0 4.62 m, a 1.18 m, kappa_sep 1.8, delta_sep 0.65, B0 11.4 T, Ip 12 MA, H98 0.9, P_fus 1133 MW, Q 51.
make(
    "ARC_V3A",
    "# ARC V3A design point, Hillesheim et al. 2026, doi:10.1017/S0022377826101706",
    dict(
        major_radius=4.62,
        magnetic_field_on_axis=11.4,
        inverse_aspect_ratio=round(1.18 / 4.62, 4),
        areal_elongation=round(1.8 / 1.125, 3),
        triangularity_psi95=round(0.65 / 1.8, 3),
        plasma_current="12.0e+6",
        confinement_time_scalar=0.9,
        parallel_connection_length=60.0,
        total_flux_available_from_CS=150,
    ),
    grid="""  average_electron_density:
    min: 5.0
    max: 35.0
    num: 61
    spacing: linear

  average_electron_temp:
    min: 5.0
    max: 25.0
    num: 41
    spacing: linear
""",
    point="""  ARC_V3A:
    maximize: Q
    where:
      P_auxiliary_launched:
        min: 0.0
        max: 50.0
        units: MW
      greenwald_fraction:
        max: 0.9
      ratio_of_P_SOL_to_P_LH:
        min: 1.0
      P_fusion:
        max: 1133.0
        units: MW
""",
)
print("ok")
