"""Tests for scan/run_scan.py. Run from reactor/: ../.envs/sys/bin/python -m unittest scan.test_scan
(or from reactor/scan/: ../../.envs/sys/bin/python -m unittest test_scan)."""
import os
import sys
import unittest
from dataclasses import asdict, replace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_scan as s  # noqa: E402
import plant  # noqa: E402  (run_scan puts reactor/ on the path)


class Machines(unittest.TestCase):
    def test_q_star_reproduces_arc_v3a_and_manta_current(self):
        """The scan's q* formula needs 3.36 on ARC V3A's machine to give its 12 MA (the paper quotes q* 3.23 with
        its own definition); 3.33 on MANTA's gives its 10 MA."""
        _, Ip = s.greenwald_n19(4.62, 11.4, 3.36, s.FAMILIES["PT"])
        self.assertAlmostEqual(Ip, 12.0, delta=0.1)
        _, Ip = s.greenwald_n19(4.55, 11.0, 3.33, s.FAMILIES["NT"])
        self.assertAlmostEqual(Ip, 10.0, delta=0.1)

    def test_greenwald_density(self):
        nGW, Ip = s.greenwald_n19(4.5, 11.0, 3.0, s.FAMILIES["PT"])
        a = s.FAMILIES["PT"]["eps"] * 4.5
        self.assertAlmostEqual(nGW, 10 * Ip / (np.pi * a * a))

    def test_grid_size(self):
        self.assertEqual(len(s.machines()), 15 * 7 * 3)
        n = len(s.SCALING_RUNS)
        self.assertEqual(n, 3)
        self.assertEqual(len(s.jobs()), 2 * 315 * n * 3)
        self.assertEqual(len(s.jobs(quick=True)), 2 * n * 3)

    def test_cache_key_changes_with_inputs(self):
        j = s.jobs(quick=True)
        self.assertEqual(len({s.cache_path(x) for x in j}), len(j))


class Coils(unittest.TestCase):
    def test_tf_margins_anchor_at_arc_v0(self):
        """At ARC V0's own machine the HTS current density is the anchor value, 520 A/mm^2 at 23 T."""
        m = s.tf_margins(3.3, 1.13, 1.84, 9.2, plant.CostAssumptions())
        self.assertAlmostEqual(m["B_peak"], 23.0, delta=0.3)
        self.assertAlmostEqual(m["J_wp"], s.J_ARC0 * m["B_peak"] / s.BPK_ARC0, delta=1e-6)
        self.assertLess(m["J_ratio"], s.LIM["J_ratio"])

    def test_thicker_blanket_moves_only_our_coil(self):
        """A blanket option with extra inboard build raises the inboard field on our machine; ARC V0's anchor
        stays at its own build, so the current density rises with the field and the smaller bore."""
        m0 = s.tf_margins(7.5, 2.57, 1.84, 11.0, plant.CostAssumptions())
        m1 = s.tf_margins(7.5, 2.57, 1.84, 11.0, plant.with_blanket("be20_provisional")[1])
        self.assertGreater(m1["B_peak"], m0["B_peak"])
        self.assertGreater(m1["J_ratio"], m0["J_ratio"])

    def test_nwl_arc_v0(self):
        self.assertAlmostEqual(s.nwl_arc0(), 1.97, delta=0.02)

    def test_wall_load_same_surface_as_arc_v0(self):
        """A copy of ARC V0 (525 MW) gets ARC V0's wall load and so its 9 FPY coil life."""
        nwl = float(s.wall_load(525.0, 3.3, 1.13, 1.84))
        self.assertAlmostEqual(nwl, s.nwl_arc0(), delta=0.01)
        self.assertAlmostEqual(s.COIL_LIFE_ARC0 * s.nwl_arc0() / nwl, 9.0, delta=0.05)


