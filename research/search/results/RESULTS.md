# Concept search results (run `full4`)

498,080 evaluations over 44 families and hybrids (4,000 Latin-hypercube points each, then differential evolution on three objectives), 77 s. Every point is scored on the same whole-plant ledger (`reactor/plant.py`).

**Solid** = feasible (every margin within its limit) and resting only on measured or design-study scalings inside their validity ranges. **Speculative** = feasible only with an unvalidated (S) scaling or outside a scaling's range: listed, never counted as a win.

## Families

| family | evaluated | ran | feasible | solid | commonest limiting physics |
|---|---:|---:|---:|---:|---|
| centrifugal | 11,320 | 9,430 | 3,555 | 0 | insulator_voltage 3096; end_heat_flux 2444; coil_peak_field 2064 |
| dpf | 11,320 | 11,320 | 11,320 | 0 | neutron_wall_load 11320 |
| dpf+dc | 11,320 | 11,320 | 11,320 | 1,978 | neutron_wall_load 11320 |
| frc_pulsed | 11,320 | 11,320 | 7,347 | 0 | frc_tilt_compression 5919; coil_peak_field 2225; neutron_wall_load 1742 |
| frc_pulsed+dc | 11,320 | 11,320 | 7,747 | 0 | frc_tilt_compression 6520; coil_peak_field 2143; neutron_wall_load 1408 |
| frc_pulsed+spin | 11,320 | 11,320 | 7,903 | 0 | frc_tilt_compression 7463; coil_peak_field 1425; radiation_collapse 1295 |
| frc_pulsed+spin+dc | 11,320 | 11,320 | 8,165 | 0 | frc_tilt_compression 6673; coil_peak_field 2036; radiation_collapse 1453 |
| frc_steady | 11,320 | 11,320 | 8,743 | 1,717 | frc_tilt_s_over_E 10357; neutron_wall_load 716; coil_peak_field 217 |
| frc_steady+dc | 11,320 | 11,320 | 8,964 | 1,645 | frc_tilt_s_over_E 10523; neutron_wall_load 472; coil_peak_field 292 |
| frc_steady+spin | 11,320 | 11,320 | 8,820 | 0 | frc_tilt_s_over_E 10402; neutron_wall_load 664; coil_peak_field 205 |
| frc_steady+spin+dc | 11,320 | 11,320 | 8,880 | 0 | frc_tilt_s_over_E 10311; neutron_wall_load 719; coil_peak_field 243 |
| iec | 11,320 | 11,320 | 5,834 | 1,255 | rider_nonequilibrium 5086; grid_heat 3508; space_charge 1613 |
| iec+dc | 11,320 | 11,320 | 6,045 | 0 | rider_nonequilibrium 5148; grid_heat 3199; space_charge 1623 |
| inv_aneutronic_cf_bypass | 11,320 | 11,320 | 4,754 | 0 | burning_balance 6151; end_heat_flux 2948; insulator_voltage 1135 |
| inv_aneutronic_frc_twdec | 11,320 | 11,320 | 6,290 | 0 | end_heat_flux 8512; coil_peak_field 2386; beam_orbit_in_separatrix 422 |
| inv_assist_hotion_tok | 11,320 | 11,320 | 1,074 | 0 | confinement_H 2376; beam_penetration 2099; hot_ion_balance 1798 |
| inv_assist_magfi | 11,320 | 11,320 | 3,881 | 0 | fi_ignition 4037; chamber_fluence 3388; chamber_clearing 2409 |
| inv_compress_frc_vortex | 11,320 | 11,320 | 2,154 | 0 | frc_tilt_sstar 7153; frc_lifetime 2867; rep_rate 826 |
| inv_compress_frc_zpinch | 11,320 | 11,320 | 3,803 | 0 | frc_tilt_sstar 5282; implosion_time 3413; driver_rep_rate 1761 |
| inv_endplug_cf_tandem | 11,320 | 11,240 | 4,419 | 0 | insulator_voltage 3927; end_heat_flux 3186; coil_peak_field 2943 |
| inv_endplug_linked_mirror | 11,320 | 11,062 | 3,776 | 0 | confinement_fren 3870; coil_peak_field 1963; divertor_Psep_R 1723 |
| inv_small_cu_rfp | 11,320 | 11,320 | 2,230 | 0 | cs_flux 4022; confinement_H 3945; divertor_Psep_R 2224 |
| inv_small_cu_st | 11,320 | 11,320 | 1,470 | 0 | confinement_H 5800; divertor_Psep_R 3482; tritium_breeding 1723 |
| inv_wildcard_bs_stellamak | 11,320 | 11,320 | 1,621 | 0 | confinement_H 5052; divertor_Psep_R 3372; external_transform_floor 1362 |
| inv_wildcard_liquid_stell | 11,320 | 11,320 | 2,786 | 0 | confinement_fren 4265; divertor_Psep_R 3381; coil_peak_field 1709 |
| laser_icf | 11,320 | 11,320 | 6,251 | 1,121 | laser_rep_rate 4388; target_gain 3372; chamber_fluence 1693 |
| maglif | 11,320 | 11,320 | 6,002 | 0 | driver_rep_rate 8413; chamber_fluence 2907 |
| mirror | 11,320 | 7,365 | 5,277 | 4,517 | coil_peak_field 5090; fast_ion_flr 1395; beta 880 |
| mtf | 11,320 | 11,320 | 6,403 | 0 | rep_rate 4766; target_lifetime 4137; chamber_fluence 2417 |
| stellarator | 11,320 | 11,320 | 1,741 | 9 | confinement_fren 5634; divertor_Psep_R 3563; coil_peak_field 1153 |
| stellarator+fuel | 11,320 | 11,320 | 1,598 | 4 | confinement_fren 5740; divertor_Psep_R 2505; radiation_collapse 1208 |
| stellarator+hotion | 11,320 | 11,320 | 1,375 | 4 | confinement_fren 4420; divertor_Psep_R 3829; ion_heating_balance 1825 |
| stellarator+spin | 11,320 | 11,320 | 1,739 | 0 | confinement_fren 4528; divertor_Psep_R 4515; coil_peak_field 1176 |
| tandem | 11,320 | 11,306 | 6,595 | 0 | beta 4362; neutron_wall_load 3530; coil_peak_field 3414 |
| tokamak | 11,320 | 11,162 | 1,610 | 748 | divertor_Psep_R 3295; confinement_H 2985; cs_flux 1924 |
| tokamak+fuel | 11,320 | 11,183 | 1,688 | 796 | confinement_H 4271; divertor_Psep_R 2411; cs_flux 1303 |
| tokamak+fuel+dc | 11,320 | 11,116 | 1,598 | 0 | confinement_H 4288; divertor_Psep_R 2359; cs_flux 1264 |
| tokamak+fuel+mirrorwall | 11,320 | 11,099 | 1,540 | 0 | confinement_H 4174; divertor_Psep_R 2568; vertical_stability 1416 |
| tokamak+hotion | 11,320 | 11,140 | 1,442 | 547 | divertor_Psep_R 3756; confinement_H 3035; cs_flux 1274 |
| tokamak+spin | 11,320 | 11,140 | 1,586 | 0 | divertor_Psep_R 3959; confinement_H 2771; cs_flux 1667 |
| zpinch_sfs | 11,320 | 10,446 | 7,888 | 1,741 | electrode_heat_load 9111; radiation_collapse 1335 |
| zpinch_sfs+dc | 11,320 | 10,754 | 7,748 | 1,492 | electrode_heat_load 9748; radiation_collapse 1006 |
| zpinch_sfs+spin | 11,320 | 10,443 | 7,679 | 0 | electrode_heat_load 9149; radiation_collapse 1294 |
| zpinch_sfs+spin+dc | 11,320 | 10,517 | 7,897 | 0 | electrode_heat_load 9139; radiation_collapse 1378 |

