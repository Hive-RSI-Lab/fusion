"""Dated evidence table: every row is a number read from a page opened in this track.
Writes results/evidence.csv and results/evidence.json for other tracks.
Tags: M measured, X extrapolated/modelled by the source, N ours.
'snippet' in the note means the number came from a search-result snippet, not the opened page."""
import csv, json, os

U = {
 'nif': 'https://lmf.llnl.gov/science/pursuit-of-ignition',
 'w7x_ipp': 'https://www.ipp.mpg.de/5532945/w7x',
 'w7x_grulke': 'https://conferences.iaea.org/event/392/contributions/35595/attachments/19693/36421/1%20OV_Grulke_V2.pdf',
 'w7x_syn': 'https://conferences.iaea.org/event/392/contributions/35595/attachments/19693/33741/Grulke_synopsis.pdf',
 'w7x_dinklage': 'https://plan.events.mpg.de/event/187/contributions/2546/',
 'west': 'https://cea.fr/english/Pages/News/nuclear-fusion-west-beats-the-world-record-for-plasma-duration.aspx',
 'east': 'https://conferences.iaea.org/event/392/papers/35587/files/13985-EAST%20Oveview_2025IAEAManus_XG_v3.pdf',
 'hh70': 'https://gizmodo.com/it-took-10534-tries-but-a-chinese-fusion-reactor-just-kept-plasma-stable-for-3-hours-2000851001',
 'diiid_nt': 'https://arxiv.org/abs/2503.10854',
 'tcv_nt': 'https://plan.events.mpg.de/event/187/contributions/2560/',
 'stellaris': 'https://publikationen.bibliothek.kit.edu/1000179851/172386752',
 'inf2': 'https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/infinity-two-fusion-pilot-plant-baseline-plasma-physics-design/EFAA8FF6D37C95272E9F53AEFFE087A7',
 'thea_canis': 'https://arxiv.org/abs/2503.18960',
 'thea_helios': 'https://arxiv.org/html/2512.08027v3',
 'openstar': 'https://arxiv.org/abs/2508.17691',
 'simpson': 'https://arxiv.org/html/2602.20564',
 'ldx': 'https://www-pub.iaea.org/MTCD/meetings/PDFplus/2010/cn180/cn180_papers/icc_1-1ra.pdf',
 'rt1_2010': 'https://www-pub.iaea.org/MTCD/meetings/PDFplus/2010/cn180/cn180_papers/exc_9-4rb.pdf',
 'rt1_2015': 'https://nifs-repository.repo.nii.ac.jp/record/10797/files/Nucl.Fusion55_pp053019.pdf',
 'sparc': 'https://blog.cfs.energy/sparc-progress-doe-milestone-approvals-reflect-cfs-power-plant-maturity/',
 'wham': 'https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf',
 'wham_ans': 'https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test',
 'zap': 'https://archive.aps.org/dpp/2025/gp13/140',
 'helion': 'https://www.helionenergy.com/blog/how-we-conducted-and-measured-d-t-fusion',
 'tae': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11993635',
 'iss04': 'https://doi.org/10.1088/0029-5515/45/12/024',
}