class Greenwald(unittest.TestCase):
    def test_line_over_volume_analytic(self):
        """(1 - rho^2)^(nu - 1): line/volume = nu sqrt(pi) Gamma(nu) / (2 Gamma(nu + 1/2)) = 1.1847 at nu 1.52."""
        from math import gamma, pi, sqrt
        nu = 1.52
        exact = nu * sqrt(pi) * gamma(nu) / (2 * gamma(nu + 0.5))
        self.assertAlmostEqual(s.line_over_volume("analytic", nu, 2.5, 1.8), exact, places=3)
        self.assertAlmostEqual(exact, 1.1847, places=3)

    def test_line_ratio_follows_peaking(self):
        for f in ("PT", "NT"):
            fam = s.FAMILIES[f]
            self.assertLess(s.line_ratio(fam, "adv"), s.line_ratio(fam, "nom"))
            self.assertLess(s.line_ratio(fam, "nom"), s.line_ratio(fam, "hot"))

    def test_gate_on_line_average(self):
        """The cap is line Greenwald 0.90 (revised gate); volume-average 0.9 is over it on the line average."""
        self.assertEqual(s.LIM["f_GW_line"], 0.90)
        d = _fake(greenwald_fraction=[0.80, 0.90, 0.85])
        for f in ("PT", "NT"):
            ok = s.plasma_base(d, s.FAMILIES[f])
            r = s.line_ratio(s.FAMILIES[f])
            self.assertEqual(list(ok), [x * r <= s.LIM["f_GW_line"] for x in (0.80, 0.90, 0.85)])
            self.assertFalse(ok[1])


class Variants(unittest.TestCase):
    def test_peaking_shift_on_temperature_and_both_densities(self):
        for job in s.jobs(quick=True):
            key, _, family, variant, _, _ = job
            fam = s.FAMILIES[key["family"]]
            dnu = s.VARIANTS[key["variant"]]["dnu"]
            self.assertAlmostEqual(family["nu_ne"], fam["nu_ne"] + dnu)
            self.assertAlmostEqual(family["nu_ni"], fam["nu_ni"] + dnu)
            self.assertAlmostEqual(variant["nu_T"], s.NU_T + dnu)


def _fake(**kw):
    """A three-point POPCON output; every point is inside the plasma limits unless kw changes it."""
    d = dict(greenwald_fraction=[0.5] * 3, normalized_beta=[1.5] * 3, P_fusion=[500.0] * 3,
             P_in=[130.0] * 3, P_alpha=[100.0] * 3, P_ohmic=[1.0] * 3, P_auxiliary_absorbed=[29.0] * 3,
             ratio_of_P_SOL_to_P_LH=[1.5] * 3, average_electron_density=[15.0] * 3,
             plasma_current=[12e6] * 3, bootstrap_fraction=[0.5] * 3, max_flattop_duration=[1e4] * 3,
             power_crossing_separatrix=[60.0] * 3)
    d.update(kw)
    return {k: np.array(v, dtype=float) for k, v in d.items()}