## Ranked: best feasible design per family

Tokamak baseline (best solid tokamak, counting a tokamak+fuel that chose D-T as a tokamak): Q_eng = 4.15.

| # | family | class | fuel | Q_eng | Q_sci | P_net MW | overnight M$ | COE $/MWh | size m | limiting | least certain (1σ push → Q_eng) |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | tokamak | solid | DT | 4.15 | 99 | 934 | 11855 | 215 | 7.6 | divertor_Psep_R 0.93 | psep_over_R → infeasible |
| 2 | tokamak+fuel | solid | DT | 4.15 | 99 | 934 | 11855 | 215 | 7.6 | divertor_Psep_R 0.93 | psep_over_R → infeasible |
| 3 | tokamak+hotion | solid | DT | 4.15 | 99 | 934 | 11855 | 215 | 7.6 | divertor_Psep_R 0.93 | psep_over_R → infeasible |
| 4 | stellarator | solid | DT | 1.93 | 29.2 | 255 | 4306 | 298 | 7.9 | confinement_fren 0.95 | stell_coil_gap → infeasible |
| 5 | stellarator+fuel | solid | DT | 1.93 | 29.2 | 255 | 4306 | 298 | 7.9 | confinement_fren 0.95 | stell_coil_gap → infeasible |
| 6 | stellarator+hotion | solid | DT | 1.93 | 29.2 | 255 | 4306 | 298 | 7.9 | confinement_fren 0.95 | stell_coil_gap → infeasible |
| 7 | laser_icf | solid | DT | 0.327 | 4.2 | -166 | 33209000 | – | 2.5 | laser_rep_rate 0.97 | laser_rep_dpssl → infeasible |
| 8 | mirror | solid | DT | 0.216 | 0.0669 | -2423 | 7636 | – | 2.7 | fast_ion_flr 0.84 | mirror_flr → infeasible |
| 9 | frc_steady+dc | solid | DT | 0.192 | 1.83e-10 | -7641 | 16864 | – | 2 | frc_tilt_s_over_E 0.11 | dc_open → 0.171 |
| 10 | frc_steady | solid | DT | 0.0995 | 3.49e-12 | -12504 | 21252 | – | 2.6 | frc_tilt_s_over_E 0.15 | frc_c2_tau_E → 0.0994 |
| 11 | zpinch_sfs+dc | solid | DDcat | 0.0554 | 2.54e-11 | -13 | 853 | – | 1.6 | electrode_heat_load 0.71 | bennett_relation → infeasible |
| 12 | zpinch_sfs | solid | DT | 0.052 | 4.22e-10 | -12 | 931 | – | 2.4 | electrode_heat_load 0.99 | bennett_relation → infeasible |
| 13 | dpf+dc | solid | DDcat | 0.0271 | 1.33e-06 | -11 | 865 | – | 1.8 | neutron_wall_load 0.00 | dpf_bank_energy → 0.0123 |
| 14 | iec | solid | DD | 0.001 | 1.22e-08 | -8 | 772 | – | 1 | grid_heat 0.03 | iec_gridded_rate → 0.001 |
| 15 | inv_assist_magfi | speculative | DT | 5.64 | 870 | 7889 | 62083 | 131 | 7.9 | chamber_fluence 0.98 | inv_assist_magfi_coupling → infeasible |
| 16 | inv_endplug_linked_mirror | speculative | DT | 4.7 | 1.65e+03 | 1376 | 17269 | 218 | 9.3 | divertor_Psep_R 0.93 | inv_endplug_link_iss04 → infeasible |
| 17 | inv_wildcard_liquid_stell | speculative | DT | 4.63 | 190 | 8756 | 52364 | 104 | 16 | sudo_density 0.98 | line_radiation → infeasible |
| 18 | tokamak+fuel+dc | speculative | DT | 4.46 | 92.6 | 1268 | 14678 | 198 | 7.6 | tf_peak_field 0.97 | cs_flux → infeasible |
| 19 | tokamak+fuel | speculative | DT | 4.43 | 77.8 | 2227 | 21274 | 164 | 8.5 | tf_peak_field 0.97 | synchrotron_albajar → infeasible |
| 20 | tokamak+hotion | speculative | DT | 4.37 | 95.4 | 1111 | 12288 | 188 | 7.2 | confinement_H 0.96 | synchrotron_albajar → infeasible |
| 21 | tokamak+spin | speculative | DT | 4.34 | 89.9 | 1642 | 17082 | 178 | 8.5 | divertor_Psep_R 0.87 | spin_polarised → infeasible |
| 22 | inv_wildcard_bs_stellamak | speculative | DT | 4.11 | 182 | 589 | 9162 | 266 | 6.2 | divertor_Psep_R 0.97 | inv_wildcard_conf_blend → infeasible |
| 23 | tokamak | speculative | DT | 4.07 | 85.9 | 581 | 7536 | 218 | 5.9 | greenwald 0.94 | line_radiation → infeasible |
| 24 | laser_icf | speculative | DT | 4.02 | 150 | 1423 | 11294 | 132 | 3.4 | chamber_clearing 0.99 | icf_direct_drive → infeasible |
| 25 | tandem | speculative | DT | 4.02 | 67.2 | 6195 | 38850 | 114 | 14 | neutron_wall_load 0.96 | neutron_wall_load → infeasible |
| 26 | tokamak+fuel+mirrorwall | speculative | DT | 4.02 | 95.6 | 970 | 13080 | 228 | 8 | cs_flux 0.98 | line_radiation → infeasible |
| 27 | stellarator+fuel | speculative | DT | 3.66 | 97.2 | 1023 | 11163 | 186 | 8.6 | coil_peak_field 0.85 | line_radiation → infeasible |
| 28 | stellarator+spin | speculative | DT | 3.61 | 87.6 | 775 | 8234 | 181 | 7.2 | coil_gap 0.97 | spin_polarised → infeasible |
| 29 | stellarator+hotion | speculative | DT | 3.61 | 99.8 | 1324 | 14849 | 190 | 10 | coil_peak_field 0.95 | line_radiation → infeasible |
| 30 | stellarator | speculative | DT | 3.61 | 99.8 | 1324 | 14849 | 190 | 10 | coil_peak_field 0.95 | line_radiation → infeasible |
| 31 | mtf | speculative | DT | 3.04 | 4.59 | 72 | 4077 | 899 | 2.2 | chamber_fluence 0.89 | mtf_adiabatic_compression → infeasible |
| 32 | inv_small_cu_rfp | speculative | DT | 2.23 | 175 | 353 | 6630 | 308 | 7.7 | cs_flux 0.98 | inv_small_rfp_ohmic → infeasible |
| 33 | inv_aneutronic_frc_twdec | speculative | DHe3 | 1.85 | 17.6 | 14810 | 122510 | 138 | 12 | coil_peak_field 0.38 | inv_aneutronic_frc_beam_sustain → 0.831 |
| 34 | maglif | speculative | DT | 1.8 | 43.1 | 33 | 169530 | 77767 | 5.2 | driver_rep_rate 1.00 | maglif_design_yield → infeasible |
| 35 | centrifugal | speculative | DT | 1.1 | 3.31 | 4 | 1550 | 6640 | 3 | insulator_voltage 0.98 | centrifugal_insulator → infeasible |
| 36 | iec+dc | speculative | DT | 0.927 | 0.646 | -15444 | 1382100 | – | 4.6 | rider_nonequilibrium 0.98 | rider_nonequilibrium → infeasible |
| 37 | inv_endplug_cf_tandem | speculative | DT | 0.882 | 2.5 | -7 | 2687 | – | 4 | end_heat_flux 0.98 | end_heat_flux → infeasible |
| 38 | frc_pulsed+dc | speculative | DT | 0.794 | 1.23 | -55 | 4554 | – | 1.6 | coil_peak_field 0.98 | frc_slough_tau_N → infeasible |
| 39 | frc_pulsed+spin+dc | speculative | DT | 0.721 | 1.2 | -58 | 3804 | – | 1.5 | coil_peak_field 0.93 | frc_slough_tau_N → infeasible |
| 40 | frc_pulsed | speculative | DT | 0.706 | 1.17 | -79 | 4638 | – | 1.8 | coil_peak_field 0.90 | frc_slough_tau_N → infeasible |
| 41 | frc_pulsed+spin | speculative | DT | 0.662 | 0.953 | -338 | 14494 | – | 3 | neutron_wall_load 0.82 | frc_slough_tau_N → infeasible |
| 42 | inv_assist_hotion_tok | speculative | DT | 0.64 | 5.7 | -387 | 12398 | – | 8.3 | beam_penetration 0.98 | inv_assist_nbi_stopping → infeasible |
| 43 | iec | speculative | DT | 0.632 | 0.793 | -146020 | 2311200 | – | 4.7 | rider_nonequilibrium 1.00 | rider_nonequilibrium → infeasible |
| 44 | inv_aneutronic_cf_bypass | speculative | DHe3 | 0.415 | 7.65e-08 | -62 | 1842 | – | 3 | burning_balance 1.00 | end_heat_flux → infeasible |
| 45 | inv_small_cu_st | speculative | DT | 0.41 | 3.2 | -255 | 3748 | – | 5.2 | tritium_breeding 0.97 | psep_over_R → infeasible |
| 46 | frc_steady+spin+dc | speculative | DT | 0.345 | 1.22 | -23953 | 83028 | – | 14 | frc_tilt_s_over_E 1.00 | frc_s_over_e → infeasible |
| 47 | dpf+dc | speculative | DT | 0.34 | 0.00124 | -309 | 1285 | – | 2.5 | neutron_wall_load 0.00 | dpf_bank_energy → 0.331 |
| 48 | dpf | speculative | DT | 0.34 | 0.00124 | -309 | 1125 | – | 0.69 | neutron_wall_load 0.01 | dpf_bank_energy → 0.331 |
| 49 | frc_steady+dc | speculative | DT | 0.288 | 0.786 | -25370 | 75905 | – | 15 | frc_tilt_s_over_E 0.97 | frc_s_over_e → infeasible |
| 50 | frc_steady+spin | speculative | DT | 0.254 | 1.4 | -30621 | 85014 | – | 15 | frc_tilt_s_over_E 1.00 | frc_s_over_e → infeasible |
| 51 | mirror | speculative | DT | 0.222 | 0.131 | -2126 | 7709 | – | 3 | coil_peak_field 0.91 | mirror_coil_hts → infeasible |
| 52 | zpinch_sfs+dc | speculative | DT | 0.21 | 3.89e-06 | -22 | 982 | – | 0.89 | electrode_heat_load 0.96 | sfs_adiabatic_radius → infeasible |
| 53 | zpinch_sfs | speculative | DT | 0.208 | 2.31e-06 | -21 | 1126 | – | 2 | electrode_heat_load 0.99 | sfs_adiabatic_radius → infeasible |
| 54 | zpinch_sfs+spin+dc | speculative | DT | 0.208 | 3.46e-06 | -21 | 1126 | – | 2 | electrode_heat_load 0.99 | sfs_adiabatic_radius → infeasible |
| 55 | zpinch_sfs+spin | speculative | DT | 0.208 | 3.46e-06 | -21 | 1126 | – | 2 | electrode_heat_load 0.99 | sfs_adiabatic_radius → infeasible |
| 56 | frc_steady | speculative | DT | 0.193 | 0.845 | -37505 | 86916 | – | 15 | frc_tilt_s_over_E 0.98 | frc_s_over_e → infeasible |
| 57 | inv_compress_frc_vortex | speculative | DT | 0.168 | 1.67e-05 | -568 | 19567 | – | 11 | rep_rate 0.94 | mtf_rep_rate → infeasible |
| 58 | inv_compress_frc_zpinch | speculative | DT | 0.143 | 2.58e-05 | -75 | 23081 | – | 2 | frc_tilt_sstar 0.99 | inv_compress_frc_tilt_sstar → infeasible |

