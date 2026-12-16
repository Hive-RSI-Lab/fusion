# Independent review: round-3 track `hybrids`

The reviewer did not build this track. Every check below can be rerun from the repo root with the commands in
section 7. The review's own code and outputs are in `review/` and `review/results/`. No track file was edited.

## Bottom line

- **The six kills hold (A, B, C, D, E, F).** Each kill is decided by a number that survives the checks below. Where a
  model choice is asymmetric between hybrid and parent, it favours the hybrid, so the kill is conservative.
- **The G promotion is not established as stated.** The README promotes G because it passes the gate at 1588 MW, against
  2142 MW for the parent. I reproduced both numbers exactly, through the track's own code and through an independent
  script. But the whole gain comes from one modelling choice:
  - The potential ratio phi_c/T is pinned at 4.4, and the plug power does not depend on phi_c.
  - So at nominal, the parent's central cell runs over-ignited, with 172 MW of alpha heat it cannot use. That heat
    goes to the end loss and the direct converter.
  - G spends 27 MW of the same kind of surplus on its plugs.
  - At the adverse corner, channelling is an exact wash in this model, and the design still passes with eps 0.
  - A parent allowed to spend its own nominal surplus on its plugs reaches 1521 MW (3.00 / 1.00), and on the robust
    objective 4.46 / 1.51 vs G's 4.39 / 1.53.
  - Under the track's own 3 % rule, G then does not beat its parent.
  - If neither machine may run a nominal surplus, nothing passes the gate (G 4.09 / 0.75, parent 2.84 / 0.67).

  The round-4 work the track proposes (a kinetic plug and barrier model) is still the right test. But it must
  compare G with a parent whose phi_c is solved self-consistently, not with a fixed-phi_c parent. As written, the
  promotion rests on a parent that is forced to waste heat.
- One more point on G's context: in this model the parent tandem passes the gate alone at 2.14 GW. That is far above
  round 2's 1.06-1.09 for the same concept. The difference comes from new free parameters and an undocumented plug
  scaling (section 2.3). This applies to G and its parent alike.

## 1. Rerun

Command: `sh run.sh --force`. It was run on a full mirror of the track folder in the reviewer's scratch dir, with
`.envs` and `reactor/` linked, so the committed results were not overwritten. Every step ran fresh: the mirror had no
cached parts for A, B, C or G, and `--force` deleted the D, E and F parts. The run took about 75 minutes on the shared
queue. Each output was compared with the committed file, number by number (relative tolerance 1e-6):

| Step | Output | Agreement with committed results/ |
|---|---|---|
| 0 ledger identity vs reactor/plant.py | log | rel err <= 2.2e-16 (same as README) |
| 1 MCTrans++ benchmark | bench_mctrans.json | identical |
| 2 A, B (MCTrans++) | hyb_A.json, hyb_B.json | identical (all 12 A cases; B: 1159 valid states, 46,360 evaluations, best 1.71 / +2408 MWe) |
| 3 C | hyb_C.json | identical |
| 3 G | hyb_G.json | identical (all 25 cases) |
| 4 D, check_d_stellaris, check_d_sens, check_d_split | hyb_D.json etc. | identical, apart from three Spearman coefficients that differ in the 7th digit |
| 5 E | hyb_E.json | identical |
| 6 F | hyb_F.json | identical |
| 8-9 ranking, tables | ranking.json, ranking.csv, tables.md | identical |

The README's verdict table matches these outputs. Separately, review/g_balance.py reran the G search through the
track's own code and got the same G_minP and parent_minP points. review/g_recompute.py recomputed all 8 reported G
points with independent code (section 2.1).

## 2. Hybrid G: the promoted concept

### 2.1 The independent recompute (the most decisive number)

`review/g_recompute.py` is the reviewer's own code. It shares no code with the track. It rebuilds the G point model
from the equations: Bosch-Hale <sigma v>, NRL tau_ii, Pastukhov end loss, bremsstrahlung plus Trubnikov synchrotron,
the MINIMARS-scaled plug power, and the plant.py house loads and balance. Reading the parameter vectors from
`results/hyb_G.json`, it gives:

| Point | Track Qn (net MWe) / Qa (net MWe) | Reviewer | P_fus MW |
|---|---|---|---|
| G_robust | 4.392 (+2063) / 1.527 (+1005) | same | 4991 |
| parent_robust | 3.771 (+1989) / 1.835 (+1275) | same | 4981 |
| G_minP | 3.000 (+567) / 1.000 (+0) | same | 1588 |
| parent_minP | 3.002 (+784) / 1.001 (+1) | same | 2142 |
| G_1000MW | 2.503 (+322) / 0.834 (-135) | same | 1000 |
| G_r2box | 2.757 (+512) / 0.919 (-85) | same | 1500 |

It also reproduces the calibration constants: C_CAL 1.2830, n0 1.770e20 m^-3, P_trap0 206.4 MW. So the arithmetic is
right. The issue is what the model allows the parent to do.

### 2.2 Where G's gain comes from (MAJOR, changes the verdict)

In `src/hyb_g_tandem.py`, `phys()` fixes `X = MM['phi_c']/30.0` (phi_c/T = 4.4 at every T). The plug power `s` does not
depend on phi_c. In `plant()`:

```
to_end  = min(eps*Pa, Pec)
Pec_ext = Pec - to_end
Paheat  = (1-fp)*Pa - to_end
Pcc     = max(0, Ptrap + Pax + Pbr - Paheat)
Pend    = max(0, (1-fp)*Pa + Pec_ext + Pcc - Pbr)     -> direct converter at eta_dc
```

So any nominal central-cell surplus S = (1-fp)Pa - to_end - (Ptrap + Pax + Pbr) leaves as end loss, and 60 % of it
comes back through the direct converter. Nothing in the model lets a machine with a surplus run at a lower phi_c and so
need less plug power. The review computed the surplus at each point (review/results/g_recompute.json):

| Point | Nominal alpha heat MW | Ptrap+Pax+Pbr MW | Nominal surplus S MW | Channelled to plugs MW | Adverse surplus MW |
|---|---|---|---|---|---|
| G_minP | 318 | 171 | 109 | 26.8 (= all of Pec) | -259 |
| parent_minP | 428 | 241 | 172 | 0 | -310 |
| G_robust | 998 | 427 | 470 | 63.2 (= all of Pec) | -401 |
| parent_robust | 996 | 386 | 574 | 0 | -191 |

Three consequences follow.

1. **At the adverse corner, channelling does nothing.** Every point has S < 0 there. When S < 0, each MW sent to the plugs
   lowers Pec_ext by 1 MW and raises Pcc by 1 MW. Both are paid at the same wall-plug eta_h, and the 5 % wave loss comes
   on top. The README's own check agrees: with adverse eps 0 the gate is still met, at 1644 MW (`G_minP_adv_eps0`). So
   the adverse eps of 0.20 is not a real test.
2. **At nominal, G's gain is spending surplus that the parent throws away.** Both machines sit at T = 39.5-39.9 keV,
   the edge of the box, with phi_c/T fixed. The parent has 172 MW it cannot use. G channels 27 MW (eps 0.084) of a
   109 MW surplus into the plugs. That saves 27/0.5 = 54 MW of wall-plug power and costs 0.6 x 27 = 16 MW of DC output.
   This is what lifts G's nominal Q at fixed size.
3. **A parent allowed the same use of its own surplus matches G.** `review/g_throttle.py` reuses the track's
   `phys`, `plant`, ledger, search, box and constraints unchanged. Only one thing changes: at nominal, the parent's
   plug draw is cut by its own surplus, to_end = min(S0, Pec), with no wave loss. At the adverse corner it gets eps 0.
   The search is the same as the track's: 44,960 evaluations.

