# Concept search results (run `full8`)

8,666,240 evaluations over 44 families and hybrids (4,000 Latin-hypercube points each, then differential evolution on five objectives), 1452 s. Every point is scored on the same whole-plant ledger (`reactor/plant.py`).

**Solid** = feasible (every margin within its limit) and resting only on measured or design-study scalings inside their validity ranges. **Speculative** = feasible only with an unvalidated (S) scaling or outside a scaling's range: listed, never counted as a win.

## Calibration against the plant ledger

The search's tokamak, pinned at `reactor/plant.py`'s reference plasmas and their heating mix (`calibrate.py`):

| case | plant.py Q_eng | family on the case's assumptions | harness Q_eng | harness / plant.py | all heating at 0.5 | within 10% | harness, family's own heating mix |
|---|---:|---:|---:|---:|---:|---|---:|
| ARC 2015 | 1.966 | 1.966 | 1.836 | 0.934 | 2.000 | yes | 1.827 |
| ARC V0 | 2.406 | 2.406 | 2.406 | 1.000 | 2.000 | yes | 1.827 |
| pulsed example | 2.602 | 2.602 | 2.602 | 1.000 | 2.247 | yes | 2.602 |

## Families

Counts are over the Latin hypercube, an even sample of each family's box; the last column is the differential-evolution evaluations on top.

| family | sampled | ran | feasible | solid | commonest limiting physics | DE evaluations |
|---|---:|---:|---:|---:|---|---:|
| centrifugal | 4,000 | 2,527 | 681 | 0 | insulator_voltage 1097; coil_peak_field 804; end_heat_flux 487 | 192,960 |
| dpf | 4,000 | 4,000 | 4,000 | 0 | neutron_wall_load 4000 | 192,960 |
| dpf+dc | 4,000 | 4,000 | 4,000 | 345 | neutron_wall_load 4000 | 192,960 |
| frc_pulsed | 4,000 | 4,000 | 2,330 | 0 | frc_tilt_compression 3439; radiation_collapse 238; coil_peak_field 232 | 192,960 |
| frc_pulsed+dc | 4,000 | 4,000 | 2,327 | 0 | frc_tilt_compression 3451; coil_peak_field 292; radiation_collapse 238 | 192,960 |
| frc_pulsed+spin | 4,000 | 4,000 | 2,332 | 0 | frc_tilt_compression 3473; coil_peak_field 266; radiation_collapse 236 | 192,960 |
| frc_pulsed+spin+dc | 4,000 | 4,000 | 2,325 | 0 | frc_tilt_compression 3435; coil_peak_field 301; radiation_collapse 238 | 192,960 |
| frc_steady | 4,000 | 4,000 | 2,862 | 56 | frc_tilt_s_over_E 3570; neutron_wall_load 229; coil_peak_field 173 | 192,960 |
| frc_steady+dc | 4,000 | 4,000 | 2,896 | 31 | frc_tilt_s_over_E 3736; coil_peak_field 175; neutron_wall_load 58 | 192,960 |
| frc_steady+spin | 4,000 | 4,000 | 2,861 | 0 | frc_tilt_s_over_E 3710; coil_peak_field 168; neutron_wall_load 76 | 192,960 |
| frc_steady+spin+dc | 4,000 | 4,000 | 2,872 | 0 | frc_tilt_s_over_E 3710; coil_peak_field 180; neutron_wall_load 68 | 192,960 |
| iec | 4,000 | 4,000 | 1,194 | 11 | rider_nonequilibrium 1710; grid_heat 1122; space_charge 878 | 192,960 |
| iec+dc | 4,000 | 4,000 | 1,183 | 0 | rider_nonequilibrium 1693; grid_heat 1099; space_charge 901 | 192,960 |
| inv_aneutronic_cf_bypass | 4,000 | 4,000 | 782 | 0 | burning_balance 1658; end_heat_flux 982; insulator_voltage 875 | 192,960 |
| inv_aneutronic_frc_twdec | 4,000 | 4,000 | 570 | 0 | end_heat_flux 3875; coil_peak_field 78; beam_orbit_in_separatrix 47 | 192,960 |
| inv_assist_hotion_tok | 4,000 | 4,000 | 3 | 0 | beam_penetration 919; hot_ion_balance 756; radial_build 661 | 192,960 |
| inv_assist_magfi | 4,000 | 4,000 | 450 | 0 | fi_ignition 2060; chamber_fluence 859; coil_peak_field 373 | 192,960 |
| inv_compress_frc_vortex | 4,000 | 4,000 | 24 | 0 | frc_tilt_sstar 2936; frc_lifetime 899; chamber_yield 83 | 192,960 |
| inv_compress_frc_zpinch | 4,000 | 4,000 | 429 | 0 | frc_tilt_sstar 1752; implosion_time 1746; driver_rep_rate 256 | 192,960 |
| inv_endplug_cf_tandem | 4,000 | 3,927 | 1,263 | 0 | insulator_voltage 1649; coil_peak_field 1518; end_heat_flux 647 | 192,960 |
| inv_endplug_linked_mirror | 4,000 | 3,805 | 889 | 0 | confinement_fren 1061; coil_peak_field 869; coil_gap 832 | 192,960 |
| inv_small_cu_rfp | 4,000 | 4,000 | 104 | 0 | cs_flux 2005; confinement_H 1396; divertor_Psep_R 306 | 192,960 |
| inv_small_cu_st | 4,000 | 4,000 | 19 | 0 | confinement_H 2750; divertor_Psep_R 1069; beta 75 | 192,960 |
| inv_wildcard_bs_stellamak | 4,000 | 4,000 | 33 | 0 | confinement_H 1695; external_transform_floor 1202; divertor_Psep_R 921 | 192,960 |
| inv_wildcard_liquid_stell | 4,000 | 4,000 | 92 | 0 | confinement_fren 2063; divertor_Psep_R 1327; beta 294 | 192,960 |
| laser_icf | 4,000 | 4,000 | 1,684 | 31 | laser_rep_rate 1945; target_gain 1464; chamber_fluence 297 | 192,960 |
| maglif | 4,000 | 4,000 | 1,366 | 0 | driver_rep_rate 3093; chamber_fluence 585; chamber_yield 322 | 192,960 |
| mirror | 4,000 | 1,748 | 993 | 962 | coil_peak_field 1368; fast_ion_flr 338; beta 42 | 192,960 |
| mtf | 4,000 | 4,000 | 2,080 | 0 | target_lifetime 2317; rep_rate 1682; chamber_fluence 1 | 192,960 |
| stellarator | 4,000 | 4,000 | 83 | 1 | confinement_fren 2297; divertor_Psep_R 1174; beta 284 | 192,960 |
| stellarator+fuel | 4,000 | 4,000 | 17 | 0 | confinement_fren 2445; radiation_collapse 1112; divertor_Psep_R 297 | 192,960 |
| stellarator+hotion | 4,000 | 4,000 | 14 | 0 | confinement_fren 1457; divertor_Psep_R 1327; ion_heating_balance 845 | 192,960 |
| stellarator+spin | 4,000 | 4,000 | 125 | 0 | confinement_fren 1839; divertor_Psep_R 1531; coil_peak_field 276 | 192,960 |
| tandem | 4,000 | 3,990 | 1,760 | 0 | coil_peak_field 1664; neutron_wall_load 1557; beta 769 | 192,960 |
| tokamak | 4,000 | 3,849 | 17 | 13 | divertor_Psep_R 1055; cs_flux 976; confinement_H 731 | 192,960 |
| tokamak+fuel | 4,000 | 3,862 | 20 | 10 | LH_threshold 2290; divertor_Psep_R 451; radial_build 420 | 192,960 |
| tokamak+fuel+dc | 4,000 | 3,821 | 13 | 0 | LH_threshold 2271; divertor_Psep_R 474; radial_build 405 | 192,960 |
| tokamak+fuel+mirrorwall | 4,000 | 3,799 | 21 | 0 | LH_threshold 2126; divertor_Psep_R 524; radial_build 397 | 192,960 |
| tokamak+hotion | 4,000 | 3,817 | 5 | 2 | divertor_Psep_R 1205; cs_flux 920; confinement_H 718 | 192,960 |
| tokamak+spin | 4,000 | 3,822 | 17 | 0 | divertor_Psep_R 1337; cs_flux 922; confinement_H 642 | 192,960 |
| zpinch_sfs | 4,000 | 3,584 | 2,649 | 293 | electrode_heat_load 2930; radiation_collapse 654 | 192,960 |
| zpinch_sfs+dc | 4,000 | 3,579 | 2,614 | 133 | electrode_heat_load 2912; radiation_collapse 667 | 192,960 |
| zpinch_sfs+spin | 4,000 | 3,578 | 2,599 | 0 | electrode_heat_load 2902; radiation_collapse 676 | 192,960 |
| zpinch_sfs+spin+dc | 4,000 | 3,598 | 2,605 | 0 | electrode_heat_load 2938; radiation_collapse 660 | 192,960 |