## Beats the tokamak baseline

- inv_assist_magfi: Q_eng 5.64, speculative (inv_assist_magfi_coupling is unvalidated (S); inv_assist_shortpulse_laser is unvalidated (S); inv_assist_fi_assembly: eta_h=0.114 outside [0.04, 0.1]; pulsed_chamber_clearing: Y_MJ=3.58e+03 outside [0, 400]). Limiting: chamber_fluence; least certain: inv_assist_magfi_coupling.
- inv_endplug_linked_mirror: Q_eng 4.7, speculative (inv_endplug_link_pass_loss is unvalidated (S); inv_endplug_link_iss04 is unvalidated (S); inv_endplug_link_cell_beta is unvalidated (S); iss04: B_T=10.2 outside [0.5, 6]). Limiting: divertor_Psep_R; least certain: inv_endplug_link_iss04.
- inv_wildcard_liquid_stell: Q_eng 4.63, speculative (inv_wildcard_liquid_3d is unvalidated (S); inv_wildcard_flibe_surface_heat is unvalidated (S); inv_wildcard_liquid_pump is unvalidated (S); iss04: a_m=3.8 outside [0.1, 2]; iss04: B_T=6.92 outside [0.5, 6]; iss04: n19=66.1 outside [0.5, 30]). Limiting: sudo_density; least certain: line_radiation.
- tokamak+fuel+dc: Q_eng 4.46, speculative (dc_divertor is unvalidated (S); ipb98y2: Ip_MA=31.3 outside [0.3, 20]). Limiting: tf_peak_field; least certain: cs_flux.
- tokamak+hotion: Q_eng 4.37, speculative (ipb98y2: H=1.15 outside [0, 1.05]; ipb98y2: Ip_MA=24.4 outside [0.3, 20]). Limiting: confinement_H; least certain: synchrotron_albajar.
- tokamak+spin: Q_eng 4.34, speculative (spin_polarised is unvalidated (S); ipb98y2: Ip_MA=32 outside [0.3, 20]). Limiting: divertor_Psep_R; least certain: spin_polarised.