| Case | Qn (net MWe) | Qa (net MWe) | P_fus MW | Length m |
|---|---|---|---|---|
| G_minP (track) | 3.000 (+567) | 1.000 (+0) | 1588 | 153 |
| parent_minP (track, fixed-X parent) | 3.002 (+784) | 1.001 (+1) | 2142 | 146 |
| parent, surplus spent on own plugs | 3.001 (+543) | 1.001 (+1) | 1521 | 145 |
| G_robust (track) | 4.39 (+2063) | 1.53 (+1005) | 4991 | 218 |
| parent robust, surplus spent on own plugs | 4.46 (+2073) | 1.51 (+992) | 4994 | 217 |

   This throttle is a stand-in, not physics. A real parent cannot pass heat to its plugs without a wave. What it can do
   is run at a lower phi_c, and in MINIMARS-type physics the plug power falls steeply with plug density. Here P_plug
   scales as n_plug^2, and the surplus is 4-6 times P_ax. So a self-consistent phi_c would probably save the parent at
   least as much as the 1:1 throttle. That is reasoning, not a model, and it is exactly what the round-4 kinetic plug
   model has to settle. Until it does, the claim "G passes at 26 % lower P_fus than its parent" rests on a fixed-phi_c
   parent that wastes heat.
4. **Bracket from the other side: no surplus allowed.** `review/g_balance.py` reruns the track's search with the
   nominal surplus forced to S <= 0, i.e. the machine must burn at a temperature its losses can absorb. Then
   nothing passes the gate in either mode (minP or robust):
   - G: 4.09 (+2026) / 0.75 (-1251) at 4997 MW, T 19.7 keV;
   - parent: 2.84 (+1373) / 0.67 (-1555) at 3832 MW, T 25.3 keV.

   So the true answer lies between "both pass near 1.5-1.6 GW" and "neither passes at 5 GW". G may keep an edge over
   the parent at nominal, but the adverse corner, which decides the gate, does not separate them.

**Verdict on G:** the numbers are reproduced and the code has no arithmetic error. But the stated basis for promotion
(1588 vs 2142 MW, "the gain is size") is an artefact of the fixed phi_c/T. It is **not established**. G is a reasonable
round-4 candidate only if the round-4 brief adds this kill test:

> Compare G with the parent tandem, with phi_c solved self-consistently from the same kinetic plug model in both
> machines. Kill G if it does not pass the gate at a P_fus at least 10 % lower than that parent.

### 2.3 Other G findings (do not change the verdict on their own)

- **The parent baseline is optimistic compared with round 2, and part of the reason is undocumented.** Round 2 put the
  tandem at Q_eng 1.06-1.09 (r2/SUMMARY.md). Here the parent alone passes at 2142 MW. The causes:
  - the plug efficiency at nominal is 0.5, against round 2's 0.325. This is documented: the r2eff case gives 2837 MW
    for the parent;
  - the radius a is free up to 1.5 m (the optima sit at 0.72-0.94 m; MINIMARS and the round-2 box use 0.5 m);
  - the plug scaling multiplies by (a/0.5)^2 and by (T/30)^-0.5. The README does not mention either factor.

  The (T/30)^-0.5 factor rewards hot central cells and drives every optimum to the T = 40 keV bound. Removing it
  (review/g_balance.py, T_exp 0) gives G_minP 1724 MW vs parent 2308 MW, and robust 4.34 / 1.45 vs 3.72 / 1.68. That
  is a modest shift, shared by both machines. Bch (25 T) and beta (0.6) also sit at their bounds.
- **The eps cap of 0.39 is taken from the wrong mechanism.** Fetterman & Fisch 2010 (opened) give 1.38 MeV of the
  3.5 MeV alpha energy, 0.394, as delivered into the E x B rotation potential of a rotating mirror by stationary
  fields. G needs something different: wave energy carried from the central cell into separate end-cell plasmas,
  where no wave path is identified. For G, eps should therefore be tagged [N], not [X]. It does not bind, because G
  uses eps 0.08-0.17.
- **Checked and correct:**
  - channelled power is not counted twice (Pec includes to_end, and Pend is built consistently);
  - the wave loss is charged at eta_h;
  - DC output is taken out of the thermal stream (`P_extra_th = -edc*Pend`);
  - house loads are computed at nominal and held at the adverse corner with cryo x2 (G_minP house load 278 MW);
  - the feasibility constraints (beta_p, wall load, mirror ratio, throat radius) are applied to the nominal state.
    The adverse settings (f_ax, f_phys, eps, eta_h, eta_dc) do not change any of those quantities, so there is no
    constraint applied in one phase and not the other.
