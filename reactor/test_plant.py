"""Tests for plant.py. Run: projects/fusion/.envs/sys/bin/python -m unittest test_plant (from reactor/)."""
import math
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plant import (Assumptions, CostAssumptions, OperatingPoint, Plant, cost, evaluate, power_ledger,
                   validate, astra_cases, r2_corner, report, tf_coil, F_NEUTRON, main, BLANKETS, with_blanket,
                   blanket_summary, be_mass)

ARC = dict(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2)


class Ledger(unittest.TestCase):
    def test_energy_closes(self):
        """Gross minus every itemised load equals net, and the breakdown sums to recirc."""
        for op in (OperatingPoint(**ARC), OperatingPoint(**ARC, t_flat=900, t_dwell=60, t_ramp_up=20, t_ramp_down=20)):
            for mode in ("storage", "grid"):
                r = power_ledger(op, Assumptions(dwell_mode=mode))
                self.assertAlmostEqual(sum(r["breakdown"].values()), r["P_recirc"], places=9)
                self.assertAlmostEqual(r["P_gross"] - r["P_recirc"], r["P_net"], places=9)
                self.assertAlmostEqual(r["E_gross"] / r["E_recirc"], r["Q_eng"], places=12)

    def test_thermal_by_hand(self):
        """Steady state thermal power: M_n P_n + P_alpha + P_heat + recovered pump heat."""
        asm = Assumptions(M_n=1.3, f_pump=0.02, f_pump_heat=0.5)
        r = power_ledger(OperatingPoint(**ARC), asm)
        P_th = 1.3 * F_NEUTRON * 525 + (1 - F_NEUTRON) * 525 + 38.6
        self.assertAlmostEqual(r["P_th_burn"], P_th)
        self.assertAlmostEqual(r["P_th_avg"], P_th * 1.01)
        self.assertAlmostEqual(r["P_gross"], asm.eta_th * P_th * 1.01)

    def test_thermal_default_path(self):
        """Same check on the default assumptions, pump heat included at its default share."""
        asm = Assumptions()
        r = power_ledger(OperatingPoint(**ARC), asm)
        P_th = asm.M_n * F_NEUTRON * 525 + (1 - F_NEUTRON) * 525 + 38.6
        self.assertAlmostEqual(r["P_th_burn"], P_th)
        self.assertAlmostEqual(r["P_th_avg"], P_th * (1 + asm.f_pump * asm.f_pump_heat))

    def test_storage_by_hand(self):
        """Turbine at constant P all cycle; the store gives back P*t_dwell and takes in P*t_dwell/eta."""
        op = OperatingPoint(**ARC, t_flat=900, t_dwell=120)
        asm = Assumptions(dwell_mode="storage", eta_store=0.8)
        r = power_ledger(op, asm)
        tc = r["t_cycle"]
        P = r["E_th"] / (tc - 120 + 120 / 0.8)
        self.assertAlmostEqual(r["E_gross"], asm.eta_th * P * tc)

    def test_long_pulse_tends_to_steady_state(self):
        steady = power_ledger(OperatingPoint(**ARC))
        pulsed = power_ledger(OperatingPoint(**ARC, t_flat=1e9, t_dwell=60), Assumptions(dwell_mode="grid"))
        self.assertAlmostEqual(pulsed["P_net"], steady["P_net"], places=3)
        self.assertAlmostEqual(pulsed["Q_eng"], steady["Q_eng"], places=4)

    def test_dwell_costs_power(self):
        nets = [power_ledger(OperatingPoint(**ARC, t_flat=900, t_dwell=d))["P_net"] for d in (0, 60, 300, 900)]
        self.assertTrue(all(a > b for a, b in zip(nets, nets[1:])), nets)

    def test_storage_beats_grid_only_by_losses(self):
        """With a lossless store both modes make the same gross energy; losses lower it."""
        op = OperatingPoint(**ARC, t_flat=900, t_dwell=120)
        g = power_ledger(op, Assumptions(dwell_mode="grid"))
        s = power_ledger(op, Assumptions(dwell_mode="storage", eta_store=1.0))
        self.assertAlmostEqual(g["E_gross"], s["E_gross"], places=6)
        lossy = power_ledger(op, Assumptions(dwell_mode="storage", eta_store=0.9))
        self.assertLess(lossy["E_gross"], s["E_gross"])
        self.assertLess(g["P_dwell_net"], 0)          # grid mode imports during the dwell
        self.assertGreater(s["P_dwell_net"], 0)       # the store keeps exporting

    def test_cs_recharge_only_when_pulsed(self):
        self.assertEqual(power_ledger(OperatingPoint(**ARC))["breakdown"]["CS/PF recharge"], 0)
        r = power_ledger(OperatingPoint(**ARC, t_flat=900, t_dwell=60, E_CS_GJ=2.0), Assumptions(eta_ps=0.8))
        self.assertAlmostEqual(r["breakdown"]["CS/PF recharge"], 2000 / 0.8 / 960)

    def test_cryo_carnot(self):
        asm = Assumptions(T_cold=20, f_carnot=0.25)
        r = power_ledger(OperatingPoint(**ARC), asm)
        self.assertAlmostEqual(r["cryo_W_per_W"], 14 / 0.25)
        ww_shield = (300 - 80) / 80 / asm.f_carnot_shield
        self.assertAlmostEqual(r["P_cryo"], r["Q_cold_kW"] * 1e-3 * 56 + r["Q_shield_kW"] * 1e-3 * ww_shield)

    def test_cryo_matches_arc_table4(self):
        """ARC V0 magnet cooling: LN2 1.5 MW + LH2 loops ~1.4 MW, 2.9 MWe (Table 4), within 15 % (model +12 %)."""
        r = power_ledger(OperatingPoint(**ARC), Assumptions(M_n=1.344))
        self.assertLess(abs(r["P_cryo"] / 2.9 - 1), 0.15, r["P_cryo"])

    def test_heating_mix(self):
        op = OperatingPoint(**dict(ARC, heating={"LHCD": 25, "ICRF": 13.6}))
        asm = Assumptions(eta_wp={"LHCD": 25 / 69.6, "ICRF": 13.6 / 19})
        self.assertAlmostEqual(power_ledger(op, asm)["breakdown"]["heating and current drive"], 69.6 + 19)

    def test_adverse_below_nominal(self):
        op = OperatingPoint(**ARC, t_flat=900, t_dwell=60)
        nom, adv = r2_corner(op, P_heat_adverse=60)
        self.assertLess(adv["Q_eng"], nom["Q_eng"])
        self.assertLess(adv["P_net"], nom["P_net"])

    def test_more_heating_lowers_q_eng(self):
        q = [power_ledger(OperatingPoint(**dict(ARC, P_heat=p)))["Q_eng"] for p in (20, 40, 80)]
        self.assertTrue(q[0] > q[1] > q[2])