## Pareto front, solid: Q_eng against overnight cost

73 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| zpinch_sfs+dc | pB11 | 0.0023 | -10 | 610 | 0.96 | electrode_heat_load |
| dpf+dc | DDcat | 0.0139 | -10 | 765 | 0.31 | neutron_wall_load |
| dpf+dc | DDcat | 0.0248 | -11 | 766 | 0.3 | neutron_wall_load |
| dpf+dc | DDcat | 0.027 | -11 | 766 | 0.3 | neutron_wall_load |
| zpinch_sfs+dc | DT | 0.0286 | -11 | 768 | 0.43 | electrode_heat_load |
| zpinch_sfs+dc | DT | 0.0364 | -11 | 772 | 0.51 | electrode_heat_load |
| zpinch_sfs+dc | DT | 0.0438 | -12 | 784 | 0.7 | electrode_heat_load |
| zpinch_sfs+dc | DDcat | 0.0516 | -12 | 786 | 0.7 | electrode_heat_load |
| frc_steady+dc | DT | 0.0662 | -17 | 792 | 0.69 | frc_tilt_s_over_E |
| frc_steady+dc | DT | 0.101 | -27 | 810 | 0.62 | frc_tilt_s_over_E |
| frc_steady+dc | DDcat | 0.129 | -40 | 839 | 0.73 | frc_tilt_s_over_E |
| frc_steady+dc | DT | 0.139 | -39 | 872 | 1.2 | frc_tilt_s_over_E |
| frc_steady+dc | DDcat | 0.167 | -73 | 924 | 0.91 | frc_tilt_s_over_E |
| frc_steady+dc | DT | 0.173 | -105 | 1004 | 1.1 | frc_tilt_s_over_E |
| frc_steady+dc | DT | 0.179 | -139 | 1063 | 0.92 | frc_tilt_s_over_E |
| mirror | DT | 0.187 | -121 | 1123 | 0.88 | fast_ion_flr |
| mirror | DT | 0.196 | -215 | 1380 | 1 | fast_ion_flr |
| tokamak | DT | 0.21 | -120 | 2045 | 4.9 | tf_peak_field |
| tokamak | DT | 0.297 | -231 | 2560 | 5.4 | tf_peak_field |
| tokamak | DT | 1.05 | 4 | 3765 | 4.8 | vertical_stability |
| tokamak | DT | 3.2 | 202 | 4328 | 4.3 | vertical_stability |
| tokamak+fuel | DT | 3.61 | 352 | 5918 | 5.4 | greenwald |
| tokamak | DT | 3.72 | 491 | 7438 | 5.9 | vertical_stability |
| tokamak+hotion | DT | 4.02 | 656 | 8870 | 6.8 | cs_flux |
| tokamak | DT | 4.15 | 934 | 11855 | 7.6 | divertor_Psep_R |