class PlasmaSide(unittest.TestCase):
    def test_over_ignited_points_are_dropped(self):
        """cfspopcon clips P_aux at 0; a point whose alpha + ohmic exceed the loss power is not an operating point."""
        d = _fake(P_in=[130.0, 90.0, 100.8], P_auxiliary_absorbed=[29.0, 0.0, 0.0])
        ok = s.plasma_base(d, s.FAMILIES["NT"])
        self.assertEqual(list(ok), [True, False, True])

    def test_radiative_collapse_is_dropped(self):
        """No power across the separatrix (all heating radiated) is not an operating point, L-H or not."""
        d = _fake(power_crossing_separatrix=[60.0, 0.0, 1.0])
        self.assertEqual(list(s.plasma_base(d, s.FAMILIES["NT"])), [True, False, True])

    def test_limits(self):
        d = _fake(greenwald_fraction=[0.5, 0.95, 0.5], normalized_beta=[1.5, 1.5, 2.5])
        self.assertEqual(list(s.plasma_base(d, s.FAMILIES["PT"])), [True, False, True])
        self.assertEqual(list(s.plasma_base(d, s.FAMILIES["NT"])), [True, False, False])

    def test_lh_only_for_pt(self):
        d = _fake(ratio_of_P_SOL_to_P_LH=[0.8] * 3)
        self.assertFalse(s.plasma_base(d, s.FAMILIES["PT"]).any())
        self.assertTrue(s.plasma_base(d, s.FAMILIES["NT"]).all())

    def test_pulsed_heating_floor_and_flattop(self):
        d = _fake(P_auxiliary_absorbed=[29.0, 5.0, 29.0], max_flattop_duration=[1e4, 1e4, 100.0])
        ok, P_heat, _, t_flat = s.plasma_side(d, s.FAMILIES["PT"], "pulsed", 4.5)
        self.assertEqual(list(ok), [True, False, False])
        self.assertEqual(t_flat[0], s.PULSE["t_flat_cap"])
        self.assertEqual(P_heat[0], 29.0)

    def test_steady_state_needs_current_drive_power(self):
        """P_CD = n20 R0 I_CD / gamma; the sources (aux + ohmic replaced) must cover it."""
        d = _fake(bootstrap_fraction=[0.5, 0.9, 0.5], P_auxiliary_absorbed=[29.0, 29.0, 200.0])
        ok, P_heat, P_CD, _ = s.plasma_side(d, s.FAMILIES["PT"], "steady", 4.5)
        self.assertAlmostEqual(P_CD[0], 1.5 * 4.5 * 6e6 / s.GAMMA_CD / 1e6)   # 135 MW
        self.assertEqual(list(ok), [False, True, True])
        self.assertEqual(P_heat[0], 30.0)

    def test_steady_heating_mix(self):
        d = _fake()
        geo = (4.5, 1.149, 1.75, 11.0)
        P_heat, P_CD = np.array([100.0] * 3), np.array([40.0] * 3)
        op = s.make_op(0, d, geo, "steady", P_heat, P_CD, None)
        self.assertAlmostEqual(op.heating["ECRH"], 0.4)
        self.assertAlmostEqual(sum(op.heating.values()), 1.0)
        self.assertIsNone(op.t_flat)

    def test_pulsed_op_ramps(self):
        d = _fake()
        op = s.make_op(0, d, (4.5, 1.149, 1.75, 11.0), "pulsed", np.array([29.0] * 3), np.zeros(3),
                       np.array([3600.0] * 3))
        self.assertAlmostEqual(op.t_ramp_up, 12.0 / s.PULSE["ramp_MA_s"])
        self.assertEqual(op.t_dwell, s.PULSE["t_dwell"])