class Cost(unittest.TestCase):
    def test_coe_finite_and_scales(self):
        r = evaluate(OperatingPoint(**ARC))
        self.assertTrue(0 < r["COE"] < 5000)
        self.assertAlmostEqual(r["cost"]["overnight"], sum(r["cost"]["accounts"].values()), places=6)
        coes = [r["cost"]["COE_nth"][lr] for lr in sorted(r["cost"]["COE_nth"])]
        self.assertTrue(all(c < r["COE"] for c in coes))
        self.assertTrue(all(a > b for a, b in zip(coes, coes[1:])), coes)   # faster learning, cheaper

    def test_negative_net_has_no_coe(self):
        r = evaluate(OperatingPoint(**dict(ARC, P_heat=150)), Assumptions(eta_heat=0.3))
        self.assertLess(r["P_net"], 0)
        self.assertTrue(math.isinf(r["COE"]))

    def test_bigger_field_costs_more(self):
        a = evaluate(OperatingPoint(**ARC))["cost"]["accounts"]["22.01.03 TF coils"]
        b = evaluate(OperatingPoint(**dict(ARC, B0=12)))["cost"]["accounts"]["22.01.03 TF coils"]
        self.assertGreater(b, a)


    def test_fabricated_basis_costs_more(self):
        op = OperatingPoint(**ARC)
        led = power_ledger(op)
        lean, fab = cost(op, led), cost(op, led, CostAssumptions(basis="fabricated"))
        self.assertGreater(fab["overnight"], lean["overnight"])
        with self.assertRaises(ValueError):
            cost(op, led, CostAssumptions(basis="cheap"))

    def test_structure_fit_and_price(self):
        """Fit check, not a validation: k_virial is fitted so ARC V0 gets Table 11's 4350 t of TF structure.
        The price is a separate check: 4350 t at 1.06 M$/t is ARC's $4.6 B (2014$), within 5 %."""
        op = OperatingPoint(**ARC)
        fab = cost(op, power_ledger(op), CostAssumptions(basis="fabricated"))
        self.assertAlmostEqual(fab["tf"]["M_struct_t"], 4350, delta=50)
        struct_M = fab["accounts"]["22.01.03 TF coils"] - fab["tf"]["tape_M"]
        self.assertLess(abs(struct_M / (4600 * 313.689 / 236.736) - 1), 0.05, struct_M)

    def test_power_supplies_rule(self):
        """PyFECONs CAS220107 for 525 MW: 269.6 kIUA x 1.55224 EUR/kIUA = 418.5 M EUR per 500 MW, at
        1.087 USD/EUR (Oct 2024) and 0.5 learning = 238.8 M$; plus $1/W of the 2 MW coil supply."""
        r = evaluate(OperatingPoint(**ARC))
        self.assertAlmostEqual(r["cost"]["accounts"]["22.01.07 power supplies"], 238.8 + 2.0, delta=0.5)

    def test_interest_during_construction(self):
        """Even spend over 6 years at 7 %: IDC = ((1.07^6 - 1)/(0.07*6) - 1) = 0.1922 of overnight."""
        c = evaluate(OperatingPoint(**ARC))["cost"]
        self.assertAlmostEqual(c["idc"] / c["overnight"], 0.1922, places=4)

    def test_indirect_accounts_by_hand(self):
        """PyFECONs CAS30 = 0.10 * 6 yr * sqrt(150 P_net); CAS40 = 0.12 CAS20;
        CAS50 = 1.1 * (309 + 0.1 * CAS23-27 + 34 P_net / 150)."""
        r = evaluate(OperatingPoint(**ARC))
        a, p = r["cost"]["accounts"], r["P_net"]
        cas20 = sum(v for k, v in a.items() if k[:2] in ("21", "22", "23", "24", "25", "26", "27", "29"))
        self.assertAlmostEqual(a["30 indirect services"], 0.6 * math.sqrt(150 * p))
        self.assertAlmostEqual(a["40 owner's costs"], 0.12 * cas20)
        c23 = sum(v for k, v in a.items() if k[:2] in ("23", "24", "25", "26", "27"))
        self.assertAlmostEqual(a["50 supplementary"], 1.1 * (309 + 0.1 * c23 + 34 * p / 150))
        # no complex numbers or negative accounts when the plant makes no net power
        neg = evaluate(OperatingPoint(**dict(ARC, P_heat=150)), Assumptions(eta_heat=0.3))
        self.assertEqual(neg["cost"]["accounts"]["30 indirect services"], 0.0)

    def test_divertor_against_arc(self):
        """ARC s.6.3: 2 cm of W over 20 % of the first wall is ~$500k of tungsten at $29/kg (Table 10),
        i.e. ~17 t. PyFECONs' volume rule gives 9.4 m^3, ~181 t, kept as a sensitivity."""
        op = OperatingPoint(**ARC)
        led = power_ledger(op)
        self.assertLess(abs(cost(op, led)["masses_t"]["divertor"] / (500e3 / 29 / 1e3) - 1), 0.10)
        hi = cost(op, led, CostAssumptions(divertor="pyfecons"))["masses_t"]["divertor"]
        self.assertAlmostEqual(hi, 0.2 * 8 * math.pi * 3.3 * 1.13 * 0.5 * 19.3, places=6)

    def test_replacement_by_hand(self):
        """Vessel + divertor replaced every full-power year: cost x capacity factor per calendar year."""
        c = evaluate(OperatingPoint(**ARC))["cost"]
        a = c["accounts"]
        self.assertAlmostEqual(c["annual"]["replacement"],
                               (a["22.01.01 vacuum vessel and first wall"] + a["22.01.08 divertor"]) * 0.80)