## Pareto front, speculative: Q_eng against overnight cost

116 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| iec+dc | pB11 | 0.000185 | -8 | 587 | 0.1 | grid_heat |
| iec | pB11 | 0.000446 | -8 | 587 | 0.12 | grid_heat |
| frc_pulsed+spin+dc | pB11 | 0.00419 | -10 | 589 | 0.13 | frc_tilt_compression |
| frc_pulsed+dc | pB11 | 0.0259 | -11 | 590 | 0.19 | frc_tilt_compression |
| frc_pulsed+spin+dc | pB11 | 0.113 | -13 | 594 | 0.25 | frc_tilt_compression |
| frc_pulsed+spin+dc | pB11 | 0.214 | -29 | 606 | 0.23 | coil_peak_field |
| frc_pulsed+spin | pB11 | 0.287 | -52 | 635 | 0.48 | frc_tilt_compression |
| frc_pulsed+spin | pB11 | 0.325 | -137 | 734 | 0.96 | frc_tilt_compression |
| frc_pulsed+spin+dc | pB11 | 0.334 | -243 | 867 | 1.5 | frc_tilt_compression |
| frc_pulsed+spin+dc | DT | 0.414 | -39 | 984 | 0.54 | coil_peak_field |
| mtf | DT | 0.639 | -5 | 1173 | 0.68 | chamber_fluence |
| mtf | DT | 1.28 | 4 | 1485 | 1.2 | rep_rate |
| mtf | DT | 1.93 | 17 | 1904 | 1.4 | rep_rate |
| mtf | DT | 2.3 | 26 | 2263 | 1.5 | chamber_fluence |
| mtf | DT | 2.66 | 46 | 3052 | 1.8 | chamber_fluence |
| mtf | DT | 3.04 | 72 | 4077 | 2.2 | chamber_fluence |
| inv_assist_magfi | DT | 3.78 | 330 | 5099 | 3.6 | fi_ignition |
| inv_assist_magfi | DT | 4.41 | 433 | 7666 | 3.1 | coil_peak_field |
| inv_assist_magfi | DT | 5.15 | 1342 | 13374 | 4.5 | fi_ignition |
| inv_assist_magfi | DT | 5.46 | 3331 | 23516 | 6.1 | chamber_fluence |
| inv_assist_magfi | DT | 5.52 | 5999 | 33168 | 7.5 | chamber_fluence |
| inv_assist_magfi | DT | 5.55 | 6481 | 35041 | 7.4 | chamber_fluence |
| inv_assist_magfi | DT | 5.56 | 5303 | 36443 | 6.6 | chamber_fluence |
| inv_assist_magfi | DT | 5.57 | 7330 | 39408 | 7.6 | chamber_fluence |
| inv_assist_magfi | DT | 5.64 | 7889 | 62083 | 7.9 | chamber_fluence |