- **The README wording "Any surplus returns to central-cell ions" hides the point.** In the code, the surplus leaves
  through the end loss to the direct converter. A reader cannot tell from the README that the parent runs over-ignited.

## 3. The six kills

| Hybrid | Track verdict | Holds? | Checks |
|---|---|---|---|
| A centrifugal mirror plus channelling into the drive (MCTrans++) | killed: 1.87 (+880) / 1.07 (+82) at 3 MV | **holds** | Needs eps >= 0.8 at 3 MV for nominal 3 (3.25 / 1.09). Zhmoginov & Fisch put the upper estimate at about 0.6 (opened, confirmed). Passes only at 5 MV, above the round-2 insulator ceiling. MCTrans++ benchmark: see section 4. |
| B tandem plus rotating plugs | killed: best nominal 1.71 (+2408) | **holds** | No state reaches nominal 3. It inherits the voltage ceiling and parallel end loss of A. |
| C bubble GDT plus helical plugs | killed: 0.91 (-264) / 0.23 | **holds** | The nominal 4.42 optimum needs a classical resistive layer of width about 0.2 mm. Beklemishev 2016 (opened) uses lambda about 2e-4 m against rho_i about 2.2 mm in his own example and says kinetic effects enter when rho_i exceeds a few lambda. With the kinetic floor, even nominal falls to 0.55. The lambda <= a/10 validity check is applied only at nominal, which can only hurt C. |
| D QI hot-ion via channelling | killed: hybrid 3.96 (+695) / 1.32 (+251) vs parent 4.08 (+706) / 1.36 (+282) at 2 GW | **holds** | Rerun reproduced it exactly. With Ti/Te free for both machines, the hybrid is no better than the parent. The kill compares the two inside one model, so the ISS04 renormalisation does not decide it. |
| E long SFS plus end direct converter | killed: 2.55 (+136) / 0.88 (-22) | **holds** | The converter acts only on the end loss and adds +0.03 to +0.18 at the adverse corner. The hybrid gets M_n 1.59 nominal while the parent gets 1.2, an asymmetry that favours the hybrid, so the kill is conservative. The 3.58 / 1.08 point needs a wall load of 42.8 MW/m^2. |
| F PJMIF liner on a mirror target | killed: 0.22 / 0.10 | **holds** | The thin-shell model is optimistic (x2 to x16 against LH17 cases 2a and 2d). Even with ends closed, Q is 0.25. NOM M_n 1.59 vs ADV 1.2 makes no difference at this level. |

## 4. Benchmarks (opened and compared by the reviewer)

| Benchmark | Source opened | Published | Track | Real? |
|---|---|---|---|---|
| Ledger | reactor/plant.py | - | rel err 2.2e-16 | yes (rerun) |
| Bubble GDT (C) | Beklemishev, arXiv 1606.05454 | lambda about 2e-4 m, tau_GDT about 5e-5 s, tau_E about 0.1 s, n tau_E about 1.4e21 | ratios 0.89-1.02 | yes |
| Liner (F) | Langendorf & Hsu 2017, arXiv 1612.07368, Table II | case 2b gain 0.577; 2a 22.0; 2c (Bohm) 0.84; 2d 2.41 | 2b 0.578 (calibrated); optimistic on 2a/2d | yes. It is a one-case calibration, as the README says. The abstract's "gains of 3-30" refer to other cases. |
| MCTrans++ (A, B) | Abel et al., arXiv 2304.01496, reactor table | Ti 45 keV, Te 56 keV, P_in 20 MW, P_thermal 170 MW | Te 56.3, Ti 44.7, Mach 4.54 | Partly. The "reference" in `cf/bench.py` is the unpatched code's own output, so the eps 0 check is code against code. The temperatures do match the paper. The code's drive power (62.5 MW) is not reconciled with the paper's P_in of 20 MW anywhere in the README. Minor, because A dies at its voltage ceiling. |
| MINIMARS (G) | OSTI 6072665 | net 600 MWe, P_fus 1219 MW, recirculating fraction 0.187 (1/0.187 = 5.35), central cell 82 m, a 0.5 m, Bc 2.67 T, 26 T choke | 4.60 with MINIMARS efficiencies, 2.29 with lab efficiencies | yes. The published Q_eng of 5.35 is right. |
| Stellaris (D) | KIT 1000179851 (Fus. Eng. Des. 214, 114868, 2025) | P_fus 2700 MW, tau_E 1.46 s, <n_e> 3.17e20 | ISS04 gives 1.257 s (-14 %) | yes |