class TFCoil(unittest.TestCase):
    def test_arc_stored_energy_and_peak_field(self):
        """ARC V0: ~18 GJ stored (s.4) and 23 T on the inboard winding at 9.2 T on axis; energy within
        15 % (model +13 %)."""
        t = tf_coil(3.3, 1.13, 1.84, 9.2, CostAssumptions().d_in, CostAssumptions().d_out)
        self.assertLess(abs(t["W_TF_GJ"] / 18 - 1), 0.15, t["W_TF_GJ"])
        self.assertAlmostEqual(t["B_peak"], 23.0, delta=0.5)

    def test_energy_scales_with_field_squared(self):
        a = tf_coil(3.3, 1.13, 1.84, 9.2, 0.85, 1.75)["W_TF_GJ"]
        b = tf_coil(3.3, 1.13, 1.84, 18.4, 0.85, 1.75)["W_TF_GJ"]
        self.assertAlmostEqual(b / a, 4.0)


class Validation(unittest.TestCase):
    def test_arc2015_within_tolerance(self):
        rows = [r for r in validate() if r[0].startswith("ARC 2015")]
        self.assertEqual(len(rows), 5)
        self.assertEqual([r for r in rows if not r[-1]], [])

    def test_arc2026_physics_side_within_tolerance(self):
        """Thermal, gross and net pass. Recirculating power and Q_eng do not: ARC 2026 gives ~100 MWe of
        unitemised loads and this ledger's EU-DEMO-based site loads come to 135 MWe. Known gap (plant.md);
        this test fails if anything else breaks or if the gap closes, so the doc gets updated."""
        rows = [r for r in validate() if r[0] == "ARC 2026"]
        self.assertEqual(sorted(r[1] for r in rows if not r[-1]), ["P_recirc", "Q_eng"])

    def test_full_ledger_keeps_pumping(self):
        """f_pump = 0 is only for the scoped ARC 2015 validation (the paper gives no FLiBe pump power);
        the full-ledger power-flow and cost columns must carry the default coolant pumping."""
        from plant import _arc2015
        c = _arc2015()
        self.assertNotIn("f_pump", c["phys"])
        self.assertGreater(power_ledger(c["op"], Assumptions(**c["phys"]))["P_pump"], 0)

    def test_astra_cases_ordered(self):
        d, a, t = astra_cases()
        self.assertLess(a["Q_eng"], 1.0)
        self.assertTrue(a["Q_eng"] < d["Q_eng"] < t["Q_eng"])