## Pareto front, solid: Q_eng against size

50 points on the front; 25 shown, spread evenly from cheapest to highest gain (all in `pareto.csv`).

| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |
|---|---|---:|---:|---:|---:|---|
| iec | DT | 0.000294 | -8 | 752 | 0.1 | grid_heat |
| iec | DT | 0.000408 | -8 | 753 | 0.12 | grid_heat |
| iec | DT | 0.000453 | -8 | 753 | 0.13 | grid_heat |
| iec | DD | 0.000619 | -8 | 748 | 0.14 | grid_heat |
| iec | DD | 0.000701 | -8 | 749 | 0.15 | grid_heat |
| iec | DD | 0.000785 | -8 | 749 | 0.16 | grid_heat |
| iec | DD | 0.000902 | -8 | 749 | 0.17 | grid_heat |
| iec | DD | 0.001 | -8 | 749 | 0.17 | grid_heat |
| iec | DD | 0.001 | -8 | 750 | 0.22 | grid_heat |
| dpf+dc | DDcat | 0.027 | -11 | 766 | 0.3 | neutron_wall_load |
| dpf+dc | DDcat | 0.027 | -11 | 766 | 0.3 | neutron_wall_load |
| zpinch_sfs+dc | DT | 0.0279 | -11 | 768 | 0.43 | electrode_heat_load |
| zpinch_sfs | DT | 0.0339 | -11 | 772 | 0.5 | electrode_heat_load |
| mirror | DT | 0.146 | -77 | 1121 | 0.61 | coil_peak_field |
| mirror | DT | 0.21 | -2278 | 6419 | 0.69 | beta |
| mirror | DT | 0.211 | -1395 | 4416 | 1 | coil_peak_field |
| mirror | DT | 0.213 | -2147 | 6442 | 1.2 | coil_peak_field |
| mirror | DT | 0.215 | -1899 | 6010 | 2.4 | fast_ion_flr |
| laser_icf | DT | 0.327 | -166 | 33209000 | 2.5 | laser_rep_rate |
| tokamak | DT | 3.2 | 202 | 4328 | 4.3 | vertical_stability |
| tokamak | DT | 3.5 | 298 | 5434 | 4.9 | vertical_stability |
| tokamak+fuel | DT | 3.65 | 538 | 7985 | 5.5 | vertical_stability |
| tokamak | DT | 3.72 | 491 | 7438 | 5.9 | vertical_stability |
| tokamak | DT | 3.93 | 659 | 8305 | 6.2 | divertor_Psep_R |
| tokamak | DT | 4.15 | 934 | 11855 | 7.6 | divertor_Psep_R |

Files: `ranked.csv` (with each design's parameters), `pareto.csv`, `families.csv`.