## 5. Citations checked

| Citation | Claim in README | Finding |
|---|---|---|
| Fetterman & Fisch 2010, PoP 17, 042112 | eps 0.39 cap, in-situ channelling [X] | Number confirmed: 1.38 / 3.5 MeV = 0.394 into the rotation potential. For A this is the right mechanism. For G (transport to end-cell plasmas) it is not; tag it [N]. |
| Zhmoginov & Fisch 2008/2010 | about 0.6 theoretical upper estimate | Confirmed: "up to 60 %" and "more than 60 % of energy of resonant alpha particles". |
| UCRL-75174 (1973), OSTI | 65 % two-stage DC efficiency [X] | Confirmed: "anticipated collection efficiencies are 65% for a 2-stage Venetian blind collector". The source says "anticipated", so [X] is right. |
| Barr & Moir 1983, Fusion Technol. 3 | 48 % measured on TMX [M] | Confirmed: "The net efficiency was therefore 48%". |
| MINIMARS, OSTI 6072665 | "MINIMARS conceptual design final report, LLNL (1986)" | **Mis-described.** The OSTI record is UCRL-92631 / CONF-851102-44, "MINIMARS: an attractive small tandem mirror fusion reactor", a 1985 conference paper. The numbers used are in it. |
| Stellaris, KIT 1000179851 | "A. Lion et al." | **First author is J. Lion.** The numbers match. |
| Beklemishev 2016, arXiv 1606.05454 | bubble GDT benchmark | Confirmed (section 4). |
| Langendorf & Hsu 2017, arXiv 1612.07368 | LH17 case 2b calibration | Confirmed (section 4). |

## 6. Major issues

1. G's advantage over its parent is spent nominal surplus that exists only because phi_c/T is fixed. A parent that
   spends its own surplus reaches 1521 MW against G's 1588 MW. **Changes the G verdict:** the promotion basis is not
   established.
2. With the nominal surplus forbidden (S <= 0), neither G nor the parent passes the gate up to 5 GW. **Changes the G
   verdict:** together with issue 1, this brackets the answer.
3. At the adverse corner channelling is an exact wash (S < 0 everywhere), so G's adverse Q_eng owes nothing to
   channelling. Supports issues 1 and 2.
4. The parent baseline is optimistic against round 2 (free a, plug efficiency 0.5), and the (T/30)^-0.5 and (a/0.5)^2
   plug factors are undocumented. Shared by both machines; a modest effect. Does not change a verdict.
5. The eps 0.39 cap for G is borrowed from a rotation-potential result. Does not change a verdict, because the cap
   does not bind.
6. E gives the hybrid M_n 1.59 and the parent 1.2. This favours the hybrid, so the kill is conservative. Does not change
   a verdict.

## 7. How to rerun the review

From the repo root:

```
.envs/sys/bin/python research/novel/r3/hybrids/review/g_recompute.py   # independent G point model -> review/results/g_recompute.json  (seconds)
.envs/sys/bin/python research/novel/r3/hybrids/review/g_balance.py     # track search with S<=0 and with T_exp 0 -> review/results/g_balance.json (minutes; use heavy)
.envs/sys/bin/python research/novel/r3/hybrids/review/g_throttle.py    # parent that spends its own nominal surplus -> review/results/g_throttle.json (minutes; use heavy)
```

The two search scripts import the track's `src/hyb_g_tandem.py` and `src/common.py` unchanged. They change only the
quantity named in their header.
