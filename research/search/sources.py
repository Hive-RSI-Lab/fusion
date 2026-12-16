"""Sources for every scaling and reference point in the search harness.

Keys are cited in the code (`src=` of each Scaling) and in the validation tests. Entries marked
"via r2" were opened by the round-2 tracks in research/novel/r2/; their notes say which table or
equation was used. Entries without a page reference are standard textbook or database scalings.
"""

SOURCES = {
    # ---- reaction rates and radiation
    "BOSCH": "H.-S. Bosch and G.M. Hale, Improved formulas for fusion cross-sections and thermal "
             "reactivities, Nucl. Fusion 32 (1992) 611, doi:10.1088/0029-5515/32/4/I07 (Table VII).",
    "PB11": "p-11B S-factor fit and thermal reactivity as written in arXiv:2601.00241 (via r2 "
            "hot-ion-dhe3/physics.py, which checked it against the paper).",
    "RIDER": "Relativistic e-i plus e-e bremsstrahlung in the form of T.H. Rider (1995 thesis; Phys. "
             "Plasmas 4 (1997) 1039), as written in arXiv:2601.00241 eq. 10 (via r2 hot-ion-dhe3).",
    "ALBAJAR": "F. Albajar, J. Johner, G. Granata, Improved calculation of synchrotron radiation losses "
               "in realistic tokamak plasmas, Nucl. Fusion 41 (2001) 665 (eq. 13 with profile factor K).",
    "PUTTERICH": "T. Puetterich et al., Determination of the tolerable impurity concentrations in a "
                 "fusion reactor using a consistent set of cooling factors, Nucl. Fusion 59 (2019) "
                 "056013. Tungsten cooling factor; this harness uses a coarse table of the curve "
                 "(10 points, x2 uncertainty), not the paper's fit coefficients.",
    "STIX": "T.H. Stix, Heating of toroidal plasmas by neutral injection, Plasma Phys. 14 (1972) 367: "
            "critical energy E_c = 14.8 A_b T_e [sum n_j Z_j^2/(n_e A_j)]^(2/3) and the ion/electron split "
            "of a slowing-down fast ion (also Wesson, Tokamaks, s.5.5)",
    "NRL": "NRL Plasma Formulary (2019): Coulomb logarithm, electron-ion energy exchange.",
    # ---- toroidal confinement and limits
    "IPB98": "ITER Physics Expert Groups, ITER Physics Basis ch. 2, Nucl. Fusion 39 (1999) 2175: "
             "IPB98(y,2) H-mode energy confinement scaling (fit to the ITERH.DB3 database).",
    "ISS04": "H. Yamada et al., Characterization of energy confinement in net-current free plasmas "
             "using the extended International Stellarator Database, Nucl. Fusion 45 (2005) 1684; "
             "as written in arXiv:2004.11426 eq. A1 (via r2).",
    "MARTIN": "Y.R. Martin et al., Power requirement for accessing the H-mode in ITER, J. Phys. Conf. Ser. "
              "123 (2008) 012033: P_LH = 0.0488 n_e20^0.717 B_T^0.803 S^0.941 MW (deuterium; scales ~1/A_eff).",
    "TROYON": "F. Troyon et al., Beta limit in tokamaks, Plasma Phys. Control. Fusion 26 (1984) 209.",
    "MENARD": "J.E. Menard et al., Fusion nuclear science facilities and pilot plants based on the "
              "spherical tokamak, Nucl. Fusion 56 (2016) 106023: ST beta_N 4.5-6 and H98 1-1.5 designs.",
    "GREENWALD": "M. Greenwald, Density limits in toroidal plasmas, Plasma Phys. Control. Fusion 44 "
                 "(2002) R27.",
    "SUDO": "S. Sudo et al., Scalings of energy confinement and density limit in stellarator/"
            "heliotron devices, Nucl. Fusion 30 (1990) 11.",
    "UCKAN": "N.A. Uckan, ITER Physics Design Guidelines, ITER-TN-PH-9-6 (1989): q95 to plasma current.",
    "BOOTSTRAP": "J. Wesson, Tokamaks (4th ed.) s.4.9: bootstrap fraction ~ c sqrt(eps) beta_p.",
    "W7X": "W7-X OP1.2 record: IPP press release 04/2018, tau_E ~0.2 s, n T tau 6e26 m^-3 keV s "
           "(via r2 recent-results); f_ren vs ISS04 0.8-1.1 (Dinklage, PSI 2026 abstract, via r2).",
    "STELLARIS": "J. Lion et al., Stellaris: a stellarator power plant design, Fusion Eng. Des. (2025), "
                 "point A as used by r2 killed-second-look (V 425 m^3, 9 T, <beta> 2.76 %).",
    "ITER": "ITER baseline Q = 10: 15 MA, 5.3 T, R 6.2 m, a 2.0 m, kappa 1.7, n ~1.0e20, 40-50 MW "
            "absorbed, 500 MW fusion, H98 = 1 (ITER Physics Basis 2007, Shimada et al., "
            "Nucl. Fusion 47 (2007) S1).",
    "SPARC": "A.J. Creely et al., Overview of the SPARC tokamak, J. Plasma Phys. 86 (2020) 865860502: "
             "R 1.85 m, a 0.57 m, kappa 1.75 (kappa_a 1.75 used), B 12.2 T, Ip 8.7 MA, n 3.1e20, "
             "P_fus 140 MW, Q 11 at H98 1.0.",
    "ARC1": "Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540 (ARC V0).",
    "ARC3": "Hillesheim et al., J. Plasma Phys. 92 (2026) E69 (ARC 2026).",
    # ---- mirrors
    "PASTUKHOV": "V.P. Pastukhov, Collisional losses of electrons from an adiabatic trap in a plasma "
                 "with a positive potential, Nucl. Fusion 14 (1974) 3; ion form as in R.H. Cohen et al., "
                 "Nucl. Fusion 18 (1978) 1229.",
    "GDT": "A.A. Ivanov and V.V. Prikhodko, Gas-dynamic trap: an overview of the concept and "
           "experimental results, Plasma Phys. Control. Fusion 55 (2013) 063001.",
    "WHAM": "D. Endrizzi et al., Physics basis for the Wisconsin HTS Axisymmetric Mirror (WHAM), "
            "J. Plasma Phys. 89 (2023) 975890501.",
    "MINIMARS": "Perkins et al., MINIMARS conceptual design, UCRL-92631 (1985), Table 1: 1219 MW, 600 MWe "
                "net, central cell 82 m x 0.5 m at 2.67 T, beta 0.6, 26 T chokes (via r2 garage-ladder).",
    "SCHWARTZ": "N.R. Schwartz, I.G. Abel et al., MCTrans++: a 0-D model for centrifugal mirrors, "
                "arXiv:2304.01496, Tables 4-5 reactor point: 5 MV, 3/18 T, n_e 6e19, 2a 25 cm, L 20 m, "
                "P_in 20 MW, Q_sci 7.0 (via r2 centrifugal-mirror).",
    # ---- FRC
    "SLOUGH": "J. Slough et al., MSNW final report, DOE OSTI 1038663, eq. 3 particle confinement "
              "tau_N = 3.2e-15 E^0.5 x_s^0.8 r_s^2.1 n^0.6 and the IPA-C prediction 8.5e11 D-T "
              "neutrons (via r2 frc-pulsed).",
    "SPENCER": "R.L. Spencer, M. Tuszewski, R.K. Linford, Adiabatic compression of elongated "
               "field-reversed configurations, Phys. Fluids 26 (1983) 1564.",
    "C2W": "H. Gota et al., Overview of C-2W, Nucl. Fusion 61 (2021) 106039: merged T > 1.5 keV, "
           "beam-sustained FRC, ~20 MW NBI.",
    "TUSZEWSKI": "M. Tuszewski, Field reversed configurations, Nucl. Fusion 28 (1988) 2033: "
                 "<beta> = 1 - x_s^2/2, FRC equilibrium.",
    # ---- pinches, focus, magneto-inertial
    "BENNETT": "W.H. Bennett, Magnetically self-focussing streams, Phys. Rev. 45 (1934) 890: "
               "mu0 I^2 / 8 pi = N k (T_e + T_i).",
    "FUZE": "Y. Zhang et al., Sustained neutron production from a sheared-flow stabilized Z pinch, "
            "PRL 122 (2019) 135001, arXiv:1806.05894: 200 kA, 1.25e5 +- 0.45e5 D-D neutrons/pulse "
            "at 20 % D; FuZE 370 kA ~4e7 (arXiv:2408.05171) (via r2 sfs-pinch).",
    "SHUMLAK": "U. Shumlak et al., SFS Z-pinch as a compact fusion device, IAEA FEC 2020 IAC/P4-952: "
               "reactor point 2 MA, a 120 um, 32 keV, 0.75 m (via r2 sfs-pinch; [X] design claim).",
    "DPF": "Dense plasma focus yields (PF-1000, MJOLNIR, FN-II, PF-400J, UNU/ICTP, FF-2B) and the "
           "fit Y = 10^10.17 (I/MA)^4.39, rms 0.57 dex, n = 8 (r2 focus-jets-ct dpf_fit.json).",
    "NIF": "H. Abu-Shawareb et al. (Indirect Drive ICF Collaboration), PRL 132 (2024) 065102: "
           "N221204, 3.15 MJ from 2.05 MJ of laser; LLNL 2025-04-07 8.6 MJ from 2.08 MJ "
           "(via r2 recent-results evidence.csv).",
    "ICFGAIN": "Target gain curves for indirect and direct drive: J.D. Lindl, Inertial confinement "
               "fusion (Springer 1998) ch. 3; LIFE design gain ~ 60-80 at 2-2.2 MJ (Dunne et al., "
               "Fusion Sci. Technol. 60 (2011) 19). Above gain ~4 nothing is measured.",
    "MAGLIF": "S.A. Slutz et al., Phys. Plasmas 17 (2010) 056303 (MagLIF scaling); M.R. Gomez et al., "
              "PRL 113 (2014) 155003 (2e12 D-D neutrons at 19 MA on Z).",
    "MTF": "Magnetised target / liner compression: P.Y. Chang et al. and General Fusion LM26 public "
           "claims; no measured scaling at reactor parameters.",
    "IEC": "Electrostatic/IEC: G.H. Miley and J. Sved, The IEC star-mode fusion neutron source, "
           "Appl. Radiat. Isot. 48 (1997) 1557; Rider (1995) limits; HFNG ~3e8 n/s (arXiv:1803.03723).",
    # ---- plant
    "PLANT": "reactor/plant.py in this repository: the lab's cycle-averaged ledger and cost model "
             "(its own SOURCES table cites every coefficient).",
    "DC": "Direct conversion of end-loss / charged exhaust: R.W. Moir and W.L. Barr, Venetian-blind "
          "direct energy converter, Nucl. Fusion 13 (1973) 35 (eta ~0.5-0.7); MINIMARS assumed 0.68.",
    "PULSEDPOWER": "Pulsed-power and capacitor-bank wall-plug efficiencies: Z ~0.15 wall to load; "
                   "LTD designs 0.3-0.5 (Stygar et al., PRSTAB 18 (2015) 110401).",
    "LASER": "Diode-pumped solid-state laser wall-plug efficiency ~10-18 % (LIFE: Bayramian et al., "
             "Fusion Sci. Technol. 60 (2011) 28). NIF flashlamp ~0.5-1 %.",
    "LAB": "Search-harness choice; the reason is in the note where it is used.",
}