## Ranked: best feasible design per family

Tokamak baseline (best solid tokamak, counting a tokamak+fuel that chose D-T as a tokamak): Q_eng = 4.36 with plant.py's per-system heating wall-plugs; 4.1 with every heating system at 0.5 (for the design shown). Each row shows the cheapest design within 1 % of its family's best Q_eng, so a row's Q_eng can sit up to 1 % under that best; the baseline and the beats compare the bests. Best solid stellarator: Q_eng 3.77; 4.05 with every heating system at 0.5, so the tokamak's lead depends on its ICRF heating at 0.70 (the stellarator's ECRH is 0.35) and on the divertor limit (see the README).

The last column pushes the fixed design shown, which usually sits on several limits at once, so 'infeasible' there means that design breaks, not that the family does: re-optimised under the same push, the solid tokamak and stellarator lose only a few per cent (`REVIEW.md`, round 5).

| # | family | class | fuel | Q_eng | Q_sci | P_fus MW | P_net MW | overnight M$ | M$ per net MWe | Q_eng at ≤500 MW fusion | COE $/MWh | size m | limiting | least certain (1σ push → Q_eng) |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | tokamak+hotion | solid | DT | 4.33 | 99.7 | 2926 | 1009 | 10843 | 10.7 | 2.98 | 181 | 6.6 | neutron_wall_load 0.99 | line_radiation → infeasible |
| 2 | tokamak+fuel | solid | DT | 4.32 | 99.6 | 3071 | 1059 | 11342 | 10.7 | 2.99 | 181 | 6.8 | divertor_Psep_R 1.00 | line_radiation → infeasible |
| 3 | tokamak | solid | DT | 4.31 | 98.6 | 2939 | 1013 | 10884 | 10.7 | 2.98 | 181 | 6.6 | neutron_wall_load 1.00 | line_radiation → infeasible |
| 4 | stellarator+hotion | solid | DT | 3.81 | 99.9 | 3092 | 1077 | 9450 | 8.77 | 2.21 | 151 | 8 | beta 1.00 | line_radiation → infeasible |
| 5 | stellarator | solid | DT | 3.77 | 100 | 2931 | 1017 | 9179 | 9.02 | 2.19 | 156 | 8 | beta 1.00 | line_radiation → infeasible |
| 6 | stellarator+fuel | solid | DT | 3.77 | 100 | 2931 | 1017 | 9179 | 9.02 | 2.19 | 156 | 8 | beta 1.00 | line_radiation → infeasible |
| 7 | laser_icf | solid | DT | 0.324 | 4.18 | 124 | -146 | 3702 | – | 0.324 | – | 2.7 | laser_rep_rate 0.92 | laser_rep_dpssl → infeasible |
| 8 | mirror | solid | DT | 0.216 | 0.0647 | 32 | -1356 | 4727 | – | 0.216 | – | 2.2 | fast_ion_flr 0.79 | mirror_flr → infeasible |
| 9 | frc_steady+dc | solid | DDcat | 0.191 | 3.21e-11 | 0 | -866 | 2593 | – | 0.191 | – | 1 | frc_tilt_s_over_E 0.15 | dc_open → 0.169 |
| 10 | frc_steady | solid | DT | 0.0985 | 4.42e-10 | 0 | -846 | 2159 | – | 0.0985 | – | 1.1 | frc_tilt_s_over_E 0.19 | frc_c2_tau_E → 0.0965 |
| 11 | zpinch_sfs+dc | solid | DDcat | 0.0583 | 2.61e-11 | 0 | -13 | 792 | – | 0.0583 | – | 0.77 | electrode_heat_load 0.91 | bennett_relation → infeasible |
| 12 | zpinch_sfs | solid | DT | 0.0556 | 5.75e-10 | 0 | -13 | 792 | – | 0.0556 | – | 0.78 | electrode_heat_load 0.95 | bennett_relation → infeasible |
| 13 | dpf+dc | solid | DDcat | 0.0271 | 1.33e-06 | 0 | -11 | 766 | – | 0.0271 | – | 0.29 | neutron_wall_load 0.00 | dpf_bank_energy → 0.0123 |
| 14 | iec | solid | DD | 0.00101 | 9.59e-09 | 0 | -8 | 749 | – | 0.00101 | – | 0.17 | grid_heat 1.00 | iec_grid_radiative → infeasible |
| 15 | inv_assist_magfi | speculative | DT | 5.06 | 443 | 2358 | 887 | 7831 | 8.83 | 4.19 | 146 | 2.6 | chamber_yield 1.00 | inv_assist_magfi_coupling → infeasible |
| 16 | tokamak+fuel+dc | speculative | DT | 4.71 | 99.9 | 4179 | 1536 | 14397 | 9.38 | 3.38 | 160 | 6.9 | divertor_Psep_R 1.00 | synchrotron_albajar → infeasible |
| 17 | tokamak+spin | speculative | DT | 4.65 | 99.4 | 8404 | 2950 | 23785 | 8.06 | 3.12 | 140 | 8.5 | vertical_stability 0.99 | spin_polarised → infeasible |
| 18 | tokamak | speculative | DT | 4.63 | 98.5 | 7739 | 2721 | 21770 | 8 | 2.99 | 139 | 8.4 | confinement_H 1.00 | synchrotron_albajar → infeasible |
| 19 | tokamak+fuel | speculative | DT | 4.62 | 99 | 7724 | 2711 | 21812 | 8.04 | 3 | 140 | 8.4 | cs_flux 1.00 | synchrotron_albajar → infeasible |
| 20 | tokamak+hotion | speculative | DT | 4.62 | 99 | 7724 | 2711 | 21812 | 8.04 | 3.02 | 140 | 8.4 | cs_flux 1.00 | synchrotron_albajar → infeasible |
| 21 | tokamak+fuel+mirrorwall | speculative | DT | 4.55 | 99.8 | 6648 | 2329 | 21051 | 9.04 | 3.04 | 155 | 8.5 | divertor_Psep_R 0.99 | sync_wall_reflectivity → infeasible |
| 22 | tandem | speculative | DT | 4.25 | 76 | 17841 | 7253 | 43365 | 5.98 | 2.64 | 109 | 15 | neutron_wall_load 1.00 | neutron_wall_load → infeasible |
| 23 | inv_wildcard_liquid_stell | speculative | DT | 4.09 | 99.8 | 44278 | 15793 | 95595 | 6.05 | 1.86 | 105 | 21 | liquid_surface_heat 1.00 | line_radiation → infeasible |
| 24 | inv_wildcard_bs_stellamak | speculative | DT | 3.88 | 99.8 | 1264 | 443 | 5694 | 12.8 | 1.89 | 214 | 4.7 | divertor_Psep_R 1.00 | inv_wildcard_conf_blend → infeasible |
| 25 | stellarator+fuel | speculative | DT | 3.85 | 100 | 30844 | 10777 | 74487 | 6.91 | 2.2 | 123 | 25 | neutron_wall_load 1.00 | line_radiation → infeasible |
| 26 | stellarator+spin | speculative | DT | 3.85 | 100 | 30840 | 10776 | 73340 | 6.81 | 2.21 | 121 | 25 | neutron_wall_load 1.00 | spin_polarised → infeasible |
| 27 | stellarator | speculative | DT | 3.85 | 100 | 30829 | 10772 | 74459 | 6.91 | 2.19 | 123 | 25 | beta 1.00 | line_radiation → infeasible |
| 28 | stellarator+hotion | speculative | DT | 3.85 | 100 | 30832 | 10773 | 74322 | 6.9 | 2.21 | 122 | 25 | neutron_wall_load 1.00 | line_radiation → infeasible |
| 29 | laser_icf | speculative | DT | 3.84 | 135 | 2400 | 836 | 7606 | 9.1 | 3.39 | 150 | 2.6 | chamber_clearing 1.00 | icf_direct_drive → infeasible |
| 30 | inv_endplug_linked_mirror | speculative | DT | 3.76 | 99.7 | 9972 | 3457 | 39319 | 11.4 | 1.2 | 197 | 13 | heating_floor 1.00 | inv_endplug_link_iss04 → infeasible |
| 31 | inv_small_cu_rfp | speculative | DT | 2.65 | 99 | 2025 | 548 | 5526 | 10.1 | 1.63 | 168 | 6.5 | divertor_Psep_R 1.00 | inv_small_rfp_confinement → infeasible |
| 32 | inv_aneutronic_frc_twdec | speculative | DHe3 | 1.97 | 18.8 | 64642 | 17422 | 133370 | 7.66 | 0.245 | 128 | 13 | end_heat_flux 0.71 | inv_aneutronic_frc_product_orbit → infeasible |
| 33 | centrifugal | speculative | DT | 1.46 | 4.36 | 128 | 26 | 2043 | 78.1 | 1.46 | 1316 | 3.2 | insulator_voltage 1.00 | centrifugal_insulator → infeasible |
| 34 | maglif | speculative | DT | 1.3 | 17.4 | 40 | 4 | 2675 | 597 | 1.3 | 9575 | 2.6 | chamber_yield 1.00 | maglif_design_yield → infeasible |
| 35 | inv_endplug_cf_tandem | speculative | DT | 1.28 | 3.9 | 152 | 22 | 2913 | 134 | 1.28 | 2290 | 4.2 | insulator_voltage 1.00 | centrifugal_insulator → infeasible |
| 36 | inv_assist_hotion_tok | speculative | DT | 1.21 | 14.1 | 1807 | 157 | 12417 | 79 | 0.576 | 1317 | 9 | vertical_stability 1.00 | inv_assist_nbi_stopping → infeasible |
| 37 | frc_pulsed+spin+dc | speculative | DT | 1.02 | 1.88 | 218 | 3 | 3566 | 1.42e+03 | 1.02 | 22029 | 1.5 | neutron_wall_load 1.00 | spin_polarised → infeasible |
| 38 | iec+dc | speculative | DT | 1.01 | 0.814 | 303790 | 2330 | 3070200 | 1.32e+03 | 0.708 | 20187 | 4.8 | rider_nonequilibrium 1.00 | rider_nonequilibrium → infeasible |
| 39 | frc_pulsed+spin | speculative | DT | 0.906 | 1.89 | 181 | -13 | 2886 | – | 0.906 | – | 1.4 | neutron_wall_load 1.00 | spin_polarised → infeasible |
| 40 | frc_pulsed+dc | speculative | DT | 0.904 | 1.53 | 200 | -17 | 3410 | – | 0.904 | – | 1.4 | coil_peak_field 1.00 | neutron_wall_load → infeasible |
| 41 | frc_pulsed | speculative | DT | 0.82 | 1.53 | 193 | -31 | 3263 | – | 0.82 | – | 1.4 | neutron_wall_load 1.00 | neutron_wall_load → infeasible |
| 42 | mtf | speculative | DT | 0.685 | 1.77 | 227 | -65 | 7498 | – | 0.685 | – | 2 | chamber_fluence 1.00 | mtf_liner_coupling → infeasible |
| 43 | iec | speculative | DT | 0.635 | 0.796 | 246280 | -137730 | 2209000 | – | 0.374 | – | 4.8 | rider_nonequilibrium 1.00 | rider_nonequilibrium → infeasible |
| 44 | inv_small_cu_st | speculative | DT | 0.607 | 5.36 | 570 | -182 | 4975 | – | 0.569 | – | 6 | confinement_H 1.00 | psep_over_R → infeasible |
| 45 | inv_aneutronic_cf_bypass | speculative | DHe3 | 0.444 | 1.06e-06 | 0 | -71 | 1836 | – | 0.444 | – | 2.9 | burning_balance 1.00 | end_heat_flux → infeasible |
| 46 | frc_steady+spin+dc | speculative | DT | 0.374 | 1.44 | 13646 | -24728 | 94177 | – | 0.253 | – | 16 | frc_tilt_s_over_E 0.98 | frc_s_over_e → infeasible |
| 47 | dpf+dc | speculative | DT | 0.336 | 0.00124 | 0 | -214 | 1002 | – | 0.336 | – | 0.35 | neutron_wall_load 0.03 | dpf_bank_energy → 0.324 |
| 48 | dpf | speculative | DT | 0.336 | 0.00134 | 0 | -213 | 1001 | – | 0.336 | – | 0.32 | neutron_wall_load 0.04 | dpf_bank_energy → 0.324 |
| 49 | frc_steady+dc | speculative | DT | 0.303 | 0.87 | 8818 | -29163 | 90484 | – | 0.238 | – | 16 | frc_tilt_s_over_E 0.97 | frc_s_over_e → infeasible |
| 50 | frc_steady+spin | speculative | DT | 0.259 | 1.44 | 13876 | -29742 | 84106 | – | 0.157 | – | 16 | frc_tilt_s_over_E 0.98 | frc_s_over_e → infeasible |
| 51 | mirror | speculative | DT | 0.233 | 0.204 | 133 | -1759 | 6753 | – | 0.233 | – | 2.9 | beta 0.98 | mirror_beta → infeasible |
| 52 | zpinch_sfs+spin+dc | speculative | pB11 | 0.224 | 5.6e-08 | 0 | -22 | 790 | – | 0.224 | – | 0.58 | electrode_heat_load 1.00 | bennett_relation → infeasible |
| 53 | zpinch_sfs | speculative | DT | 0.222 | 1.79e-06 | 0 | -22 | 836 | – | 0.222 | – | 0.43 | radiation_collapse 1.00 | sfs_adiabatic_radius → infeasible |
| 54 | zpinch_sfs+spin | speculative | pB11 | 0.222 | 4.88e-08 | 0 | -22 | 658 | – | 0.222 | – | 0.76 | electrode_heat_load 1.00 | bennett_relation → infeasible |
| 55 | zpinch_sfs+dc | speculative | pB11 | 0.222 | 1.64e-07 | 0 | -23 | 693 | – | 0.222 | – | 0.78 | electrode_heat_load 1.00 | sfs_adiabatic_radius → infeasible |
| 56 | frc_steady | speculative | DT | 0.197 | 0.874 | 9048 | -34397 | 81265 | – | 0.146 | – | 16 | frc_tilt_s_over_E 0.98 | frc_s_over_e → infeasible |
| 57 | inv_compress_frc_vortex | speculative | DT | 0.188 | 4.85e-05 | 0 | -523 | 16768 | – | 0.188 | – | 5.4 | rep_rate 1.00 | mtf_rep_rate → infeasible |
| 58 | inv_compress_frc_zpinch | speculative | DT | 0.157 | 2.04e-05 | 0 | -164 | 33341 | – | 0.157 | – | 2 | driver_rep_rate 1.00 | maglif_rep_ltd → infeasible |

## Small machines: fusion power at or under 500 MW

Q_eng rewards size (fixed loads spread over a bigger plant), so this view caps the fusion power averaged over the cycle for every family (flat-top times duty for a pulsed tokamak, the shot-rate average for a pulsed driver; a pulsed tokamak's flat-top runs above the cap). The sweep optimises for it directly: evolution runs for Q_eng and for overnight cost per net MW, both under the cap. Q_eng above 1 is needed to go small but is not enough: a row that makes only a few MW net (a single-driver machine pinned below the cap by its driver's yield and rate) is not a plant. Cost per net MWe is overnight cost over net electric power; there is none where the plant makes no net power.

### Best solid design per family

Solid families that make net power under the cap: tokamak+fuel, tokamak+hotion, tokamak, stellarator+hotion, stellarator+fuel, stellarator.

| family | fuel | Q_eng | Q_sci | P_fus MW, cycle average | P_net MW | size m | M$ per net MWe | limiting | least certain (1σ push → Q_eng) | cheapest design: M$ per net MWe (its Q_eng, P_net MW) |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| tokamak+fuel | DT | 2.99 | 96.7 | 498 | 156 | 4.4 | 26.1 | cs_flux 1.00 | cs_flux → infeasible | 22.9 (2.24, 130) |
| tokamak+hotion | DT | 2.98 | 98.6 | 500 | 156 | 4.4 | 25.5 | vertical_stability 1.00 | cs_flux → infeasible | 20.4 (2.42, 137) |
| tokamak | DT | 2.98 | 98.5 | 499 | 156 | 4.5 | 25.7 | vertical_stability 1.00 | cs_flux → infeasible | 24.6 (2.85, 152) |
| stellarator+hotion | DT | 2.21 | 100 | 500 | 129 | 7.1 | 33.6 | coil_gap 1.00 | stell_coil_gap → infeasible | 24.9 (1.99, 117) |
| stellarator+fuel | DT | 2.19 | 100 | 500 | 128 | 7.1 | 34.3 | coil_gap 0.99 | stell_coil_gap → infeasible | 25.4 (1.97, 116) |
| stellarator | DT | 2.19 | 99.9 | 500 | 128 | 7.1 | 34.3 | coil_gap 0.99 | stell_coil_gap → infeasible | 25.4 (1.97, 116) |

No solid design makes net power under the cap in: laser_icf (best Q_eng 0.32, limited by laser_rep_rate), mirror (best Q_eng 0.22, limited by fast_ion_flr), frc_steady+dc (best Q_eng 0.19, limited by frc_tilt_s_over_E), frc_steady (best Q_eng 0.10, limited by frc_tilt_s_over_E), zpinch_sfs+dc (best Q_eng 0.06, limited by electrode_heat_load), zpinch_sfs (best Q_eng 0.06, limited by electrode_heat_load), dpf+dc (best Q_eng 0.03, limited by neutron_wall_load), iec (best Q_eng 0.00, limited by grid_heat). Their rows are in `small.csv`.

### Best speculative design per family

These rest on at least one unvalidated or out-of-range scaling, so they show where a family might go small, not that it can.

| family | fuel | Q_eng | Q_sci | P_fus MW, cycle average | P_net MW | size m | M$ per net MWe | limiting | least certain (1σ push → Q_eng) | cheapest design: M$ per net MWe (its Q_eng, P_net MW) |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| inv_assist_magfi | DT | 4.19 | 440 | 499 | 178 | 2.5 | 23.9 | chamber_fluence 0.98 | inv_assist_magfi_coupling → infeasible | 17 (3.92, 175) |
| laser_icf | DT | 3.39 | 127 | 493 | 164 | 2.9 | 26.1 | target_gain 0.98 | icf_direct_drive → infeasible | 26.1 (3.39, 164) |
| tokamak+fuel+dc | DT | 3.38 | 96.2 | 499 | 184 | 4.4 | 21.9 | cs_flux 1.00 | cs_flux → infeasible | 17.2 (2.74, 166) |
| tokamak+spin | DT | 3.12 | 94.8 | 499 | 159 | 4.3 | 23.2 | vertical_stability 1.00 | cs_flux → infeasible | 18.1 (2.6, 144) |
| tokamak+fuel+mirrorwall | DT | 3.04 | 98.1 | 500 | 157 | 4.6 | 25.4 | vertical_stability 0.99 | cs_flux → infeasible | 23.5 (2.1, 120) |
| tokamak+hotion | DT | 3.02 | 91.6 | 490 | 154 | 4.5 | 25.6 | confinement_H 0.99 | cs_flux → infeasible | 20.4 (2.43, 137) |
| tokamak+fuel | DT | 3 | 99.7 | 490 | 153 | 4.2 | 25.1 | vertical_stability 1.00 | cs_flux → infeasible | 21.6 (2.26, 127) |
| tokamak | DT | 2.99 | 98.5 | 495 | 155 | 4.5 | 25.9 | vertical_stability 1.00 | cs_flux → infeasible | 24.6 (2.78, 150) |
| tandem | DT | 2.64 | 47 | 498 | 160 | 5 | 25.9 | beta 1.00 | mirror_beta → infeasible | 22.3 (2.21, 147) |
| stellarator+hotion | DT | 2.21 | 100 | 500 | 129 | 7.1 | 33.6 | coil_gap 1.00 | stell_coil_gap → infeasible | 24.9 (1.99, 117) |
| stellarator+spin | DT | 2.21 | 99.9 | 500 | 129 | 7.1 | 31 | coil_gap 1.00 | stell_coil_gap → infeasible | 23.9 (1.99, 117) |
| stellarator+fuel | DT | 2.2 | 96 | 500 | 129 | 7.1 | 33.9 | coil_gap 1.00 | stell_coil_gap → infeasible | 25.1 (1.98, 117) |
| stellarator | DT | 2.19 | 92.2 | 500 | 128 | 7.1 | 34 | coil_gap 1.00 | stell_coil_gap → infeasible | 25.3 (1.98, 116) |
| inv_wildcard_bs_stellamak | DT | 1.89 | 51.2 | 479 | 108 | 7.2 | 78.8 | confinement_H 1.00 | inv_wildcard_conf_blend → infeasible | 78.8 (1.89, 108) |
| inv_wildcard_liquid_stell | DT | 1.86 | 99.7 | 500 | 109 | 8.2 | 46.9 | coil_gap 1.00 | stell_coil_gap → infeasible | 35 (1.66, 94) |
| inv_small_cu_rfp | DT | 1.63 | 99.1 | 499 | 91 | 4.6 | 33.8 | heating_floor 0.99 | inv_small_rfp_ohmic → infeasible | 27.6 (1.6, 88) |
| centrifugal | DT | 1.46 | 4.36 | 128 | 26 | 3.2 | 78.1 | insulator_voltage 1.00 | centrifugal_insulator → infeasible | 69.1 (1.39, 34) |
| maglif | DT | 1.3 | 17.4 | 40 | 4 | 2.6 | 597 | chamber_yield 1.00 | maglif_design_yield → infeasible | 597 (1.3, 4) |
| inv_endplug_cf_tandem | DT | 1.28 | 3.9 | 152 | 22 | 4.2 | 134 | insulator_voltage 1.00 | centrifugal_insulator → infeasible | 121 (1.24, 26) |
| inv_endplug_linked_mirror | DT | 1.2 | 16 | 484 | 40 | 7.2 | 147 | coil_gap 1.00 | inv_endplug_link_iss04 → infeasible | 147 (1.2, 40) |
| frc_pulsed+spin+dc | DT | 1.02 | 1.88 | 218 | 3 | 1.5 | 1.42e+03 | neutron_wall_load 1.00 | spin_polarised → infeasible | 1.42e+03 (1.02, 3) |
| frc_pulsed+spin | DT | 0.906 | 1.89 | 181 | -13 | 1.4 | – | neutron_wall_load 1.00 | spin_polarised → infeasible | – |
| frc_pulsed+dc | DT | 0.904 | 1.53 | 200 | -17 | 1.4 | – | coil_peak_field 1.00 | neutron_wall_load → infeasible | – |
| frc_pulsed | DT | 0.82 | 1.53 | 193 | -31 | 1.4 | – | neutron_wall_load 1.00 | neutron_wall_load → infeasible | – |
| iec+dc | DT | 0.708 | 4.04 | 17.1 | -4 | 3 | – | space_charge 0.94 | iec_grid_radiative → infeasible | – |
| mtf | DT | 0.685 | 1.77 | 227 | -65 | 2 | – | chamber_fluence 1.00 | mtf_liner_coupling → infeasible | – |
| inv_assist_hotion_tok | DT | 0.576 | 4.95 | 497 | -201 | 5.3 | – | vertical_stability 1.00 | inv_assist_nbi_stopping → infeasible | – |
| inv_small_cu_st | DT | 0.569 | 4.52 | 500 | -189 | 6 | – | confinement_H 1.00 | psep_over_R → infeasible | – |
| inv_aneutronic_cf_bypass | DHe3 | 0.444 | 1.06e-06 | 0.000105 | -71 | 2.9 | – | burning_balance 1.00 | end_heat_flux → infeasible | – |
| iec | DT | 0.374 | 0.077 | 397 | -3788 | 4.3 | – | rider_nonequilibrium 0.96 | rider_nonequilibrium → infeasible | – |
| dpf+dc | DT | 0.336 | 0.00124 | 0.333 | -214 | 0.35 | – | neutron_wall_load 0.03 | dpf_bank_energy → 0.324 | – |
| dpf | DT | 0.336 | 0.00134 | 0.359 | -213 | 0.32 | – | neutron_wall_load 0.04 | dpf_bank_energy → 0.324 | – |
| frc_steady+spin+dc | DT | 0.253 | 0.554 | 366 | -2107 | 11 | – | frc_tilt_s_over_E 0.40 | frc_c2_tau_E → 0.212 | – |
| inv_aneutronic_frc_twdec | DHe3 | 0.245 | 0.176 | 409 | -6289 | 4.4 | – | coil_peak_field 0.21 | inv_aneutronic_frc_beam_sustain → 0.213 | – |
| frc_steady+dc | DT | 0.238 | 0.439 | 446 | -3217 | 9.5 | – | frc_tilt_s_over_E 0.81 | frc_s_over_e → infeasible | – |
| mirror | DT | 0.233 | 0.204 | 133 | -1759 | 2.9 | – | beta 0.98 | mirror_beta → infeasible | – |
| zpinch_sfs+spin+dc | pB11 | 0.224 | 5.6e-08 | 8.79e-07 | -22 | 0.58 | – | electrode_heat_load 1.00 | bennett_relation → infeasible | – |
| zpinch_sfs | DT | 0.222 | 1.79e-06 | 2.81e-05 | -22 | 0.43 | – | radiation_collapse 1.00 | sfs_adiabatic_radius → infeasible | – |
| zpinch_sfs+spin | pB11 | 0.222 | 4.88e-08 | 7.65e-07 | -22 | 0.76 | – | electrode_heat_load 1.00 | bennett_relation → infeasible | – |
| zpinch_sfs+dc | pB11 | 0.222 | 1.64e-07 | 2.61e-06 | -23 | 0.78 | – | electrode_heat_load 1.00 | sfs_adiabatic_radius → infeasible | – |
| inv_compress_frc_vortex | DT | 0.188 | 4.85e-05 | 0.0146 | -523 | 5.4 | – | rep_rate 1.00 | mtf_rep_rate → infeasible | – |
| inv_compress_frc_zpinch | DT | 0.157 | 2.04e-05 | 0.00154 | -164 | 2 | – | driver_rep_rate 1.00 | maglif_rep_ltd → infeasible | – |
| frc_steady+spin | DT | 0.157 | 0.582 | 405 | -2528 | 13 | – | frc_tilt_s_over_E 0.49 | frc_c2_tau_E → 0.119 | – |
| frc_steady | DT | 0.146 | 0.443 | 462 | -3739 | 11 | – | frc_tilt_s_over_E 0.71 | frc_s_over_e → infeasible | – |

## Beats the tokamak baseline

- inv_assist_magfi: best Q_eng 5.09; shown design 5.06 (5.06 at 0.5 heating), speculative (inv_assist_magfi_coupling is unvalidated (S); inv_assist_shortpulse_laser is unvalidated (S); inv_assist_fi_assembly: rho=428 outside [50, 300]). Limiting: chamber_yield; least certain: inv_assist_magfi_coupling.
- tokamak+fuel+dc: best Q_eng 4.71; shown design 4.71 (4.46 at 0.5 heating), speculative (dc_divertor is unvalidated (S); ipb98y2: H=1.14 outside [0, 1.05]; ipb98y2: Ip_MA=27.2 outside [0.3, 20]). Limiting: divertor_Psep_R; least certain: synchrotron_albajar. Its parent tokamak (speculative) reaches 4.64 alone.
- tokamak+spin: best Q_eng 4.69; shown design 4.65 (4.4 at 0.5 heating), speculative (spin_polarised is unvalidated (S); ipb98y2: H=1.19 outside [0, 1.05]; ipb98y2: Ip_MA=50.5 outside [0.3, 20]). Limiting: vertical_stability; least certain: spin_polarised. Its parent tokamak (speculative) reaches 4.64 alone.
- (not counted) tokamak+hotion: best Q_eng 4.64, no more than its parent tokamak (speculative) reaches alone (4.64), so the modifier adds nothing; it is above the baseline only through the parent.
- (not counted) tokamak+fuel+mirrorwall: best Q_eng 4.57, no more than its parent tokamak (speculative) reaches alone (4.64), so the modifier adds nothing; it is above the baseline only through the parent.
- (not counted) tokamak (speculative): best Q_eng 4.64, the baseline's own machine outside its scalings' ranges (ipb98y2: H=1.2 outside [0, 1.05]; ipb98y2: Ip_MA=51 outside [0.3, 20]). The hybrids above stand on it.

## Pareto front, solid: Q_eng against overnight cost

199 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| zpinch_sfs+dc | pB11 | 0.0023 | -10 | 610 | 0.96 | electrode_heat_load |
| dpf+dc | DDcat | 0.0184 | -10 | 765 | 0.3 | neutron_wall_load |
| zpinch_sfs | DT | 0.0351 | -11 | 768 | 0.43 | electrode_heat_load |
| zpinch_sfs | DT | 0.0504 | -12 | 788 | 0.73 | electrode_heat_load |
| frc_steady+dc | DDcat | 0.122 | -30 | 827 | 0.82 | frc_tilt_s_over_E |
| frc_steady+dc | DT | 0.165 | -62 | 909 | 1 | frc_tilt_s_over_E |
| mirror | DT | 0.187 | -134 | 1227 | 1.9 | fast_ion_flr |
| mirror | DT | 0.198 | -267 | 1657 | 2.5 | fast_ion_flr |
| tokamak+fuel | DT | 0.586 | -42 | 2191 | 5.1 | tf_peak_field |
| tokamak+hotion | DT | 2.31 | 122 | 2718 | 5.4 | vertical_stability |
| tokamak+hotion | DT | 2.42 | 137 | 2792 | 5.3 | vertical_stability |
| tokamak+hotion | DT | 2.61 | 177 | 3074 | 5.5 | vertical_stability |
| tokamak | DT | 2.82 | 145 | 3720 | 4.3 | cs_flux |
| tokamak | DT | 2.87 | 153 | 3754 | 4.3 | vertical_stability |
| tokamak | DT | 2.93 | 161 | 3818 | 4.4 | vertical_stability |
| tokamak+fuel | DT | 3.04 | 196 | 4017 | 4.3 | vertical_stability |
| tokamak | DT | 3.18 | 206 | 4233 | 4.4 | vertical_stability |
| tokamak+fuel | DT | 3.38 | 297 | 5647 | 5.4 | vertical_stability |
| stellarator | DT | 3.43 | 513 | 6098 | 7.1 | coil_gap |
| tokamak | DT | 3.64 | 400 | 6566 | 5.9 | cs_flux |
| tokamak+fuel | DT | 3.93 | 548 | 7711 | 5.8 | divertor_Psep_R |
| tokamak | DT | 4.23 | 797 | 8773 | 6.2 | divertor_Psep_R |
| tokamak | DT | 4.32 | 903 | 9949 | 6.2 | vertical_stability |
| tokamak+fuel | DT | 4.34 | 949 | 10292 | 6.3 | vertical_stability |
| tokamak+fuel | DT | 4.36 | 986 | 10582 | 6.4 | neutron_wall_load |

## Pareto front, speculative: Q_eng against overnight cost

310 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| iec+dc | pB11 | 0.000185 | -8 | 587 | 0.1 | grid_heat |
| iec+dc | pB11 | 0.000695 | -8 | 588 | 0.15 | grid_heat |
| frc_pulsed+spin | pB11 | 0.0235 | -14 | 590 | 0.14 | frc_tilt_compression |
| frc_pulsed+dc | pB11 | 0.22 | -33 | 608 | 0.23 | coil_peak_field |
| frc_pulsed+spin+dc | pB11 | 0.327 | -160 | 808 | 0.88 | coil_peak_field |
| centrifugal | DT | 0.918 | -3 | 1281 | 2.2 | insulator_voltage |
| centrifugal | DT | 1.25 | 9 | 1588 | 2.6 | insulator_voltage |
| centrifugal | DT | 1.42 | 18 | 1774 | 2.9 | insulator_voltage |
| centrifugal | DT | 1.47 | 21 | 1858 | 3 | insulator_voltage |
| tandem | DT | 1.58 | 33 | 2190 | 3.5 | beta |
| inv_assist_magfi | DT | 3.06 | 80 | 2508 | 2.5 | fi_ignition |
| inv_assist_magfi | DT | 3.66 | 132 | 2761 | 2.4 | fi_ignition |
| inv_assist_magfi | DT | 3.81 | 149 | 2861 | 2.4 | fi_ignition |
| inv_assist_magfi | DT | 3.91 | 169 | 2950 | 2.4 | fi_ignition |
| inv_assist_magfi | DT | 3.95 | 175 | 2986 | 2.4 | fi_ignition |
| inv_assist_magfi | DT | 4.06 | 203 | 3153 | 2.4 | fi_ignition |
| inv_assist_magfi | DT | 4.32 | 285 | 3670 | 2.7 | fi_ignition |
| inv_assist_magfi | DT | 4.91 | 794 | 6227 | 2.5 | chamber_fluence |
| inv_assist_magfi | DT | 4.96 | 870 | 6546 | 2.6 | chamber_clearing |
| inv_assist_magfi | DT | 4.97 | 884 | 6614 | 2.6 | chamber_clearing |
| inv_assist_magfi | DT | 4.97 | 890 | 6640 | 2.6 | fi_ignition |
| inv_assist_magfi | DT | 4.98 | 895 | 6664 | 2.6 | chamber_clearing |
| inv_assist_magfi | DT | 4.98 | 898 | 6682 | 2.6 | chamber_clearing |
| inv_assist_magfi | DT | 5.06 | 887 | 7831 | 2.6 | chamber_yield |
| inv_assist_magfi | DT | 5.09 | 904 | 8144 | 2.6 | chamber_yield |

## Pareto front, solid: Q_eng against size

115 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| iec | DT | 0.000256 | -8 | 752 | 0.1 | grid_heat |
| iec | DD | 0.000399 | -8 | 748 | 0.11 | grid_heat |
| iec | DT | 0.000513 | -8 | 753 | 0.13 | grid_heat |
| iec | DT | 0.000722 | -8 | 753 | 0.15 | grid_heat |
| iec | DD | 0.000867 | -8 | 749 | 0.16 | grid_heat |
| iec | DD | 0.000987 | -8 | 749 | 0.17 | grid_heat |
| iec | DD | 0.00101 | -8 | 749 | 0.17 | grid_heat |
| zpinch_sfs+dc | DDcat | 0.0394 | -11 | 771 | 0.48 | electrode_heat_load |
| mirror | DT | 0.208 | -597 | 2419 | 0.58 | coil_peak_field |
| mirror | DT | 0.214 | -1292 | 4210 | 0.84 | coil_peak_field |
| mirror | DT | 0.216 | -2172 | 6487 | 1.5 | beta |
| mirror | DT | 0.216 | -2349 | 7026 | 1.8 | coil_peak_field |
| mirror | DT | 0.217 | -2062 | 6391 | 2.2 | beta |
| tokamak+fuel | DT | 0.364 | -162 | 2788 | 3.2 | vertical_stability |
| tokamak+fuel | DT | 0.427 | -171 | 3562 | 3.7 | tf_peak_field |
| tokamak | DT | 2.61 | 147 | 3786 | 4 | cs_flux |
| tokamak | DT | 2.8 | 152 | 3863 | 4.1 | vertical_stability |
| tokamak | DT | 2.92 | 176 | 4106 | 4.2 | vertical_stability |
| tokamak | DT | 3.14 | 204 | 4332 | 4.3 | vertical_stability |
| tokamak+fuel | DT | 3.3 | 226 | 4565 | 4.5 | vertical_stability |
| tokamak+fuel | DT | 3.57 | 356 | 6478 | 5.4 | vertical_stability |
| tokamak+fuel | DT | 4.1 | 639 | 8162 | 5.8 | vertical_stability |
| tokamak+hotion | DT | 4.29 | 865 | 9631 | 6.1 | divertor_Psep_R |
| tokamak+fuel | DT | 4.34 | 930 | 10123 | 6.3 | vertical_stability |
| tokamak+fuel | DT | 4.36 | 986 | 10582 | 6.4 | neutron_wall_load |

Files: `ranked.csv` (with each design's parameters), `small.csv`, `pareto.csv`, `families.csv`.