class Compat(unittest.TestCase):
    def test_old_interface(self):
        b = Plant(P_fus=525, P_aux=38.6).balance()
        self.assertEqual(set(b), {"Q_plasma", "P_thermal", "P_gross", "P_recirc", "P_net", "Q_eng"})
        self.assertAlmostEqual(b["Q_plasma"], 525 / 38.6)
        self.assertGreater(b["P_net"], 0)

    def test_benchmark_json_matches_ledger(self):
        """results/benchmark.json holds Q_eng and P_net from this ledger; a ledger change must regenerate it
        (heavy --quick ../.envs/sys/bin/python benchmark.py --json results/benchmark.json)."""
        import json
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "benchmark.json")
        with open(path) as f:
            cases = json.load(f)
        n = 0
        for case, points in cases.items():
            for name, row in points.items():
                if not isinstance(row, dict) or "Q_eng" not in row:
                    continue
                b = Plant(P_fus=row["P_fusion"], P_aux=row["P_auxiliary_launched"]).balance()
                self.assertAlmostEqual(row["Q_eng"], b["Q_eng"], delta=6e-4, msg=f"{case} {name}")
                self.assertAlmostEqual(row["P_net"], b["P_net"], delta=6e-2, msg=f"{case} {name}")
                n += 1
        self.assertGreaterEqual(n, 12)

    def test_cli_runs(self):
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["--P_fus", "700", "--P_heat", "35", "--t_flat", "900", "--t_dwell", "60"])
        self.assertIn("Net electric", buf.getvalue())

    def test_report_runs(self):
        out = report()
        for head in ("## Validation", "## Cost, lean basis", "## TF coil check", "## Pulsed example", "## R2 adverse corner"):
            self.assertIn(head, out)