class Gate(unittest.TestCase):
    def test_gate(self):
        base = dict(machine_ok=True, key=dict(P_inst=50), nom=dict(Q_eng=3.2), adv=dict(Q_eng=1.1, P_heat=40.0))
        self.assertTrue(s.gate(base))
        self.assertFalse(s.gate(dict(base, nom=dict(Q_eng=2.9))))
        self.assertFalse(s.gate(dict(base, adv=dict(Q_eng=1.0, P_heat=40.0))))
        self.assertFalse(s.gate(dict(base, adv=dict(Q_eng=1.1, P_heat=60.0))))   # adverse heating over installed
        self.assertFalse(s.gate(dict(base, adv=None)))
        self.assertFalse(s.gate(dict(base, machine_ok=False)))

    def test_passes_matches_gate(self):
        """The selection rule (passes) and the recorded gate agree on the same inputs."""
        op = plant.OperatingPoint(P_fus=500, P_heat=40.0, R0=4.5, a=1.15, kappa=1.75, B0=11.0)
        for q_nom, q_adv, ph, mok in [(3.2, 1.1, 40.0, True), (2.9, 1.1, 40.0, True), (3.2, 0.9, 40.0, True),
                                      (3.2, 1.1, 60.0, True), (3.2, 1.1, 40.0, False)]:
            same = (replace(op, P_heat=ph), dict(Q_eng=9.9), dict(Q_eng=q_adv))
            des = dict(machine_ok=mok, key=dict(P_inst=50), nom=dict(Q_eng=q_nom), adv=dict(Q_eng=q_adv, P_heat=ph))
            self.assertEqual(s.passes(mok, dict(Q_eng=q_nom), same, 50), s.gate(des))
        self.assertFalse(s.passes(True, dict(Q_eng=3.2), None, 50))

    def test_gate_retuned(self):
        """Second reading: the adverse plasma at its best n, T inside the installed heating."""
        base = dict(machine_ok=True, key=dict(P_inst=50), nom=dict(Q_eng=3.2), adv=None,
                    adv_retuned=dict(Q_eng=1.1, P_heat=45.0))
        self.assertTrue(s.gate_retuned(base))
        self.assertFalse(s.gate(base))                                            # strict reading needs adv
        self.assertFalse(s.gate_retuned(dict(base, nom=dict(Q_eng=2.9))))
        self.assertFalse(s.gate_retuned(dict(base, adv_retuned=dict(Q_eng=1.0, P_heat=45.0))))
        self.assertFalse(s.gate_retuned(dict(base, adv_retuned=dict(Q_eng=1.1, P_heat=55.0))))
        self.assertFalse(s.gate_retuned(dict(base, adv_retuned=None)))
        self.assertFalse(s.gate_retuned(dict(base, machine_ok=False)))
        # rt = (i, adverse ledger (loads scale), op, held): the held value decides
        self.assertTrue(s.passes_retuned(True, dict(Q_eng=3.2), (0, dict(Q_eng=0.9), None, dict(Q_eng=1.1))))
        self.assertFalse(s.passes_retuned(True, dict(Q_eng=3.2), (0, dict(Q_eng=1.1), None, dict(Q_eng=1.0))))
        self.assertFalse(s.passes_retuned(True, dict(Q_eng=3.2), None))
        self.assertFalse(s.passes_retuned(False, dict(Q_eng=3.2), (0, dict(Q_eng=1.1), None, dict(Q_eng=1.1))))

    def test_headline_falls_back(self):
        """Gate passes first, then the design closest to the gate (highest worse-scaling gate margin, the lower of
        nominal Q_eng / 3 and adverse re-tuned Q_eng), then the cheapest design within limits."""
        k = dict(family="PT", R0=4.5, B0=11.0, q_star=3.0, mode="pulsed", P_inst=50)

        def mk(sc, pk, rt, R0=4.5, qn=2.0, qa=0.5):
            return dict(key=dict(k, scaling=sc, R0=R0), gate=False, gate_retuned=rt, per_kWe=pk, machine_ok=True,
                        nom=dict(Q_eng=qn), adv_retuned=dict(Q_eng=qa))
        cheap = [mk("IPB98", 8000.0, False), mk("ITPA26", 8100.0, False)]
        close = [mk("IPB98", 9000.0, False, 5.0, 3.1, 0.97), mk("ITPA26", 9100.0, False, 5.0, 3.1, 0.92),
                 mk("IPB98", 8500.0, False, 4.8, 3.2, 1.05), mk("ITPA26", 8600.0, False, 4.8, 3.2, 0.90)]
        ok = [mk("IPB98", 9500.0, True, 5.5, 3.3, 1.1), mk("ITPA26", 9600.0, True, 5.5, 3.3, 1.05)]
        dp = [mk("ITPA26dp", 7000.0, True, 4.5, 3.5, 1.2)]                 # sensitivity only: never the headline
        h, why = s.headline([dict(d, machine_ok=False) for d in cheap] + dp)
        self.assertIsNone(h)                                               # nothing within limits
        h, why = s.headline(cheap + dp)
        self.assertEqual(h["IPB98"]["per_kWe"], 8000.0)                    # below nominal 3: still ranked by margin
        self.assertIn("closest", why)
        h, why = s.headline(cheap + close + dp)
        self.assertEqual(h["IPB98"]["key"]["R0"], 5.0)                     # worse scaling 0.92 beats 0.90
        self.assertIn("closest", why)
        short = [mk("IPB98", 9900.0, False, 5.2, 2.85, 1.2), mk("ITPA26", 9900.0, False, 5.2, 2.9, 1.1)]
        h, why = s.headline(cheap + close + short + dp)
        self.assertEqual(h["IPB98"]["key"]["R0"], 5.2)                     # nominal 2.85 / 3 = 0.95 beats 0.92
        self.assertAlmostEqual(s.gate_margin(2.85, 1.2), 0.95)
        self.assertEqual(s.gate_margin(3.5, None), 0.0)
        h, why = s.headline(cheap + close + ok + dp)
        self.assertEqual(h["IPB98"]["key"]["R0"], 5.5)
        self.assertIn("passes the gate", why)
        self.assertEqual(s.both_scalings(dp), [])

    def test_one_per_key_prefers_passing(self):
        k = dict(family="PT", R0=4.5, B0=11.0, q_star=3.0, mode="pulsed", P_inst=50, scaling="IPB98")
        a, b = dict(key=k, gate_retuned=True, per_kWe=9000.0), dict(key=k, gate_retuned=False, per_kWe=8000.0)
        self.assertIs(list(s.one_per_key([b, a]).values())[0], a)
        self.assertIs(list(s.one_per_key([a, b], prefer_gate=False).values())[0], b)

    def test_adverse_engineering_side_matches_plant(self):
        """The scan's adverse assumptions are plant.r2_corner's: 40 % wall-plug, cryo x2."""
        asm = plant.Assumptions()
        a = s.adverse_asm(asm, 12.0)
        self.assertEqual(a.eta_heat, 0.40)
        self.assertEqual(a.P_cryo_override, 24.0)

    def test_scan_defaults(self):
        """The revised gate's defaults: heating wall-plug 0.5 (adverse corner 0.40), dwell 300 s, thermal 0.40,
        the 2026 fit as published (H 1.0 PT nominal, 0.85 adverse) and IPB98 with the family H98."""
        asm = s.scan_asm("full")
        self.assertEqual(asm.eta_heat, 0.5)
        self.assertEqual(asm.eta_th, 0.40)
        self.assertEqual(s.adverse_asm(asm, 1.0).eta_heat, 0.40)
        self.assertEqual(s.PULSE["t_dwell"], 300.0)
        self.assertEqual(s.GATE_SCALINGS, ("IPB98", "ITPA26"))
        self.assertAlmostEqual(s.variant_H(s.FAMILIES["PT"], "ITPA26", "nom"), 1.0)
        self.assertAlmostEqual(s.variant_H(s.FAMILIES["PT"], "ITPA26", "adv"), 0.85)
        self.assertAlmostEqual(s.variant_H(s.FAMILIES["PT"], "IPB98", "nom"), s.FAMILIES["PT"]["H"])
        self.assertAlmostEqual(s.variant_H(s.FAMILIES["PT"], "ITPA26dp", "nom"), s.FAMILIES["PT"]["H"])

    def test_blanket_setting(self):
        """BLANKET puts the option's multiplications in the ledger and its build in the cost assumptions; a
        SCAN_ASM M_n still overrides (the sensitivity row); the default is the screening M 1.2."""
        self.assertEqual(s.BLANKET, "assumed")
        self.assertEqual(s.scan_asm().M_n, 1.2)
        self.assertEqual(s.scan_ca(), plant.CostAssumptions())
        old = s.BLANKET
        try:
            s.BLANKET = "design"
            self.assertAlmostEqual(s.scan_asm().M_n, 1.19)
            self.assertAlmostEqual(s.scan_asm().M_low, 0.011)
            self.assertEqual(s.scan_ca().t_be, 0.03)
            s.BLANKET = "be20_provisional"
            self.assertAlmostEqual(s.scan_ca().d_in, plant.CostAssumptions().d_in + 0.17)
            sa = s.SCAN_ASM
            s.SCAN_ASM = dict(sa, M_n=1.1)
            self.assertEqual(s.scan_asm().M_n, 1.1)
            s.SCAN_ASM = sa
        finally:
            s.BLANKET = old

    def test_held_loads_match_rescaled_ledger(self):
        """held(): pumps, cooling/site and fuel-cycle loads at the nominal point's size equal power_ledger with
        f_pump, f_site and p_fuel_cycle rescaled so those loads come out at design size; HELD off is the ledger."""
        op = plant.OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                                  t_flat=1800, t_dwell=300, t_ramp_up=60, t_ramp_down=60)
        aop = replace(op, P_fus=380, P_heat=45.0)
        asm = s.scan_asm("full")
        led = plant.power_ledger(op, asm)
        asm2 = s.adverse_asm(asm, 12.0)
        led2 = plant.power_ledger(aop, asm2)
        A = s.adv_arrays([led2], [aop], asm2)
        q, pn = s.held(A, asm2, led["P_th_burn"], op.P_fus)
        r_th, r_f = led["P_th_burn"] / led2["P_th_burn"], op.P_fus / aop.P_fus
        asm3 = replace(asm2, f_pump=asm2.f_pump * r_th, f_site=asm2.f_site * r_th,
                       p_fuel_cycle=asm2.p_fuel_cycle * r_f)
        ref = plant.power_ledger(aop, asm3)
        self.assertAlmostEqual(float(q[0]), ref["Q_eng"], places=9)
        self.assertAlmostEqual(float(pn[0]), ref["P_net"], places=6)
        self.assertLess(float(q[0]), led2["Q_eng"])                         # held loads cost the adverse point
        old = s.HELD
        try:
            s.HELD = False
            q, pn = s.held(A, asm2, led["P_th_burn"], op.P_fus)
        finally:
            s.HELD = old
        self.assertAlmostEqual(float(q[0]), led2["Q_eng"], places=9)

    def test_held_loads_larger_adverse_keeps_own_size(self):
        """held(): a re-tuned adverse point larger than the design keeps its own (larger) loads, not the design's:
        the loads sit at the larger of the two sizes. Fully larger it equals the plain adverse ledger; with more
        fusion but less heat to the cycle only the fuel-cycle load stays at its own size."""
        op = plant.OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                                  t_flat=1800, t_dwell=300, t_ramp_up=60, t_ramp_down=60)
        asm = s.scan_asm("full")
        led = plant.power_ledger(op, asm)
        asm2 = s.adverse_asm(asm, 12.0)
        aop = replace(op, P_fus=700, P_heat=45.0)
        led2 = plant.power_ledger(aop, asm2)
        self.assertGreater(led2["P_th_burn"], led["P_th_burn"])
        A = s.adv_arrays([led2], [aop], asm2)
        q, pn = s.held(A, asm2, led["P_th_burn"], op.P_fus)
        self.assertAlmostEqual(float(q[0]), led2["Q_eng"], places=9)
        self.assertAlmostEqual(float(pn[0]), led2["P_net"], places=6)
        # mixed: fusion above design, heat to the cycle below it -> pumps/site held up, fuel cycle at own size
        P_th_big = led2["P_th_burn"] * 1.2
        q, pn = s.held(A, asm2, P_th_big, op.P_fus)
        r_th = P_th_big / led2["P_th_burn"]
        ref = plant.power_ledger(aop, replace(asm2, f_pump=asm2.f_pump * r_th, f_site=asm2.f_site * r_th))
        self.assertAlmostEqual(float(q[0]), ref["Q_eng"], places=9)
        self.assertAlmostEqual(float(pn[0]), ref["P_net"], places=6)

    def test_headline_without_site_loads(self):
        op = plant.OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                                  t_flat=1800, t_dwell=300, t_ramp_up=60, t_ramp_down=60)
        aop = replace(op, P_fus=400, P_heat=38.6)
        d = dict(op=asdict(op), adv=dict(op=asdict(aop)), adv_retuned=None)
        q_nom, q_adv, q_rt = s.headline_no_site(d)
        self.assertIsNone(q_rt)
        asm = s.scan_asm("no_site")
        self.assertEqual(asm.f_site, 0.0)
        self.assertAlmostEqual(q_nom, plant.power_ledger(op, asm)["Q_eng"], places=9)
        self.assertGreater(q_nom, plant.power_ledger(op, s.scan_asm("full"))["Q_eng"])
        self.assertLess(q_adv, q_nom)

if __name__ == "__main__":
    unittest.main()