# id, item, value, unit, date, source key, tag, note, families affected
ROWS = [
 # ---- NIF (target gain = yield / laser energy on target)
 ('nif-1', 'NIF yield 2022-12-05', 3.15, 'MJ', '2022-12-05', 'nif', 'M', 'laser 2.05 MJ', 'IFE'),
 ('nif-2', 'NIF yield 2023-07-30', 3.88, 'MJ', '2023-07-30', 'nif', 'M', 'laser 2.05 MJ', 'IFE'),
 ('nif-3', 'NIF yield 2024-02-12', 5.2, 'MJ', '2024-02-12', 'nif', 'M', 'laser 2.2 MJ', 'IFE'),
 ('nif-4', 'NIF yield 2025-02-23', 5.0, 'MJ', '2025-02-23', 'nif', 'M', 'laser 2.05 MJ; gain 2.44', 'IFE'),
 ('nif-5', 'NIF yield 2025-04-07 (record)', 8.6, 'MJ', '2025-04-07', 'nif', 'M', '+-0.45 MJ; laser 2.08 MJ; gain 4.13', 'IFE'),
 ('nif-6', 'NIF yield 2025-10-01', 3.5, 'MJ', '2025-10-01', 'nif', 'M', '+-0.17; laser 2.065 MJ; gain 1.74 (page; 3.5/2.065 = 1.69, the page value is kept)', 'IFE'),
 ('nif-7', 'NIF yield 2026-06-20', 7.9, 'MJ', '2026-06-20', 'nif', 'M', '+-0.4; gain about 3.8 (page)', 'IFE'),
 ('nif-8', 'NIF yield 2026-10-18', 2.2, 'MJ', '2026-10-18', 'nif', 'M', '+-0.1; gain >1', 'IFE'),
 ('nif-9', 'NIF best target gain to date', 4.13, '-', '2025-04-07', 'nif', 'M', '8.6/2.08', 'IFE'),
 ('nif-10', 'NIF yield 2023-10-08', 2.4, 'MJ', '2023-10-08', 'nif', 'M', 'laser 1.9 MJ', 'IFE'),
 ('nif-11', 'NIF yield 2023-10-30', 3.4, 'MJ', '2023-10-30', 'nif', 'M', 'laser 2.2 MJ', 'IFE'),
 ('nif-12', 'NIF yield 2024-11-18', 4.1, 'MJ', '2024-11-18', 'nif', 'M', 'laser 2.2 MJ', 'IFE'),
 ('nif-13', 'NIF yield 2025-06-22', 2.4, 'MJ', '2025-06-22', 'nif', 'M', '+-0.09; laser not stated', 'IFE'),
 # ---- W7-X
 ('w7x-1', 'W7-X record long-pulse triple product duration', 43, 's', '2025-05-22', 'w7x_ipp', 'M', 'end of OP2.3', 'QI stellarator'),
 ('w7x-2', 'W7-X triple product n T_i tau_E (2 s)', 1.12e20, 'keV s m^-3', '2025-10-15', 'w7x_grulke', 'M', 'IAEA FEC 2025 overview, NBI+ECRH, pellet-induced peaking', 'QI stellarator'),
 ('w7x-3', 'W7-X stored energy (record)', 1.8, 'MJ', '2025-10-15', 'w7x_syn', 'M', 'diamagnetic', 'QI stellarator'),
 ('w7x-4', 'W7-X T_e = T_i in record phase', 2.8, 'keV', '2025-10-15', 'w7x_grulke', 'M', 'IPP page: T_i about 30 MK', 'QI stellarator'),
 ('w7x-5', 'W7-X installed heating (ECRH + NBI)', 15.5, 'MW', '2025-10-15', 'w7x_grulke', 'M', 'operation-parameters table: ECRH 8.5 + NBI 7 MW installed (>10 each planned); record-phase absorbed power not stated, so 15.5 MW is an upper bound on P', 'QI stellarator'),
 ('w7x-6', 'W7-X energy turnover in a long pulse', 1.8, 'GJ', '2025-05-22', 'w7x_ipp', 'M', '360 s discharge', 'QI stellarator'),
 ('w7x-7', 'W7-X volume-avg beta at reduced field', 0.03, '-', '2025-05-22', 'w7x_ipp', 'M', 'at about 70% field', 'QI stellarator'),
 ('w7x-8', 'W7-X confinement renormalisation f_ren vs ISS04, low', 0.8, '-', '2026-05', 'w7x_dinklage', 'M', 'PSI/W7-X 2026 contribution', 'QI stellarator'),
 ('w7x-9', 'W7-X confinement renormalisation f_ren vs ISS04, high', 1.1, '-', '2026-05', 'w7x_dinklage', 'M', 'PSI/W7-X 2026 contribution', 'QI stellarator'),
 # ---- long pulses
 ('west-1', 'WEST pulse length', 1337, 's', '2025-02-12', 'west', 'M', 'about 2 MW, 50 MK; hydrogen, LH (snippet)', 'steady-state tokamak'),
 ('east-1', 'EAST H-mode pulse length', 1066, 's', '2025-01', 'east', 'M', 'previous record 403 s', 'steady-state tokamak'),
 ('east-2', 'EAST injected energy in 1066 s pulse', 3.05, 'GJ', '2025-01', 'east', 'M', 'RF 3 MW (LH 1.1 + EC 1.9), fully non-inductive', 'steady-state tokamak'),
 ('east-3', 'EAST H98y2 in long pulse', 1.3, '-', '2025-01', 'east', 'M', '>1.3, e-ITB; beta_p 2.0; f_bs about 0.5; n/nG 0.6; Ip 0.3 MA', 'steady-state tokamak; D-He3 ST'),
 ('hh70-1', 'HH70 (HTS tokamak) pulse length', 11339, 's', '2026-12-08', 'hh70', 'M', 'company claim via press, T_e 0.9 keV; no density/current given; not peer reviewed', 'HTS tokamak'),
 # ---- negative triangularity
 ('nt-1', 'DIII-D NT Greenwald fraction (gas puff only)', 2.0, '-', '2025-03', 'diiid_nt', 'M', 'up to about 2; separatrix density slightly below nG', 'Greenwald-free tokamak'),
 ('nt-2', 'DIII-D NT f_G at 11.8 MW', 1.95, '-', '2025-03', 'diiid_nt', 'M', 'beta_N about 2 (snippet)', 'Greenwald-free tokamak'),
 ('nt-3', 'TCV NT H98 (L-mode, detached divertor)', 1.4, '-', '2026-05-22', 'tcv_nt', 'M', 'delta about -0.3, 550 kW NBI, f_G 0.4, beta_N 1.6 stationary; N seeding cost 10%', 'NT tokamak'),
 # ---- stellarator designs
 ('stel-1', 'Stellaris Point A tau_E', 1.46, 's', '2025', 'stellaris', 'X', 'a 1.3, R 12.74, B 9 T, V 425 m3, S 327 m2, f_ren 1.0, W 504.65 MJ, <n_e> 3.17e20 = n_Sudo (ratio 1.00), P/S 1.18 MW/m2, Pfus 2700 MW', 'QI stellarator'),
 ('stel-2', 'Stellaris Point B tau_E', 1.99, 's', '2025', 'stellaris', 'X', 'W 533.14 MJ, <n_e> 4.21e20, Q 182, Sudo 1.55', 'QI stellarator'),
 ('stel-3', 'Stellaris volume-avg beta (A)', 0.0276, '-', '2025', 'stellaris', 'X', '', 'QI stellarator'),
 ('inf2-1', 'Infinity Two fusion power', 800, 'MW', '2025', 'inf2', 'X', 'R 12.5, a 1.25, B 9 T, <n_e> about 2e20, <beta> 1.6%, Q 40, 20 MW ECRH', 'QI stellarator'),
 ('inf2-2', 'Infinity Two tau_E over ISS04', 1.15, '-', '2025', 'inf2', 'X', 'APS 2025 abstract, snippet only', 'QI stellarator'),
 ('thea-1', 'Thea Canis 3x3 HTS planar-coil field control', 0.01, 'relative error', '2025-03-19', 'thea_canis', 'M', '9 coils at 20 K, closed loop within 1% of predicted field', 'planar-coil stellarator'),
 ('thea-2', 'Thea Helios H_ISS04 assumed', 1.4, '-', '2025-12', 'thea_helios', 'X', 'R 8 m, B 6 T, 958 MW fusion, 390 MWe', 'planar-coil stellarator'),
 # ---- dipole
 ('dip-1', 'OpenStar Junior field (first plasma late 2024)', 5.6, 'T', '2025-08', 'openstar', 'M', 'REBCO levitated dipole, <50 kW ECRH; no beta or tau reported', 'dipole'),
 ('dip-2', 'LDX peak local beta (hot electrons)', 0.2, '-', '2010', 'ldx', 'M', 'hot e > 50 keV; thermal T_e about 0.2 keV, n_e about 1e18', 'dipole'),
 ('dip-3', 'RT-1 max local beta (hot electrons)', 0.7, '-', '2010', 'rt1_2010', 'M', 'electrons about 70% hot (about 50 keV)', 'dipole'),
 ('dip-4', 'RT-1 hot-component confinement time', 0.6, 's', '2010', 'rt1_2010', 'M', 'hot electrons, not thermal ions', 'dipole'),
 ('dip-5', 'RT-1 local electron beta', 1.0, '-', '2015', 'rt1_2015', 'M', '>1; density below 8.4e17 cutoff, cold ions', 'dipole'),
 ('dip-6', 'Simpson D-T dipole A: tau_E', 3.5, 's', '2026-02-24', 'simpson', 'X', 'U_p 543 MJ, P_brem 21.5 MW, V 1.36e4 m3, <beta> 4.37%, Pfus 667, Paux 44.5, gross 296 MWe, net 208 MWe', 'dipole'),
 ('dip-7', 'Simpson D-T dipole B: tau_E', 5.9, 's', '2026-02-24', 'simpson', 'X', 'U_p 263 MJ, P_brem 9.5 MW, V 7.41e3 m3, <beta> 4.84%, Pfus 237, Paux 15.8, gross 106, net 74.5 MWe', 'dipole'),
 ('dip-8', 'Simpson D-T dipole A / B plasma stored energy U_p (A)', 543, 'MJ', '2026-02-24', 'simpson', 'X', 'Table 6: U_p 543 / 263 MJ; P_brem 21.5 / 9.5 MW', 'dipole'),
 ('stel-4', 'Stellaris Point A <n_e>/n_Sudo', 1.00, '-', '2025', 'stellaris', 'X', 'Table 5; Point B 1.55 would violate the Sudo limit', 'QI stellarator'),
 # ---- tokamak status
 ('sparc-1', 'SPARC assembly completion', 0.8, 'fraction', '2026-08-05', 'sparc', 'M', 'company blog: almost 80% complete; no plasma yet', 'ARC baseline'),
 # ---- mirrors, pinches, FRC, pulsed
 ('wham-1', 'WHAM HTS mirror field', 17.0, 'T', '2025-10', 'wham', 'M', 'multi-month operation', 'mirror'),
 ('wham-2', 'WHAM direct energy converter net efficiency', 0.34, '-', '2026-08-03', 'wham', 'M', 'preliminary, single stage; TMX historical 48% at 67 W', 'mirror'),
 ('wham-3', 'WHAM density range', 1e20, 'm^-3', '2026-08-03', 'wham', 'M', '1e18-1e20; ECH 100-400 kW, 5-10 ms pulses', 'mirror'),
 ('zap-1', 'FuZE-Q neutron yield per pulse', 1e10, 'n/pulse', '2025-11', 'zap', 'M', '>1e10 at tens of GW input (APS DPP 2025 abstract; snippet); 5e9 in 2024', 'SFS Z-pinch'),
 ('hel-1', 'Helion Polaris first private D-T pulses', 6, 'pulses', '2026-02-13', 'helion', 'M', 'about 10x neutron signal over D-D; 150 MC quoted; no yield, Q or recovery fraction published', 'pulsed FRC'),
 ('tae-1', 'TAE Norm NBI-only FRC injected beam power', 13, 'MW', '2025-04-12', 'tae', 'M', '8 beams 15 keV, about 8 MW absorbed; 6 mWb, 300-350 kA, 9-10 kJ thermal, about 40 ms; no tau_E', 'FRC'),
 # ---- scaling law
 ('iss04-1', 'ISS04 coefficient (n in 1e19)', 0.134, '-', '2005', 'iss04', 'X', 'Infinity Two Eq. 2.2 writes 0.465 with n in 1e20 = 0.134*10^0.54; Stellaris Eq. A.7 writes 0.134', 'QI stellarator'),
]


def main():
    os.makedirs('results', exist_ok=True)
    keys = ['id', 'item', 'value', 'unit', 'date', 'source_url', 'tag', 'note', 'families_affected']
    out = []
    for r in ROWS:
        d = dict(zip(keys, (r[0], r[1], r[2], r[3], r[4], U[r[5]], r[6], r[7], r[8])))
        out.append(d)
    with open('results/evidence.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(out)
    json.dump(out, open('results/evidence.json', 'w'), indent=1)
    # NIF gain series (computed, not hand-entered) for iife.py
    print(f'evidence rows: {len(out)}')


if __name__ == '__main__':
    main()