class Blankets(unittest.TestCase):
    def test_assumed_is_todays_default(self):
        asm, ca = with_blanket("assumed")
        op = OperatingPoint(**ARC)
        self.assertEqual(evaluate(op, asm, ca)["COE"], evaluate(op)["COE"])
        self.assertEqual(evaluate(op, asm, ca)["Q_eng"], evaluate(op)["Q_eng"])

    def test_design_split_from_neutronics(self):
        b = BLANKETS["design"]
        self.assertAlmostEqual(b.M_hot + b.M_low, 1.201, delta=0.002)    # afbeb's total, coils excluded
        self.assertGreaterEqual(b.TBR, 1.1)
        self.assertFalse(b.provisional)
        self.assertTrue(BLANKETS["be20_provisional"].provisional)

    def test_low_grade_heat_is_off_the_cycle(self):
        op = OperatingPoint(**ARC)
        a = power_ledger(op, Assumptions(M_low=0.0))
        b = power_ledger(op, Assumptions(M_low=0.05))
        self.assertEqual(a["Q_eng"], b["Q_eng"])
        self.assertAlmostEqual(b["P_th_low"], 0.05 * F_NEUTRON * 525, places=9)

    def test_be20_raises_gain_and_coil_field(self):
        op = OperatingPoint(**ARC)
        q0 = evaluate(op, *with_blanket("assumed"))["Q_eng"]
        q1 = evaluate(op, *with_blanket("be20_provisional"))["Q_eng"]
        self.assertGreater(q1, q0)
        ca0, ca1 = with_blanket("assumed")[1], with_blanket("be20_provisional")[1]
        b0 = tf_coil(3.3, 1.13, 1.84, 9.2, ca0.d_in, ca0.d_out)["B_peak"]
        b1 = tf_coil(3.3, 1.13, 1.84, 9.2, ca1.d_in, ca1.d_out)["B_peak"]
        self.assertGreater(b1, b0)

    def test_be_mass_hand_check(self):
        # blanket-gain README: ~210 m2 first wall x 0.2 m x 0.9 x 1.85 t/m3 ~ 70 t for an ARC-size torus
        s = blanket_summary("be20_provisional", OperatingPoint(**ARC))
        self.assertGreater(s["be_t"], 55)
        self.assertLess(s["be_t"], 85)
        self.assertAlmostEqual(s["be_M"], s["be_t"] * 1e3 * CostAssumptions().c_be_kg, places=6)
        acc = evaluate(OperatingPoint(**ARC), *with_blanket("be20_provisional"))["cost"]["accounts"]
        self.assertAlmostEqual(acc["27 Be multiplier inventory"], s["be_M"], places=6)
        self.assertNotIn("27 Be multiplier inventory", evaluate(OperatingPoint(**ARC))["cost"]["accounts"])

    def test_split_be_layer(self):
        # 20 cm out / 10 cm in sits between 10 cm and 20 cm all round, nearer 20 (outboard is ~60 % of the area)
        op = OperatingPoint(**ARC)
        ca = CostAssumptions()
        m10, m20 = be_mass(op, 0.10, ca), be_mass(op, 0.20, ca)
        m = blanket_summary("be20out_provisional", op)["be_t"] * 1e3
        self.assertGreater(m, (m10 + m20) / 2)
        self.assertLess(m, m20)
        acc = evaluate(op, *with_blanket("be20out_provisional"))["cost"]["accounts"]
        self.assertAlmostEqual(acc["27 Be multiplier inventory"], m * ca.c_be_kg, places=6)
        # no inboard build change, so the inboard coil field matches the design case
        ca0, ca1 = with_blanket("design")[1], with_blanket("be20out_provisional")[1]
        self.assertEqual(ca0.d_in, ca1.d_in)
        self.assertTrue(BLANKETS["be20out_provisional"].provisional)


if __name__ == "__main__":
    unittest.main()
