"""CNSC licensing position per rung, from the regulator's own texts (quoted verbatim). [M] quotes, [N] reading.

Texts were read from the Justice Canada consolidated XML (official mirror of laws-lois.justice.gc.ca)
and from cnsc-ccsn.gc.ca pages, all opened 2026-12-14. This is a reading, not legal advice: every D2 rung
needs a written CNSC answer before parts that make it D2-capable are bought (fusor/safety.md s.8 already
sets that gate for the fusor).
"""
from common import wjson, wcsv
from ddphys import sigma_cm2

SRC = {
    "NSCA": "https://laws-lois.justice.gc.ca/eng/acts/N-28.3/ (XML: https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/acts/N-28.3.xml)",
    "SOR-2000-204": "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-204/ (XML mirror, same repo)",
    "SOR-2000-205": "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-205/ (XML mirror, same repo)",
    "SOR-2000-207": "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-207/ (XML mirror, same repo)",
    "CNSC-PA": "https://cnsc-ccsn.gc.ca/eng/nuclear-substances/particle-accelerator-facilities (modified 2021-11-29)",
    "DIS-22-01": "https://www.cnsc-ccsn.gc.ca/eng/acts-and-regulations/consultation/history/proposal-to-amend-class2-nuclear-facilities-prescribed-equipment-regulations-dis-22-01/ (modified 2022-12-21)",
}

Q = {
    "nuclear_energy": ("NSCA s.2", "nuclear energy means any form of energy released in the course of nuclear fission or nuclear fusion or of any other nuclear transmutation"),
    "nuclear_substance_D": ("NSCA s.2, nuclear substance (a)", "deuterium, thorium, uranium or an element with an atomic number greater than 92"),
    "facility_reactor": ("NSCA s.2, nuclear facility (a); SOR/2000-204 s.1 Class IA (a)", "nuclear fission or fusion reactor or subcritical nuclear assembly"),
    "class2_d": ("SOR/2000-205 s.1, Class II prescribed equipment (d)", "a particle accelerator that is capable of producing nuclear energy and has a beam energy of less than 50 MeV for beams of particles with a mass equal to or less than 4 atomic mass units"),
    "class1b": ("SOR/2000-204 s.1", "Class IB nuclear facility means any of the following nuclear facilities: (a) a facility that includes a particle accelerator, other than a particle accelerator described in paragraphs (d) and (e) of the definition Class II prescribed equipment"),
    "s9": ("SOR/2000-205 s.9 (licence-free possession)", "does not contain a nuclear substance"),
    "s10": ("SOR/2000-205 s.10", "No person shall use Class II prescribed equipment unless (a) it is a certified model; or (b) it is used in accordance with a licence that authorizes its use for development purposes or for scientific research that is not conducted on humans"),
    "s15_14": ("SOR/2000-205 s.15(14)(a)", "its radiation dose rate at 30 cm is not greater than 200 µSv per hour when it is being operated in the manner that produces the maximum dose rate"),
    "D_exempt": ("SOR/2000-207 s.5(1)(d)", "deuterium or a compound containing deuterium, if the quantity of deuterium is less than 10 kg in any calendar year"),
    "cnsc_pa": ("CNSC particle accelerator page", "can be categorized as either Class IB or Class II facilities"),
    "dis2201": ("DIS-22-01", "capable of producing nuclear energy, with no explicit upper or lower limit on beam energy"),
}

D_NAT_FRAC = 1.56e-4  # D/H in natural hydrogen (VSMOW 155.76 ppm) [M, standard value]


def run():
    # R5 runs at <= ~200 V: D-D cross section at 0.5 keV (the lowest valid Bosch-Hale point) bounds it from above
    s_half = float(sigma_cm2(0.5))
    s_40 = float(sigma_cm2(20.0))
    rungs = [
        ("R0", "D2 fusor (electrostatic accelerator, ~40 kV, d = 2 amu)", True,
         "Class II prescribed equipment (d) on the plain words; fusion is also 'nuclear energy'. Use needs a certified model or a research licence (s.10). Written CNSC enquiry first; already a BUILD gate in fusor/safety.md s.8.",
         ["class2_d", "nuclear_energy", "s10", "s9", "cnsc_pa", "dis2201"]),
        ("Orbitron", "D2 orbitron IEC (electrostatic, ~40 kV)", True, "Same as R0.", ["class2_d", "s10"]),
        ("R1", "D+ beam onto a Ti/Pd target on the fusor HV", True,
         "A beam-target neutron generator: the clearest case of Class II (d). Same enquiry as R0; describe the target mode in it.",
         ["class2_d", "s10", "s15_14"]),
        ("R2", "capacitor bank ring-back into a dummy inductor, no gas", False,
         "Not nuclear: no nuclear substance, no fusion. Electrical safety only.", []),
        ("R3a", "D2 plasma focus, 315 J", True,
         "Ambiguous class: a DPF accelerates d in the pinch and makes fusion neutrons. It is either Class II (d) (accelerator capable of producing nuclear energy) or arguably a 'fusion reactor' (Class IA). Either way it needs the CNSC answer before any D2 shot.",
         ["class2_d", "facility_reactor", "nuclear_energy", "dis2201"]),
        ("R3b", "D2 plasma focus on the shared bank, 3.5 kJ", True, "As R3a.", ["class2_d", "facility_reactor"]),
        ("R4", "SFS pinch: He and H2 shots, then D2", True,
         f"He shots: outside the NSCA (no nuclear substance, no nuclear energy). H2 shots: natural H has D/H = {D_NAT_FRAC:g}, so the device is technically 'capable' (<= 0.024 n/shot computed); flag it in the enquiry. D2 shots: as R3a.",
         ["class2_d", "facility_reactor", "s9", "D_exempt"]),
        ("R5", "NdFeB mirror glow in H2/He/Ar at <= ~200 V", False,
         f"No meaningful fusion: sigma_DD(0.5 keV c.m.) = {s_half:.2e} cm^2 vs {s_40:.2e} at 20 keV, and the ions here have < 0.2 keV. Outside CNSC licensing; keep D2 out of it to avoid argument.",
         []),
    ]
    rows = []
    for key, desc, crosses, reading, qk in rungs:
        rows.append({"rung": key, "device": desc, "crosses_CNSC_threshold": crosses, "reading": reading,
                     "clauses": " | ".join(f"{Q[k][0]}: \"{Q[k][1]}\"" for k in qk)})
    wcsv("cnsc_by_rung.csv", rows)
    out = {"rows": rows, "quotes": Q, "sources": SRC,
           "general": ["There is no de minimis neutron-rate threshold in these texts: 'capable of producing nuclear energy' is the test.",
                       "Deuterium itself is a nuclear substance, but possession under 10 kg/y is exempt (SOR/2000-207 s.5(1)(d)); the device, not the gas, is what needs the licence.",
                       "X-ray emitting devices are provincially regulated in Ontario (open question: whether a pinch or DPF falls under the X-ray rules)."],
           "sigma_DD_0p5keV_cm2": s_half, "sigma_DD_20keV_cm2": s_40}
    wjson("cnsc.json", out)
    return out


if __name__ == "__main__":
    for r in run()["rows"]:
        print(r["rung"], r["crosses_CNSC_threshold"])
